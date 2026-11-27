"""Isolated port qualification. No PostgreSQL, network or real mail transport."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from threading import Barrier, RLock

import pytest

from app.core.authorization import (AccountState, AuthorizationEffect, CompanyMembership,
    MembershipState, Permission, Role, VerifiedIdentity, decide_authorization)
from app.core.caller_session import (CurrentCaller, SessionPolicy, SessionRecord, SessionReference,
    CallerUnauthenticated, CallerForbidden)
from app.core.b2b_browser import browser_profile
from app.core.company_invitations import (DEFAULT_DELEGATION, DelegationPolicy, InvitationRejected,
    InvitationService, InvitationState, RestrictedIdentity)
from app.local_auth import LOCAL_ISSUER

NOW = datetime(2026, 11, 23, 12, tzinfo=timezone.utc)
MANAGER_REF = SessionReference('1' * 64)
RECIPIENT_REF = SessionReference('2' * 64)
# A synthetic policy ONLY in this test module; not a production delegation decision.
TEST_POLICY = DelegationPolicy(frozenset({Role.READER}))


class MemoryStore:
    """Serializes threads + rolls back snapshots. Not PostgreSQL qualification."""
    def __init__(self):
        self.lock = RLock()
        self.rows, self.members = {}, {}
        self.clock = NOW
        self.permission = True
        self.valid_session = True
        self.active_company = True
        self.active_author = True
        self.fail_after_membership = False
        self.fail_commit = False
        self.email = 'recipient@example.invalid'
        self.identity_revoked = False
        self.identity_expired = False
        self.foreign_binding = False
        self.leak_foreign_list = False

    @contextmanager
    def transaction(self):
        with self.lock:
            before = deepcopy((self.rows, self.members))
            try:
                yield self
                if self.fail_commit:
                    raise RuntimeError('TEST_COMMIT_REFUSED')
            except BaseException:
                self.rows, self.members = before
                raise

    def now(self): return self.clock

    def manager(self, reference, company_id):
        if reference != MANAGER_REF or not self.valid_session:
            raise CallerUnauthenticated()
        identity = VerifiedIdentity(1, LOCAL_ISSUER, 'manager-credential', AccountState.ACTIVE)
        permissions = frozenset({Permission.MEMBERSHIPS_MANAGE}) if self.permission else frozenset()
        return CurrentCaller(reference, identity,
            (CompanyMembership(1, 2, MembershipState.ACTIVE, Role.COMPANY_ADMIN, permissions),), self.clock)

    def identity(self, reference):
        if reference != RECIPIENT_REF:
            raise CallerUnauthenticated()
        identity = VerifiedIdentity(10, LOCAL_ISSUER, 'recipient-credential', AccountState.ACTIVE)
        policy = SessionPolicy()
        record = SessionRecord(RECIPIENT_REF, identity, self.clock, self.clock, self.clock,
            self.clock + policy.absolute_timeout, policy,
            revoked_at=self.clock if self.identity_revoked else None)
        if self.identity_expired:
            self.clock = record.absolute_expires_at
        return RestrictedIdentity(record, 99 if self.foreign_binding else 10, LOCAL_ISSUER,
                                  identity.subject, self.email)

    def company_active(self, company_id): return self.active_company and company_id == 2
    def pending_exists(self, company_id, recipient):
        return any(r.company_id == company_id and r.recipient == recipient
                   and r.state is InvitationState.PENDING and self.clock < r.expires_at for r in self.rows.values())
    def insert_invitation(self, invitation): self.rows[invitation.id] = invitation
    def invitation_for_update(self, invitation_id): return self.rows.get(invitation_id)
    def author_can_manage(self, author_id, company_id): return self.active_author and self.permission
    def membership_exists(self, user_id, company_id): return (user_id, company_id) in self.members
    def insert_membership_without_permissions(self, member):
        assert not member.permissions
        self.members[(member.user_id, member.company_id)] = member
        return len(self.members)
    def replace_invitation(self, invitation):
        if self.fail_after_membership:
            raise RuntimeError('TEST_WRITE_REFUSED')
        self.rows[invitation.id] = invitation
    def list_invitations(self, company_id, offset, limit):
        rows = [r for r in self.rows.values() if self.leak_foreign_list or r.company_id == company_id]
        return tuple(rows[offset:offset + limit])


@pytest.fixture
def case():
    store = MemoryStore()
    service = InvitationService(store, policy=TEST_POLICY)
    return store, service


def create(service, **overrides):
    args = dict(reference=MANAGER_REF, company_id=2, recipient='recipient@example.invalid',
                requested_role=Role.READER)
    args.update(overrides)
    return service.create(**args)


def accept(service, delivery, **overrides):
    args = dict(reference=RECIPIENT_REF, company_id=2, invitation_id=delivery.invitation.id,
                token=delivery.token)
    args.update(overrides)
    return service.accept(**args)


@pytest.mark.parametrize('role', [*Role, 'platform_admin', 'company_admin', 'unknown', None])
def test_all_delegations_denied_by_default(role):
    assert DEFAULT_DELEGATION.permits(role) is False


def test_intent_without_role_is_possible_but_cannot_grant_membership(case):
    store, _ = case
    service = InvitationService(store)
    delivery = create(service, requested_role=None)
    assert len(store.rows) == 1 and not store.members
    with pytest.raises(InvitationRejected): accept(service, delivery)
    assert not store.members and store.rows[delivery.invitation.id].state is InvitationState.PENDING


@pytest.mark.parametrize('role', list(Role))
def test_default_service_cannot_persist_a_delegation(case, role):
    store, _ = case
    with pytest.raises(InvitationRejected): create(InvitationService(store), requested_role=role)
    assert not store.rows and not store.members


def test_business_session_is_not_a_restricted_identity_proof(case):
    store, service = case
    delivery = create(service)
    with pytest.raises(CallerUnauthenticated): accept(service, delivery, reference=MANAGER_REF)
    assert not store.members


def test_identity_only_is_refused_and_zero_grant_membership_has_only_its_profile(case):
    store, service = case
    identity = store.identity(RECIPIENT_REF).session.identity
    with pytest.raises(CallerForbidden):
        browser_profile(CurrentCaller(RECIPIENT_REF, identity, (), NOW))
    membership = accept(service, create(service))
    profile = browser_profile(CurrentCaller(RECIPIENT_REF, identity, (membership,), NOW))
    assert profile['companies'] == [{'companyId': membership.company_id, 'displayName': None, 'permissions': []}]
    for permission in Permission:
        assert decide_authorization(identity=identity, memberships=(membership,),
            company_id=membership.company_id, permission=permission).effect is AuthorizationEffect.DENY


@pytest.mark.parametrize('fault', ['permission', 'foreign_company', 'invalid_session', 'revoked_session', 'role'])
def test_creation_authorization_before_any_write(case, fault):
    store, service = case
    overrides = {}
    if fault == 'permission': store.permission = False
    if fault == 'foreign_company': overrides['company_id'] = 3
    if fault in ('invalid_session', 'revoked_session'): store.valid_session = False
    if fault == 'role': overrides['requested_role'] = Role.COMPANY_ADMIN
    with pytest.raises((InvitationRejected, CallerUnauthenticated)): create(service, **overrides)
    assert not store.rows and not store.members


@pytest.mark.parametrize('address', ['', 'a@@b', 'a b@example.invalid', 'é@example.invalid', 'x' * 255])
def test_invalid_email(case, address):
    store, service = case
    with pytest.raises(InvitationRejected): create(service, recipient=address)
    assert not store.rows


def test_duplicate_normalized_email_and_safe_listing(case):
    store, service = case
    delivery = create(service, recipient=' Recipient@EXAMPLE.invalid ')
    with pytest.raises(InvitationRejected): create(service)
    rows = service.list(reference=MANAGER_REF, company_id=2)
    assert len(rows) == 1 and rows[0]['email'] == 'recipient@example.invalid'
    assert not {'token', 'secret_digest', 'secretDigest'} & rows[0].keys()
    assert delivery.token not in repr(delivery) + repr(delivery.invitation) + repr(rows)
    assert delivery.token != delivery.invitation.secret_digest
    with pytest.raises(InvitationRejected): service.list(reference=MANAGER_REF, company_id=3)


@pytest.mark.parametrize('fault', ['email', 'binding', 'foreign_company', 'expired', 'revoked',
    'reused', 'missing_token', 'invalid_token', 'wrong_token', 'revoked_identity', 'expired_identity',
    'existing_membership', 'author_removed', 'inactive_company', 'policy_removed'])
def test_acceptance_refusals_leave_no_new_membership(case, fault):
    store, service = case
    delivery = create(service)
    overrides = {}
    if fault == 'email': store.email = 'different@example.invalid'
    if fault == 'binding': store.foreign_binding = True
    if fault == 'foreign_company': overrides['company_id'] = 3
    if fault == 'expired': store.clock = delivery.invitation.expires_at
    if fault == 'revoked': service.revoke(reference=MANAGER_REF, company_id=2, invitation_id=delivery.invitation.id)
    if fault == 'reused': accept(service, delivery)
    if fault == 'missing_token': overrides['token'] = None
    if fault == 'invalid_token': overrides['token'] = 'invalid'
    if fault == 'wrong_token': overrides['token'] = 'z' * 43
    if fault == 'revoked_identity': store.identity_revoked = True
    if fault == 'expired_identity': store.identity_expired = True
    if fault == 'existing_membership': store.members[(10, 2)] = 'inactive existing membership'
    if fault == 'author_removed': store.active_author = False
    if fault == 'inactive_company': store.active_company = False
    if fault == 'policy_removed': service = InvitationService(store)
    before = deepcopy(store.members)
    with pytest.raises(InvitationRejected): accept(service, delivery, **overrides)
    assert store.members == before


def test_zero_implicit_permissions_even_after_synthetic_delegation(case):
    store, service = case
    identity = store.identity(RECIPIENT_REF).session.identity
    for memberships in [(), (accept(service, create(service)),)]:
        for permission in Permission:
            assert decide_authorization(identity=identity, memberships=memberships,
                company_id=2, permission=permission).effect is AuthorizationEffect.DENY
    assert next(iter(store.rows.values())).accepted_by == identity.user_id


def test_two_simultaneous_acceptances_have_one_winner_in_port_adapter(case):
    store, service = case
    delivery = create(service)
    barrier = Barrier(2)
    def attempt():
        barrier.wait(timeout=5)
        try:
            accept(service, delivery)
            return 'accepted'
        except InvitationRejected:
            return 'refused'
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: attempt(), range(2)))
    assert sorted(outcomes) == ['accepted', 'refused']
    assert len(store.members) == 1 and store.rows[delivery.invitation.id].state is InvitationState.ACCEPTED


@pytest.mark.parametrize('failure', ['fail_after_membership', 'fail_commit'])
def test_acceptance_rollback_is_atomic(case, failure):
    store, service = case
    delivery = create(service)
    setattr(store, failure, True)
    with pytest.raises(RuntimeError): accept(service, delivery)
    assert not store.members and store.rows[delivery.invitation.id].state is InvitationState.PENDING


def test_create_does_not_report_success_before_commit(case):
    store, service = case
    store.fail_commit = True
    with pytest.raises(RuntimeError): create(service)
    assert not store.rows


def test_expiry_projection_and_revoke_preserve_isolation(case):
    store, service = case
    delivery = create(service)
    with pytest.raises(InvitationRejected):
        service.revoke(reference=MANAGER_REF, company_id=3, invitation_id=delivery.invitation.id)
    store.clock = delivery.invitation.expires_at
    assert service.list(reference=MANAGER_REF, company_id=2)[0]['state'] == 'expired'
    assert store.rows[delivery.invitation.id].state is InvitationState.PENDING
    store.rows[delivery.invitation.id] = replace(delivery.invitation, company_id=3)
    store.leak_foreign_list = True
    with pytest.raises(InvitationRejected): service.list(reference=MANAGER_REF, company_id=2)
