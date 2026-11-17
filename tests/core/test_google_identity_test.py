"""Integration identity mode: real local SQLite/JOSE, synthetic Google transport."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import socket
import sqlite3
from urllib.parse import parse_qs, urlsplit

from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import httpx
import jwt
import pytest
from sqlalchemy.engine import Engine

from app import google_identity_test as m
from app.core.oidc_config import OidcConfig
from app.core.oidc_transactions import OidcTransactionManager, TransactionRejected, TransactionCommitUncertain

NOW = datetime(2026, 11, 17, 12, tzinfo=timezone.utc)


def config(**changes):
    return OidcConfig(**(dict(issuer='https://accounts.google.com', client_id='synthetic-client',
        callback_url=m.ORIGIN + m.CALLBACK, signature_algorithms=('RS256',), deployment_mode='development',
        transaction_ttl_seconds=300, clock_skew_seconds=0, max_id_token_age_seconds=300) | changes))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*a, **k):
        raise AssertionError('External network forbidden')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(httpx.HTTPTransport, 'handle_request', forbidden)
    monkeypatch.setattr(Engine, 'connect', forbidden)


@pytest.fixture
def flow(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())) | {'kid': 'synthetic-key', 'alg': 'RS256'}
    context = {'calls': [], 'now': NOW, 'nonce': None, 'changes': {}, 'invalid': False}

    def response(data):
        return httpx.Response(200, headers={'content-type': 'application/json'},
                              stream=httpx.ByteStream(json.dumps(data).encode()))

    def provider(request):
        context['calls'].append(str(request.url))
        if request.method == 'GET':
            assert str(request.url) == 'https://www.googleapis.com/oauth2/v3/certs'
            return response({'keys': [jwk]})
        assert str(request.url) == 'https://oauth2.googleapis.com/token'
        form = parse_qs(request.content.decode())
        assert form['redirect_uri'] == [m.ORIGIN + m.CALLBACK]
        assert len(form['code_verifier'][0]) == 43
        claims = dict(iss='https://accounts.google.com', sub='synthetic-stable-subject', aud='synthetic-client',
            exp=int(context['now'].timestamp()) + 120, iat=int(context['now'].timestamp()),
            nonce=context['nonce'], email=m.IDENTITY_TEST_ACCOUNT, email_verified=True) | context['changes']
        if context.get('omit_hd'):
            claims.pop('hd', None)
        token = jwt.encode(claims, key, algorithm='RS256', headers={'kid': 'synthetic-key'})
        if context['invalid']:
            token = token.rsplit('.', 1)[0] + '.aW52YWxpZA'
        return response({'id_token': token, 'access_token': 'SYNTHETIC_GOOGLE_TOKEN',
                         'refresh_token': 'SYNTHETIC_REFRESH_TOKEN'})

    context['transport'] = httpx.MockTransport(provider)
    context['encryption_key'] = Fernet.generate_key()
    app = m.create_identity_test_app(integration_test=True, config=config(), encryption_key=context['encryption_key'],
        transaction_file=tmp_path / 'transactions.sqlite3', client_secret_loader=lambda: 'synthetic-secret',
        transport=context['transport'], clock=lambda: context['now'])
    with TestClient(app, base_url=m.ORIGIN, follow_redirects=False) as browser:
        context.update(browser=browser, app=app, file=tmp_path / 'transactions.sqlite3')
        yield context


def begin(flow):
    response = flow['browser'].get(m.START)
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers['location']).query)
    assert query['code_challenge_method'] == ['S256'] and query['scope'] == ['openid email']
    assert 'Secure' in response.headers['set-cookie'] and 'HttpOnly' in response.headers['set-cookie']
    assert 'SameSite=lax' in response.headers['set-cookie']
    flow['nonce'] = query['nonce'][0]
    return query['state'][0]


def complete(flow, state, **kwargs):
    return flow['browser'].get(m.CALLBACK, params={'state': state, 'code': 'synthetic-code'}, **kwargs)


def test_success_is_only_a_non_sensitive_identity_result(flow):
    state = begin(flow)
    assert flow['nonce'].encode() not in flow['file'].read_bytes()
    response = complete(flow, state, headers={'Sec-Fetch-Site': 'cross-site'})
    assert response.status_code == 200
    assert '"verified":true,"professionalAccess":false' in response.text
    assert m.BRIDGE in response.text and 'window.opener' in response.text
    for forbidden in ('session_token', 'access_token', 'refresh_token', 'synthetic-stable-subject',
                      'synthetic@factory.example', 'SYNTHETIC_GOOGLE_TOKEN', 'synthetic-secret'):
        assert forbidden not in response.text
    assert response.headers['cache-control'] == 'no-store'
    assert 'Max-Age=0' in response.headers['set-cookie']
    for path in ('/api/v1/auth/me', '/api/v1/auth/logout', '/api/v1/companies', '/docs', '/openapi.json'):
        assert flow['browser'].get(path).status_code == 404


@pytest.mark.parametrize('changes', [dict(nonce='wrong-nonce'), dict(aud='other-client'),
    dict(iss='https://evil.example'), dict(exp=int(NOW.timestamp())-1), dict(sub=''), dict(email_verified=False)])
def test_claim_refusals_use_real_signatures(flow, changes):
    flow['changes'] = changes
    assert complete(flow, begin(flow)).status_code == 403


def test_invalid_signature_is_denied(flow):
    flow['invalid'] = True
    assert complete(flow, begin(flow)).status_code == 403


def test_wrong_state_or_browser_binding_never_contacts_provider(flow):
    state = begin(flow)
    binding = flow['browser'].cookies[m.COOKIE]
    assert complete(flow, 'A' * 43).status_code == 403
    assert flow['calls'] == []
    flow['browser'].cookies.clear()
    flow['browser'].cookies.set(m.COOKIE, 'B' * 43)
    assert complete(flow, state).status_code == 403
    assert flow['calls'] == []
    flow['browser'].cookies.clear()
    flow['browser'].cookies.set(m.COOKIE, binding)
    assert complete(flow, state).status_code == 200


def test_replay_is_refused_before_provider_exchange(flow):
    state = begin(flow)
    binding = flow['browser'].cookies[m.COOKIE]
    assert complete(flow, state).status_code == 200
    calls = len(flow['calls'])
    flow['browser'].cookies.set(m.COOKIE, binding)
    assert complete(flow, state).status_code == 403
    assert len(flow['calls']) == calls


def test_expiry_and_provider_cancel_are_terminal(flow):
    state = begin(flow)
    flow['now'] += timedelta(seconds=300)
    assert complete(flow, state).status_code == 403
    assert not flow['calls']
    state = begin(flow)
    binding = flow['browser'].cookies[m.COOKIE]
    assert flow['browser'].get(m.CALLBACK, params={'state': state, 'error': 'access_denied'}).status_code == 403
    flow['browser'].cookies.set(m.COOKIE, binding)
    assert complete(flow, state).status_code == 403
    assert not flow['calls']


@pytest.mark.parametrize('path', [m.START, m.READINESS, m.CALLBACK])
def test_wrong_public_origin_is_refused(flow, path):
    assert flow['browser'].get(path, headers={'Host': 'evil.example'}).status_code == 503
    assert not flow['calls']


def test_untrusted_origin_and_forged_forwarded_headers_are_rejected(flow):
    assert flow['browser'].get(m.START, headers={'Origin': 'https://evil.example'}).status_code == 503
    assert flow['browser'].get(m.START, headers={'Sec-Fetch-Site': 'cross-site'}).status_code == 503
    assert flow['browser'].get('http://127.0.0.1:8002' + m.START, headers={
        'Forwarded': 'proto=https;host=localhost:4443', 'X-Forwarded-Proto': 'https',
        'X-Forwarded-Host': 'localhost:4443'}).status_code == 503
    state = begin(flow)
    assert complete(flow, state, headers={'Origin': 'https://evil.example'}).status_code == 403
    assert not flow['calls']


def test_readiness_is_mode_specific_without_google_call(flow):
    response = flow['browser'].get(m.READINESS)
    assert response.json() == {'profile': 'google-identity-integration', 'bridgeVersion': m.BRIDGE}
    assert not flow['calls']


def test_duplicate_state_code_or_binding_is_not_accepted(flow):
    state = begin(flow)
    binding = flow['browser'].cookies[m.COOKIE]
    for params in ([('state', state), ('state', state), ('code', 'synthetic-code')],
                   [('state', state), ('code', 'synthetic-code'), ('code', 'synthetic-code')]):
        flow['browser'].cookies.set(m.COOKIE, binding)
        assert flow['browser'].get(m.CALLBACK, params=params).status_code == 403
    response = complete(flow, state, headers={'Cookie': f'{m.COOKIE}={binding}; {m.COOKIE}={binding}'})
    assert response.status_code == 403
    assert not flow['calls']


def test_exact_gmail_identity_is_verified_without_professional_assurance(flow):
    # A Google-verified sub is sufficient for this informational result. The
    # professional policy remains separate, never a grant.
    flow['omit_hd'] = True
    assert complete(flow, begin(flow)).status_code == 200


def test_other_gmail_account_is_rejected(flow):
    flow['changes'] = {'email': 'other-test-account@gmail.com'}
    assert complete(flow, begin(flow)).status_code == 403


def manager(store):
    return OidcTransactionManager(config=config(), store=store, clock=lambda: NOW,
                                  allowed_return_targets=('identity-test',))


def test_durable_encrypted_records_atomic_consumption_and_restart(tmp_path):
    path = tmp_path / 'transactions.sqlite3'
    key = Fernet.generate_key()
    store = m.IntegrationTransactionStore(path, encryption_key=key)
    transactions = manager(store)
    start = transactions.create(return_target='identity-test')
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT count(*) FROM identity_test_transactions').fetchone() == (1,)
    def consume():
        try:
            transactions.consume(state=start.state, browser_binding=start.browser_binding)
            return True
        except TransactionRejected:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: consume(), range(2))) == [False, True]
    assert start.nonce.encode() not in path.read_bytes()
    start = transactions.create(return_target='identity-test')
    restarted = manager(m.IntegrationTransactionStore(path, encryption_key=key))
    with pytest.raises(TransactionRejected):
        restarted.consume(state=start.state, browser_binding=start.browser_binding)
    with pytest.raises(TransactionRejected):
        transactions.consume(state=start.state, browser_binding=start.browser_binding)


def test_commit_uncertainty_never_returns_identity(tmp_path, monkeypatch):
    store = m.IntegrationTransactionStore(tmp_path / 'transactions.sqlite3', encryption_key=Fernet.generate_key())
    transaction_manager = manager(store)
    start = transaction_manager.create(return_target='identity-test')
    original = store._connect
    class UncertainConnection:
        def __init__(self): self.db = original()
        def execute(self, *args): return self.db.execute(*args)
        def commit(self): self.db.commit(); raise sqlite3.OperationalError('synthetic lost acknowledgement')
        def close(self): self.db.close()
    monkeypatch.setattr(store, '_connect', UncertainConnection)
    with pytest.raises(TransactionCommitUncertain):
        transaction_manager.consume(state=start.state, browser_binding=start.browser_binding)
    monkeypatch.setattr(store, '_connect', original)
    with pytest.raises(TransactionRejected):
        transaction_manager.consume(state=start.state, browser_binding=start.browser_binding)


def test_opt_in_and_callback_are_closed_before_creating_store(tmp_path):
    for changes in ({}, {'integration_test': True, 'config': config(callback_url='https://other.example/callback')}):
        args = dict(config=config(), encryption_key=Fernet.generate_key(),
                    transaction_file=tmp_path / 'never-created.sqlite3', client_secret_loader=lambda: 'synthetic') | changes
        with pytest.raises(ValueError):
            m.create_identity_test_app(**args)
    assert not list(tmp_path.iterdir())


def test_other_sqlite_database_is_not_adopted(tmp_path):
    path = tmp_path / 'other.sqlite3'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE unrelated (id INTEGER)')
    with pytest.raises(m.TransactionStoreUnavailable):
        m.IntegrationTransactionStore(path, encryption_key=Fernet.generate_key())
