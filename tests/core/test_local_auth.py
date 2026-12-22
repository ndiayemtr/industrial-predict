"""Argon2 + ASGI + existing session store, with synthetic SQL rows only."""
import asyncio
from copy import deepcopy
from datetime import timedelta
import json
import secrets
from types import SimpleNamespace as NS
from unittest.mock import Mock
from uuid import uuid4

from argon2 import extract_parameters, Type
from fastapi import FastAPI
import httpx
import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable
from sqlalchemy.sql.elements import TextClause

from app.api.routes.b2b_auth import create_b2b_auth_router
from app.api.routes.local_auth import install_local_auth
from app.application_session_store import SessionStoreRejected, session_reference
from app.b2b_runtime import create_route_runtime
from app.core.authorization import Permission
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerUnauthenticated, CallerProviderUnavailable
from app.local_auth import LocalPasswordLogin, LOCAL_ISSUER, hash_password, verify_password, normalize_email, LoginLimited
from app.models.local_credential import LocalCredentialRecord, LocalLoginBucket
from core.test_application_session_store import Harness, SimulatedSession, Result
from p101_dev_sql import test_loader as loader_tests

ORIGIN = 'https://localhost:4443'


class LocalSession(SimulatedSession):
    def __init__(self, harness):
        super().__init__(harness)
        self.rows = deepcopy(harness.rows)
        self.buckets = deepcopy(harness.buckets)
        self.autoflush = False
        self.new = self.dirty = self.deleted = ()

    def in_transaction(self):
        return False

    def execute(self, statement, params=None):
        if isinstance(statement, TextClause):
            if 'INSERT INTO public.local_login_buckets' in str(statement):
                start, count = self.buckets.get(params['bucket'], (self.h.now, 0))
                if start <= self.h.now - timedelta(seconds=params['seconds']):
                    start, count = self.h.now, 0
                self.buckets[params['bucket']] = (start, count + 1)
                return Result(values=[count + 1])
        elif 'local_credentials' in str(statement):
            found = [r for r in self.h.credentials if self._matches(statement, r)]
            columns = list(statement.selected_columns)
            if len(columns) == 1:
                return Result(values=[r[columns[0].name] for r in found])
            self.h.events.append('verify:credential')
            return Result(rows=[(NS(**r), NS(**e)) for r in found for e in self.h.external
                                if r['external_identity_id'] == e['id'] and r['user_id'] == e['user_id']])
        elif getattr(statement, 'is_select', False) and any(getattr(table, 'name', None) == 'companies' for table in statement.get_final_froms()):
            ids = statement.compile().params.get('id_1', [])
            return Result(rows=[(cid, f'Industry {cid}') for cid in ids])
        return super().execute(statement, params)

    def commit(self):
        super().commit()
        self.h.buckets = deepcopy(self.buckets)


@pytest.fixture
def case(monkeypatch):
    loop = asyncio.new_event_loop()
    loader_tests.no_live_database.__wrapped__(monkeypatch)
    h = Harness()
    h.buckets, h.credentials = {}, []
    passwords = {}
    for index, user_id in enumerate((17, 18), 1):
        password = secrets.token_urlsafe(24)
        passwords[user_id] = password
        credential_id = uuid4()
        identity = dict(id=30 + index, user_id=user_id, issuer=LOCAL_ISSUER, subject=str(credential_id))
        if index == 1:
            h.external = [identity]
        else:
            h.external.append(identity)
        h.credentials.append(dict(user_id=user_id, credential_id=credential_id, external_identity_id=identity['id'],
            email=f'pilot{index}@example.invalid', password_hash=hash_password(password)))
        h.memberships.append(dict(id=50 + index, user_id=user_id, company_id=100 + index, state='active', role='reader'))
        h.permissions.extend(dict(membership_id=50 + index, role='reader', permission=p)
            for p in ('companies:read', 'assets:read', 'measurements:read'))
    h.runtime._factory = lambda: LocalSession(h)
    runtime = create_route_runtime(sql=h.runtime, clock=lambda: h.now)
    guard = Mock(return_value=None)  # Synthetic proof only, never deployment readiness.
    login = LocalPasswordLogin(runtime=runtime, qualification_guard=guard, enabled=True, clock=lambda: h.now)
    profile = BrowserAuthProfile(ORIGIN, guard)
    app = FastAPI()
    app.state.sql_runtime, app.state.b2b_auth_runtime = h.runtime, runtime
    def unavailable_secret():
        raise CallerProviderUnavailable()
    app.include_router(create_b2b_auth_router(runtime=runtime, profile=profile, client_secret_loader=unavailable_secret))
    install_local_auth(app, login=login, profile=profile)
    def request(method, path, *, token=None, headers=None, **kwargs):
        merged = {'Origin': ORIGIN, 'Sec-Fetch-Site': 'same-origin'}
        if token:
            merged['Authorization'] = 'Bearer ' + token
        merged.update(headers or {})
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=ORIGIN) as client:
                return await client.request(method, path, headers=merged, **kwargs)
        return loop.run_until_complete(send())
    yield NS(h=h, runtime=runtime, login=login, app=app, profile=profile, passwords=passwords, request=request)
    loop.run_until_complete(loop.shutdown_asyncgens())
    loop.run_until_complete(loop.shutdown_default_executor())
    loop.close()


def authenticate(case, index=1, **changes):
    data = dict(email=f'pilot{index}@example.invalid', password=case.passwords[16 + index])
    data.update(changes)
    return case.request('POST', '/api/v1/auth/local/login', json=data)


def test_argon2id_random_salt_and_no_password_transformation():
    password = '  ' + secrets.token_urlsafe(20) + '  '
    first, second = hash_password(password), hash_password(password)
    p = extract_parameters(first)
    assert p.type is Type.ID and p.memory_cost == 19456 and p.time_cost == 2 and p.parallelism == 1
    assert first != second
    assert verify_password(first, password)
    assert not verify_password(first, password.strip())
    assert not verify_password('not-a-hash', password)
    assert normalize_email(' Pilot@EXAMPLE.invalid ') == 'pilot@example.invalid'
    with pytest.raises(ValueError):
        hash_password('short')


def test_existing_sessions_profile_company_denials_and_logout(case):
    for index in (1, 2):
        response = authenticate(case, index)
        assert response.status_code == 200
        token = response.json()['session_token']
        reference = session_reference(token)
        assert response.headers['cache-control'] == 'no-store'
        assert 'HttpOnly' in response.headers['set-cookie']
        assert 'Secure' in response.headers['set-cookie']
        assert 'SameSite=strict' in response.headers['set-cookie']
        assert reference.digest in case.h.rows  # Existing application_sessions table.
        assert token not in repr(case.h.rows)
        caller = case.runtime.current_caller(reference=reference, now=case.h.now)
        assert caller.identity.issuer == LOCAL_ISSUER
        assert caller.identity.subject == str(case.h.credentials[index - 1]['credential_id'])
        assert case.runtime._allowed(caller, 100 + index, (Permission.ASSETS_READ,))
        assert not case.runtime._allowed(caller, 103 - index, (Permission.ASSETS_READ,))
        with pytest.raises(CallerForbidden):
            with case.runtime.authorized_company_dashboard(reference=reference, company_id=103 - index):
                pytest.fail('cross-company data must never be read')
        me = case.request('GET', '/api/v1/auth/me', token=token)
        assert me.status_code == 200 and me.json()['companies'][0]['companyId'] == 100 + index
        assert case.request('POST', '/api/v1/auth/logout', token=token).status_code == 204
        assert case.request('GET', '/api/v1/auth/me', token=token).status_code == 401
    assert case.h.events.index('lock:local_users') < case.h.events.index('verify:credential') < case.h.events.index('insert')


def test_generic_denial_no_auto_provisioning_and_no_reflected_password(case):
    count = len(case.h.rows)
    wrong = secrets.token_urlsafe(24)
    unknown = authenticate(case, email='unknown@example.invalid', password=wrong)
    bad = authenticate(case, password=wrong)
    case.h.users[0]['state'] = 'suspended'
    suspended = authenticate(case)
    assert {r.status_code for r in (unknown, bad, suspended)} == {401}
    assert unknown.json() == bad.json() == suspended.json()
    assert len(case.h.rows) == count and len(case.h.credentials) == 2
    malformed = case.request('POST', '/api/v1/auth/local/login', json={'email': {}, 'password': wrong})
    assert malformed.status_code == 401 and wrong not in malformed.text


@pytest.mark.parametrize('membership_state', ['inactive', 'absent'])
def test_login_without_active_company_membership_never_issues_session(case, membership_state):
    if membership_state == 'absent':
        case.h.memberships = []
    else:
        for membership in case.h.memberships:
            membership['state'] = 'inactive'
    response = authenticate(case)
    assert response.status_code == 401
    assert 'session_token' not in response.json()
    assert not case.h.rows


def test_shared_account_limit_survives_failed_transactions_and_new_service(case):
    for _ in range(5):
        assert authenticate(case, password=secrets.token_urlsafe(24)).status_code == 401
    case.login._dummy = hash_password(secrets.token_urlsafe(24))
    assert authenticate(case).status_code == 429
    replacement = LocalPasswordLogin(runtime=case.runtime, qualification_guard=Mock(return_value=None), enabled=True, clock=lambda: case.h.now)
    with pytest.raises(LoginLimited):
        replacement.login(email='pilot1@example.invalid', password=case.passwords[17], peer='127.0.0.1')
    case.h.now += timedelta(minutes=16)
    case.h.server_now = case.h.now
    assert authenticate(case).status_code == 200


def test_ip_and_global_limits_precede_unknown_account_allocation(case):
    for n in range(30):
        with pytest.raises(SessionStoreRejected):
            case.login.login(email=f'absent{n}@example.invalid', password=case.passwords[17], peer='test-peer')
    with pytest.raises(LoginLimited):
        case.login.login(email='another@example.invalid', password=case.passwords[17], peer='test-peer')
    for n in range(29):
        with pytest.raises(SessionStoreRejected):
            case.login.login(email=f'other{n}@example.invalid', password=case.passwords[17], peer=f'peer-{n}')
    with pytest.raises(LoginLimited):
        case.login.login(email='last@example.invalid', password=case.passwords[17], peer='other-peer')


def test_identity_cannot_be_google_email_or_reassigned_subject(case):
    case.h.external[0]['issuer'] = 'https://accounts.google.com'
    assert authenticate(case).status_code == 401
    assert not case.h.rows
    case.h.external[0]['issuer'] = LOCAL_ISSUER
    case.h.external[0]['subject'] = str(uuid4())
    assert authenticate(case).status_code == 401
    assert not case.h.rows


def test_permissions_revocation_expiry_anonymous_and_dev_token(case):
    token = authenticate(case).json()['session_token']
    assert case.request('GET', '/api/v1/auth/me').status_code == 401
    assert case.request('GET', '/api/v1/auth/me', token='dev-users-v1.' + secrets.token_urlsafe(32)).status_code == 401
    case.h.memberships[0]['state'] = 'inactive'
    assert case.request('GET', '/api/v1/auth/me', token=token).status_code == 403
    case.h.memberships[0]['state'] = 'active'
    case.h.now += timedelta(hours=9)
    case.h.server_now = case.h.now
    assert case.request('GET', '/api/v1/auth/me', token=token).status_code == 401


def test_company_admin_login_preserves_only_existing_explicit_grants(case):
    case.h.memberships[0]['role'] = 'company_admin'
    for grant in case.h.permissions:
        if grant['membership_id'] == 51:
            grant['role'] = 'company_admin'
    before = deepcopy(case.h.permissions)
    response = authenticate(case)
    assert response.status_code == 200
    profile = case.request('GET', '/api/v1/auth/me', token=response.json()['session_token'])
    assert profile.status_code == 200
    assert profile.json()['companies'][0]['permissions'] == ['assets:read', 'companies:read', 'measurements:read']
    assert case.h.permissions == before


def test_zero_grants_allow_membership_login_without_inventing_permissions(case):
    case.h.permissions = []
    response = authenticate(case)
    assert response.status_code == 200
    profile = case.request('GET', '/api/v1/auth/me', token=response.json()['session_token'])
    assert profile.status_code == 200
    assert profile.json()['companies'] == [{'companyId': 101, 'displayName': 'Industry 101', 'permissions': []}]
    assert not case.h.permissions


def test_unknown_identity_and_uncertain_commit_never_deliver_a_token(case):
    case.h.failure = 'commit_after'
    assert authenticate(case, email='unknown@example.invalid').status_code == 503


def test_uncertain_session_commit_never_delivers_the_committed_secret(case, monkeypatch):
    from app import local_auth
    reserve = local_auth.reserve_attempt
    def reserve_then_fail(*args, **kwargs):
        reserve(*args, **kwargs)
        case.h.failure = 'commit_after'
    monkeypatch.setattr(local_auth, 'reserve_attempt', reserve_then_fail)
    response = authenticate(case)
    assert response.status_code == 503 and 'session_token' not in response.json()
    assert len(case.h.rows) == 1  # Durable uncertainty must not trigger auto-retry.


@pytest.mark.parametrize('headers', [
    {'Origin': 'https://evil.invalid'}, {'Origin': ''}, {'Sec-Fetch-Site': 'cross-site'},
    {'Authorization': 'Bearer invalid'},
])
def test_login_rejects_cross_origin_or_bearer_before_password(case, headers):
    response = case.request('POST', '/api/v1/auth/local/login', headers=headers,
        json={'email': 'pilot1@example.invalid', 'password': case.passwords[17]})
    assert response.status_code == 403 and not case.h.rows and not case.h.buckets


def test_fail_closed_runtime_and_invalid_json(case):
    with pytest.raises(ValueError):
        LocalPasswordLogin(runtime=case.runtime, qualification_guard=Mock(return_value=None))
    assert case.request('GET', '/api/v1/auth/local/readiness').status_code == 200
    case.login.guard.side_effect = RuntimeError('private-diagnostic')
    assert case.request('GET', '/api/v1/auth/local/readiness').status_code == 503
    case.login.guard.side_effect = None
    malformed = case.request('POST', '/api/v1/auth/local/login', content='{"password": "one", "password": "two"}', headers={'Content-Type': 'application/json'})
    assert malformed.status_code == 401 and 'one' not in malformed.text
    case.app.state.local_auth_runtime = None
    assert authenticate(case).status_code == 403


def test_schema_compiles_with_existing_composite_identity_and_no_session_copy():
    credential = str(CreateTable(LocalCredentialRecord.__table__).compile(dialect=postgresql.dialect()))
    assert 'REFERENCES external_identities (id, user_id)' in credential
    assert 'UNIQUE (email)' in credential and 'UNIQUE (credential_id)' in credential
    assert 'argon2id' in credential
    bucket = str(CreateTable(LocalLoginBucket.__table__).compile(dialect=postgresql.dialect()))
    assert 'TIMESTAMP WITH TIME ZONE' in bucket


def test_reload_restores_only_a_valid_same_origin_session(case):
    from app.api.routes.local_auth import SESSION_COOKIE
    issued = authenticate(case)
    token = issued.json()['session_token']
    headers = {'Cookie': f'{SESSION_COOKIE}={token}'}
    restored = case.request('POST', '/api/v1/auth/local/session', headers=headers)
    assert restored.status_code == 200
    assert {key: restored.json()[key] for key in issued.json()} == issued.json()
    assert restored.json()['profile']['companies'][0]['displayName'] == 'Industry 101'
    assert 'no-store' in restored.headers['cache-control']
    profile = case.request('GET', '/api/v1/auth/me', token=token).json()
    assert profile['companies'][0]['displayName'] == 'Industry 101'
    assert [company['companyId'] for company in profile['companies']] == [101]
    # A cookie cannot authenticate the existing business/bearer surface.
    assert case.request('GET', '/api/v1/auth/me', headers=headers).status_code == 401
    denied = case.request('POST', '/api/v1/auth/local/session', headers={**headers, 'Origin': 'https://evil.invalid'})
    assert denied.status_code == 403
    assert case.request('POST', '/api/v1/auth/local/session', headers={**headers, 'Sec-Fetch-Site': 'cross-site'}).status_code == 403
    assert case.request('POST', '/api/v1/auth/local/session').status_code == 401
    logout = case.request('POST', '/api/v1/auth/logout', token=token)
    assert logout.status_code == 204 and 'Max-Age=0' in logout.headers['set-cookie']
    assert case.request('POST', '/api/v1/auth/local/session', headers=headers).status_code == 401


def test_profile_names_for_zero_grants_never_grant_business_access(case):
    from app.api.routes.local_auth import SESSION_COOKIE
    issued = authenticate(case)
    token = issued.json()['session_token']
    case.h.permissions.clear()
    profile = case.request('GET', '/api/v1/auth/me', token=token)
    assert profile.status_code == 200
    assert profile.json()['companies'] == [{'companyId': 101, 'displayName': 'Industry 101', 'permissions': []}]
    case.h.now += timedelta(hours=9)
    assert case.request('POST', '/api/v1/auth/local/session', headers={'Cookie': f'{SESSION_COOKIE}={token}'}).status_code == 401
