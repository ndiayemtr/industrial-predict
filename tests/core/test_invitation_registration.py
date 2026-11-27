"""Invitation signup in the existing isolated SQL/ASGI harness, never DEV."""
from copy import deepcopy
from dataclasses import replace

import pytest

from app.application_session_store import SessionStoreRejected
from app.company_invitation_store import _values
from app.invitation_email_assurance import DeliveredCodePossession
from app.core.caller_session import CallerProviderUnavailable
from app.local_auth import verify_password, LoginLimited
from core.test_local_auth import case
from core.test_invitation_identity_admission import identity_case, ProofSession, identity_router, issue
from core.test_application_session_store import Result


class RegistrationSession(ProofSession):
    def __init__(self, h):
        super().__init__(h)
        self.users, self.external, self.credentials = deepcopy(h.users), deepcopy(h.external), deepcopy(h.credentials)

    def execute(self, statement, params=None):
        table = getattr(getattr(statement, 'table', None), 'name', None)
        if getattr(statement, 'is_insert', False) and table in ('local_users','external_identities','local_credentials'):
            values = statement.compile().params.copy()
            target = {'local_users':self.users,'external_identities':self.external,'local_credentials':self.credentials}[table]
            if table != 'local_credentials':
                values['id'] = max(row['id'] for row in target) + 1
            else:
                if any(row['email'] == values['email'] for row in target): raise ValueError('duplicate')
                if getattr(self.h, 'registration_failure', False): raise RuntimeError('synthetic insert failure')
            target.append(values)
            return Result(values=[values['id']] if 'id' in values else [], rowcount=1)
        if getattr(statement, 'is_select', False) and 'local_credentials' in str(statement):
            columns = list(statement.selected_columns)
            if len(columns) == 1:
                return Result(values=[r[columns[0].name] for r in self.credentials if self._matches(statement,r)])
        return super().execute(statement, params)

    def commit(self):
        super().commit()
        self.h.users, self.h.external, self.h.credentials = deepcopy(self.users), deepcopy(self.external), deepcopy(self.credentials)


@pytest.fixture
def registration_case(identity_case):
    c = identity_case
    c.invitation = replace(c.invitation, recipient='newperson@example.invalid')
    c.case.h.invites[c.invitation.id] = _values(c.invitation)
    c.case.h.runtime._factory = lambda: RegistrationSession(c.case.h)
    c.issuer.recipient_assurance = DeliveredCodePossession()
    return c


def register(c, **changes):
    args = dict(email=c.invitation.recipient, password='synthetic-registration-password', peer='127.0.0.1',
                invitation_id=c.invitation.id, company_id=c.invitation.company_id, token=c.token)
    args.update(changes)
    return c.issuer.register(**args)


def test_verified_invitation_signup_creates_only_argon_identity_then_uses_existing_admission(registration_case):
    c = registration_case; h = c.case.h
    before = deepcopy((h.memberships,h.permissions))
    register(c)
    credential = next(row for row in h.credentials if row['email'] == c.invitation.recipient)
    assert verify_password(credential['password_hash'],'synthetic-registration-password')
    assert credential['password_hash'].startswith('$argon2id$')
    assert not h.rows and not h.proofs and (h.memberships,h.permissions) == before
    assert h.invites[c.invitation.id]['email_verified_at'] is None  # No acceptance proof issued yet.
    issued = issue(c,email=c.invitation.recipient,password='synthetic-registration-password')
    assert issued.secret.startswith('ia1.') and len(h.proofs) == 1
    assert c.case.request('GET','/api/v1/auth/me',token=issued.secret).status_code == 401
    assert (h.memberships,h.permissions) == before


@pytest.mark.parametrize('fault', ['missing','expired','revoked','consumed','wrong_code','foreign_company','wrong_email','not_delivered','password','role'])
def test_registration_refusals_create_no_identity_or_access(registration_case, fault):
    c = registration_case; h = c.case.h
    changes = {}
    row = h.invites[c.invitation.id]
    if fault == 'missing': h.invites.clear()
    if fault == 'expired': row['expires_at'] = h.now
    if fault == 'revoked': row['state'] = 'revoked'
    if fault == 'consumed': row['email_verified_at'] = h.now
    if fault == 'wrong_code': changes['token'] = 'B'*43
    if fault == 'foreign_company': changes['company_id'] = 102
    if fault == 'wrong_email': changes['email'] = 'other@example.invalid'
    if fault == 'not_delivered': row.update(delivery_state='created',delivery_requested_at=None,transport_accepted_at=None,delivery_channel_id=None)
    if fault == 'password': changes['password'] = 'short'
    if fault == 'role': row['requested_role'] = 'company_admin'
    before = deepcopy((h.users,h.external,h.credentials,h.memberships,h.permissions))
    with pytest.raises(SessionStoreRejected): register(c,**changes)
    assert (h.users,h.external,h.credentials,h.memberships,h.permissions) == before
    assert not h.rows and not h.proofs


def test_registration_duplicate_never_resets_password_or_leaks_existence(registration_case):
    c = registration_case
    assert register(c) is None
    before = deepcopy((c.case.h.users,c.case.h.credentials,c.case.h.external))
    assert register(c,password='different-synthetic-password') is None
    assert (c.case.h.users,c.case.h.credentials,c.case.h.external) == before


def test_incomplete_assurance_and_insert_failure_rollback_identity_atomically(registration_case):
    c = registration_case
    before = deepcopy((c.case.h.users,c.case.h.external,c.case.h.credentials))
    c.issuer.recipient_assurance = lambda *args: False
    with pytest.raises(SessionStoreRejected): register(c)
    assert (c.case.h.users,c.case.h.external,c.case.h.credentials) == before
    c.issuer.recipient_assurance = DeliveredCodePossession();c.case.h.registration_failure = True
    with pytest.raises(SessionStoreRejected): register(c)
    assert (c.case.h.users,c.case.h.external,c.case.h.credentials) == before


def test_registration_uses_shared_attempt_limits(registration_case):
    c = registration_case
    for _ in range(5):
        with pytest.raises(SessionStoreRejected): register(c,token='B'*43)
    with pytest.raises(LoginLimited): register(c)


def test_missing_assurance_closes_registration_before_any_write_or_attempt(registration_case):
    c = registration_case
    c.issuer.recipient_assurance = None
    with pytest.raises(CallerProviderUnavailable): register(c)
    assert not c.case.h.buckets and not c.case.h.rows


def test_registration_http_has_generic_ack_and_no_business_authentication(registration_case):
    from app.api.routes.company_invitations import REGISTER_PATH
    c = registration_case;identity_router(c)
    data = dict(email=c.invitation.recipient,password='synthetic-registration-password',
        invitationId=str(c.invitation.id),companyId=101,token=c.token)
    first = c.case.request('POST',REGISTER_PATH,json=data)
    assert first.status_code == 200 and first.json() == {'registrationProcessed':True}
    assert first.headers['cache-control'] == 'no-store'
    again = c.case.request('POST',REGISTER_PATH,json=data)
    assert again.status_code == 200 and again.json() == first.json()
    denied = c.case.request('POST',REGISTER_PATH,json=data,token='A'*43)
    assert denied.status_code == 403 and not c.case.h.rows and not c.case.h.proofs
