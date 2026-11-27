"""Real AUTH-MVP Argon2/session logic; isolated SQL harness, no PostgreSQL/mail.

Address assurance is a SYNTHETIC authority, not evidence of mailbox ownership.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.application_session_store import SessionStoreRejected, session_reference
from app.company_invitation_store import _values
from app.core.authorization import Role
from app.core.caller_session import CallerProviderUnavailable, CallerUnauthenticated
from app.core.company_invitations import Invitation, InvitationState, token_digest
from app.invitation_identity import AuthMvpInvitationIdentity, LIFETIME, restricted_reference
from core.test_local_auth import case, LocalSession
from core.test_application_session_store import Result


class ProofSession(LocalSession):
    def __init__(self, h):
        super().__init__(h)
        self.proofs = deepcopy(h.proofs)
        self.invites = deepcopy(h.invites)

    def get_bind(self): return self.h.runtime.engine
    def in_transaction(self): return self.locked

    def execute(self, statement, params=None):
        table = getattr(getattr(statement, 'table', None), 'name', None)
        if table == 'company_invitations' and statement.is_update:
            values = statement.compile().params
            rows = [row for row in self.invites.values() if self._matches(statement, row)]
            for row in rows: row['email_verified_at'] = values['email_verified_at']
            return Result(rowcount=len(rows))
        if table == 'invitation_identity_proofs':
            values = statement.compile().params
            if statement.is_insert:
                self.proofs[values['session_digest']] = values.copy()
            else:
                selected = [row for row in self.proofs.values() if self._matches(statement, row)]
                for row in selected:
                    row['used_at'] = values['used_at']
                return Result(rowcount=len(selected))
            return Result(rowcount=1)
        sql = str(statement)
        if getattr(statement, 'is_select', False):
            if 'public.company_invitations' in sql:
                rows = [r for r in self.invites.values() if self._matches(statement, r)]
                return Result(rows=rows, values=[r['email_verified_at'] for r in rows])
            if 'public.invitation_identity_proofs' in sql:
                return Result(rows=[r for r in self.proofs.values() if self._matches(statement, r)])
            columns = list(statement.selected_columns)
            if len(columns) == 6 and 'local_credentials' in sql:
                credentials = [r for r in self.h.credentials if self._matches(statement, r)]
                return Result(rows=[{**c, 'issuer': e['issuer'], 'subject': e['subject']} for c in credentials
                    for e in self.h.external if e['id'] == c['external_identity_id'] and e['user_id'] == c['user_id']])
        return super().execute(statement, params)

    def commit(self):
        super().commit()
        self.h.proofs = deepcopy(self.proofs)
        self.h.invites = deepcopy(self.invites)


@pytest.fixture
def identity_case(case):
    from unittest.mock import Mock
    case.h.engine.dialect = NS(name='postgresql')
    case.h.proofs, case.h.invites = {}, {}
    case.h.runtime._factory = lambda: ProofSession(case.h)
    authority = Mock(return_value=None)  # Explicit unit double, never installed in DEV.
    issuer = AuthMvpInvitationIdentity(case.login, recipient_assurance=authority)
    # Synthetic token used only by this isolated fixture, never printed/serialized.
    token = 'A' * 43
    invite = Invitation(uuid4(), 101, 'pilot1@example.invalid', 18, Role.READER,
                        token_digest(token), case.h.now, case.h.now + timedelta(hours=24),
                        delivery_state='transport_accepted', delivery_requested_at=case.h.now,
                        transport_accepted_at=case.h.now, delivery_channel_id='test-only')
    case.h.invites[invite.id] = _values(invite)
    return NS(case=case, issuer=issuer, authority=authority, invitation=invite, token=token)


def issue(c, **overrides):
    args = dict(email='pilot1@example.invalid', password=c.case.passwords[17], peer='127.0.0.1',
                invitation_id=c.invitation.id, company_id=101, token=c.token)
    args.update(overrides)
    issued = c.issuer.issue(**args)
    from app.company_invitation_store import _domain
    c.invitation = _domain(c.case.h.invites[c.invitation.id])
    return issued


def test_real_password_issues_short_proof_without_initial_membership_or_permissions(identity_case):
    c = identity_case
    c.case.h.memberships[:] = [m for m in c.case.h.memberships if m['user_id'] != 17]
    c.case.h.permissions[:] = [p for p in c.case.h.permissions if p['membership_id'] != 51]
    issued = issue(c)
    ref = restricted_reference(issued.secret)
    assert issued.expires_at == c.case.h.now + LIFETIME
    assert ref.reference.digest in c.case.h.rows and ref.reference.digest in c.case.h.proofs
    c.authority.assert_called_once()
    assert not [m for m in c.case.h.memberships if m['user_id'] == 17]
    assert not [p for p in c.case.h.permissions if p['membership_id'] == 51]
    safe = issued.secret not in repr(issued) + str(c.case.h.proofs)
    assert safe
    # Both full and stripped secrets are refused by existing AUTH-MVP admission.
    for secret in (issued.secret, issued.secret[4:]):
        assert c.case.request('GET', '/api/v1/auth/me', token=secret).status_code == 401
    with pytest.raises(SessionStoreRejected): c.case.runtime.sessions.read(session_reference(issued.secret[4:]))


@pytest.mark.parametrize('fault', ['password', 'suspended', 'unknown', 'recipient', 'role', 'expired_invitation'])
def test_refused_admission_delivers_no_proof_or_business_session(identity_case, fault):
    c = identity_case
    changes = {}
    if fault == 'password': changes['password'] = 'invalid-password'
    if fault == 'suspended': c.case.h.users[0]['state'] = 'suspended'
    if fault == 'unknown': changes['email'] = 'missing@example.invalid'
    if fault == 'recipient': changes['email'], changes['password'] = 'pilot2@example.invalid', c.case.passwords[18]
    if fault == 'role': c.case.h.invites[c.invitation.id]['requested_role'] = 'company_admin'
    if fault == 'expired_invitation': c.case.h.invites[c.invitation.id]['expires_at'] = c.case.h.now
    with pytest.raises(SessionStoreRejected): issue(c, **changes)
    assert not c.case.h.rows and not c.case.h.proofs


def test_missing_address_authority_refuses_before_attempt_counters(identity_case):
    c = identity_case
    c.issuer.recipient_assurance = None
    with pytest.raises(CallerProviderUnavailable): issue(c)
    assert not c.case.h.buckets and not c.case.h.rows


def test_password_does_not_imply_mailbox_verification(identity_case):
    c = identity_case
    c.authority.return_value = False
    with pytest.raises(SessionStoreRejected): issue(c)
    assert not c.case.h.rows and not c.case.h.proofs


@pytest.mark.parametrize('fault', ['expired', 'revoked', 'credential_changed'])
def test_persisted_proof_cannot_survive_expiry_revocation_or_identity_change(identity_case, fault):
    c = identity_case
    ref = restricted_reference(issue(c).secret)
    if fault == 'expired': c.case.h.now += LIFETIME; c.case.h.server_now = c.case.h.now
    if fault == 'revoked': c.issuer.revoke(ref)
    if fault == 'credential_changed': c.case.h.credentials[0]['credential_id'] = uuid4()
    with c.case.h.runtime.session() as db:
        c.case.runtime._configure(db)
        with pytest.raises(CallerUnauthenticated): c.issuer.load_locked(db, ref, c.case.h.now)


def test_bound_scope_and_consumption_revoke_existing_auth_mvp_session_atomically(identity_case):
    c = identity_case
    ref = restricted_reference(issue(c).secret)
    with c.case.h.runtime.session() as db:
        c.case.runtime._configure(db)
        identity = c.issuer.load_locked(db, ref, c.case.h.now)
        assert identity.invitation_id == c.invitation.id and identity.company_id == 101
        accepted = replace(c.invitation, state=InvitationState.ACCEPTED, accepted_at=c.case.h.now,
                           accepted_by=17, membership_id=50)
        c.issuer.consume_locked(db, ref, accepted, c.case.h.now)
        db.commit()
    assert c.case.h.rows[ref.reference.digest]['revoked_at'] is not None
    assert c.case.h.proofs[ref.reference.digest]['used_at'] is not None
    with c.case.h.runtime.session() as db:
        c.case.runtime._configure(db)
        with pytest.raises(CallerUnauthenticated): c.issuer.load_locked(db, ref, c.case.h.now)


def test_existing_throttle_is_not_bypassed(identity_case):
    from app.local_auth import LoginLimited
    c = identity_case
    for _ in range(5):
        with pytest.raises(SessionStoreRejected): issue(c, password='invalid-password')
    with pytest.raises(LoginLimited): issue(c)
    assert not c.case.h.rows


def test_restricted_identity_is_bound_to_one_invitation_and_never_grants_permissions(identity_case):
    from app.core.company_invitations import acceptance, InvitationRejected, READER_CANDIDATE
    c = identity_case
    ref = restricted_reference(issue(c).secret)
    with c.case.h.runtime.session() as db:
        c.case.runtime._configure(db)
        identity = c.issuer.load_locked(db, ref, c.case.h.now)
        member = acceptance(c.invitation, identity, ref, c.token, 101, c.case.h.now, READER_CANDIDATE)
        assert not member.permissions and member.role is Role.READER
        with pytest.raises(InvitationRejected):
            acceptance(replace(c.invitation, id=uuid4()), identity, ref, c.token, 101, c.case.h.now, READER_CANDIDATE)


def test_unavailable_delivery_is_not_confused_with_an_acknowledged_confidential_channel(identity_case):
    from app.invitation_delivery import ConfidentialReceipt, valid_receipt
    from app.core.company_invitations import DeliveryProposal
    c = identity_case
    proposal = DeliveryProposal(c.invitation, c.token)
    assert not valid_receipt(None, proposal)
    assert not valid_receipt(ConfidentialReceipt(c.invitation.id, 'wrong@example.invalid', c.case.h.now, 'test'), proposal)
    assert valid_receipt(ConfidentialReceipt(c.invitation.id, c.invitation.recipient, c.case.h.now, 'test'), proposal)


def identity_router(c):
    from app.api.routes.company_invitations import create_company_invitations_router, InvitationBinding
    from app.company_invitation_store import PostgresInvitationStore
    from app.core.company_invitations import READER_CANDIDATE
    from app.invitation_identity import restricted_request_reference
    class TestChannel:
        def qualify(self): return None
        def __call__(self, proposal): raise AssertionError('No delivery in identity tests')
    store = object.__new__(PostgresInvitationStore)
    store.runtime, store.delegation, store.identity_loader = c.case.runtime, READER_CANDIDATE, c.issuer
    binding = InvitationBinding(store, c.issuer.check, restricted_request_reference, TestChannel(), c.issuer, lambda *args: None)
    c.case.app.include_router(create_company_invitations_router(runtime=c.case.runtime, profile=c.case.profile, binding=binding))


def test_private_identity_http_endpoint_and_specific_revocation(identity_case):
    from app.api.routes.company_invitations import IDENTITY_PATH
    c = identity_case
    identity_router(c)
    response = c.case.request('POST', IDENTITY_PATH, json={'email': c.invitation.recipient,
        'password': c.case.passwords[17], 'invitationId': str(c.invitation.id), 'companyId': 101, 'token': c.token})
    assert response.status_code == 200 and response.headers['cache-control'] == 'no-store'
    assert set(response.json()) == {'proof', 'expiresAt'}
    proof = response.json()['proof']
    assert c.case.request('GET', '/api/v1/auth/me', token=proof).status_code == 401
    revoked = c.case.request('DELETE', IDENTITY_PATH, headers={'Authorization': 'Invitation ' + proof})
    assert revoked.status_code == 200 and revoked.json() == {'revoked': True}
    ref = restricted_reference(proof)
    assert c.case.h.rows[ref.reference.digest]['revoked_at'] is not None


def test_password_endpoint_rejects_business_authorization_before_throttling(identity_case):
    from app.api.routes.company_invitations import IDENTITY_PATH
    c = identity_case
    identity_router(c)
    response = c.case.request('POST', IDENTITY_PATH, token='A' * 43, json={'email': c.invitation.recipient,
        'password': c.case.passwords[17], 'invitationId': str(c.invitation.id), 'companyId': 101, 'token': c.token})
    assert response.status_code == 403 and not c.case.h.buckets and not c.case.h.rows
