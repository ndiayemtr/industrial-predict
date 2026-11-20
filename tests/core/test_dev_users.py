"""Local demo on ASGI only. No Google, PostgreSQL or listening server."""
import asyncio
import json
from unittest.mock import Mock

import httpx
import pytest

from app.dev_users import create_app, main, ORIGIN, PREFIX, TTL
from app.application_session_store import session_reference


@pytest.fixture
def client(monkeypatch):
    # Windows needs its loop wakeup pair before network bans are installed.
    loop = asyncio.new_event_loop()
    monkeypatch.setattr('sqlalchemy.create_engine', Mock(side_effect=AssertionError('SQL forbidden')))
    monkeypatch.setattr('socket.socket.connect', Mock(side_effect=AssertionError('Network forbidden')))
    monkeypatch.setattr('socket.getaddrinfo', Mock(side_effect=AssertionError('DNS forbidden')))
    now = [100.0]
    app = create_app(demo=True, clock=lambda: now[0])

    def request(method, path, *, token=None, headers=None, peer='127.0.0.1', application=None, **kwargs):
        merged = {'Origin': ORIGIN, 'Sec-Fetch-Site': 'same-origin'}
        if token is not None:
            merged['Authorization'] = 'Bearer ' + token
        merged.update(headers or {})
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application or app, client=(peer, 12345)), base_url=ORIGIN) as http:
                return await http.request(method, path, headers=merged, **kwargs)
        return loop.run_until_complete(send())
    yield request, now
    loop.close()


def select(client, user):
    response = client[0]('POST', PREFIX + '/session', json={'user': user})
    assert response.status_code == 200
    assert response.json()['identityVerified'] is False
    return response.json()['token']


def test_explicit_mode_required():
    with pytest.raises(ValueError, match='EXPLICIT_DEV_USERS_MODE_REQUIRED'):
        create_app()


def test_two_independent_scopes_and_exact_fixture_kpis(client):
    request, _ = client
    a, b = select(client, 'A'), select(client, 'B')
    assert a != b
    for token, company, expected, forbidden in [(a, 1, (2, 3, 4, 3, 12), 'UI47-COMP-B'),
                                               (b, 2, (1, 1, 2, 2, 6), 'UI47-COMP-A')]:
        response = request('GET', PREFIX + f'/companies/{company}/dashboard', token=token)
        assert response.status_code == 200
        data = response.json()
        assert tuple(data['kpis'][k] for k in ('sites', 'equipments', 'sensors', 'activeSensors', 'measurements')) == expected
        assert forbidden not in response.text
        site_codes = {s['code'] for s in data['sites']}
        equipment_codes = {e['code'] for e in data['equipments']}
        sensor_codes = {s['code'] for s in data['sensors']}
        assert all(e['site_code'] in site_codes for e in data['equipments'])
        assert all(s['equipment_code'] in equipment_codes for s in data['sensors'])
        assert all(m['sensor_code'] in sensor_codes for m in data['measurements'])
        assert response.headers['cache-control'] == 'no-store'
        assert 'set-cookie' not in response.headers
        assert request('GET', PREFIX + f'/companies/{3-company}/dashboard', token=token).status_code == 403


def test_anonymous_professional_and_fake_tokens_rejected(client):
    request, _ = client
    for token in (None, 'A' * 43, 'dev-users-v1.' + 'A' * 43):
        assert request('GET', PREFIX + '/companies/1/dashboard', token=token).status_code == 401
    token = select(client, 'A')
    with pytest.raises(Exception):
        session_reference(token)  # DEV credential cannot be a B2B bearer.


def test_logout_revokes_only_its_session_and_old_token_stays_invalid(client):
    request, _ = client
    a, b = select(client, 'A'), select(client, 'B')
    assert request('POST', PREFIX + '/logout', token=a).status_code == 204
    assert request('GET', PREFIX + '/companies/1/dashboard', token=a).status_code == 401
    assert request('GET', PREFIX + '/companies/2/dashboard', token=b).status_code == 200
    assert select(client, 'A') != a


def test_expiry_and_restart_invalidate_sessions(client):
    request, now = client
    token = select(client, 'A')
    now[0] += TTL
    assert request('GET', PREFIX + '/companies/1/dashboard', token=token).status_code == 401
    token = select(client, 'A')
    assert request('GET', PREFIX + '/companies/1/dashboard', token=token,
                   application=create_app(demo=True)).status_code == 401


@pytest.mark.parametrize('headers,peer', [({'Host': 'evil.test'}, '127.0.0.1'),
    ({'Origin': 'http://evil.test'}, '127.0.0.1'), ({'Sec-Fetch-Site': 'cross-site'}, '127.0.0.1'),
    ({'X-Forwarded-Host': '127.0.0.1:4450'}, '127.0.0.1'), ({}, '192.0.2.10')])
def test_local_boundary(client, headers, peer):
    assert client[0]('POST', PREFIX + '/session', json={'user': 'A'}, headers=headers, peer=peer).status_code == 403


def test_unknown_users_and_client_supplied_company_denied(client):
    request, _ = client
    assert request('POST', PREFIX + '/session', json={'user': 'real-user'}).status_code == 403
    assert request('POST', PREFIX + '/session', json={'user': 'A', 'company_id': 2}).status_code == 422


def test_professional_and_historical_apis_never_mounted(client):
    for path in ('/api/v1/auth/me', '/auth/oidc/google/start', '/api/v1/companies', '/api/v1/professional/dashboard', '/docs'):
        assert client[0]('GET', path).status_code == 404


def test_static_shell_requires_a_demo_build_and_exposes_no_professional_routes(client, tmp_path):
    (tmp_path / 'index.html').write_text('<main>DEV_USERS_TEST_SHELL</main>', encoding='utf-8')
    marker = tmp_path / 'dev-users-profile.json'
    marker.write_text(json.dumps({'profile': 'professional-dashboard'}), encoding='utf-8')
    with pytest.raises(ValueError, match='DEV_USERS_BUILD_REQUIRED'):
        create_app(demo=True, static_root=tmp_path)
    marker.write_text(json.dumps({'profile': 'dev-users', 'origin': ORIGIN}), encoding='utf-8')
    app = create_app(demo=True, static_root=tmp_path)
    assert 'DEV_USERS_TEST_SHELL' in client[0]('GET', '/demo', application=app).text
    assert 'DEV_USERS_TEST_SHELL' in client[0]('GET', '/demo/equipments', application=app).text
    assert client[0]('GET', '/api/v1/auth/me', application=app).status_code == 404
    assert client[0]('GET', '/../../infra/development/demo-data.json', application=app).status_code == 404


def test_launcher_requires_explicit_mode_and_pins_loopback(monkeypatch, tmp_path):
    run = Mock()
    monkeypatch.setattr('uvicorn.run', run)
    for args in (['dev-users'], ['dev-users', '--demo-users', '--host', '0.0.0.0']):
        monkeypatch.setattr('sys.argv', args)
        with pytest.raises(SystemExit):
            main()
    run.assert_not_called()
    (tmp_path / 'index.html').write_text('<main>DEV only</main>', encoding='utf-8')
    (tmp_path / 'dev-users-profile.json').write_text(json.dumps({'profile': 'dev-users', 'origin': ORIGIN}), encoding='utf-8')
    monkeypatch.setattr('app.dev_users.BUILD', tmp_path)
    monkeypatch.setattr('sys.argv', ['dev-users', '--demo-users'])
    main()
    assert run.call_args.kwargs == dict(host='127.0.0.1', port=4450, proxy_headers=False,
        access_log=False, log_level='critical', workers=1, reload=False)


@pytest.mark.parametrize('user,company,codes', [
    ('A', 1, {'UI47-EQ-A-PUMP', 'UI47-EQ-A-COMP', 'UI47-EQ-A-CONV'}),
    ('B', 2, {'UI47-EQ-B-GEN'}),
])
def test_equipment_consultation_authorizes_company_before_returning_items(client, user, company, codes):
    request, _ = client
    path = PREFIX + f'/companies/{company}/equipments'
    assert request('GET', path).status_code == 401
    token = select(client, user)
    response = request('GET', path, token=token)
    assert response.status_code == 200
    data = response.json()
    assert data['company']['id'] == company
    assert {item['code'] for item in data['items']} == codes
    assert all(item['site_name'] and item['name'] and item['status'] and item['equipment_type'] for item in data['items'])
    assert response.headers['cache-control'] == 'no-store'
    # Query parameters cannot switch the path authorized through the session.
    assert request('GET', path + f'?company_id={3-company}', token=token).json() == data
    assert request('GET', PREFIX + f'/companies/{3-company}/equipments', token=token).status_code == 403
    assert request('POST', path, token=token, json={}).status_code == 405
    assert request('POST', PREFIX + '/logout', token=token).status_code == 204
    assert request('GET', path, token=token).status_code == 401
