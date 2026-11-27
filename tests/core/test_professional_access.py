"""Real professional ASGI/session policy, synthetic SQL only; no DEV connection."""
from copy import deepcopy
from datetime import timedelta

import pytest

from app.api.routes.professional_access import ACCESS_PATH, create_professional_access_router
from app.api.routes.company_users import COMPANY_USERS_PATH, create_company_users_router
from app.api.routes.professional_business import create_professional_business_router
from core.test_local_auth import case, authenticate


@pytest.fixture
def access(case):
    case.app.include_router(create_professional_access_router(runtime=case.runtime, profile=case.profile))
    case.app.include_router(create_company_users_router(runtime=case.runtime, profile=case.profile))
    case.app.include_router(create_professional_business_router(runtime=case.runtime, profile=case.profile))
    return case


def test_identity_roles_and_permissions_are_real_and_isolated(access):
    for index in (1, 2):
        token = authenticate(access, index).json()['session_token']
        response = access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': str(100 + index)})
        assert response.status_code == 200
        assert response.headers['cache-control'] == 'no-store'
        assert response.json() == {'userId': 16 + index, 'companyId': 100 + index, 'role': 'reader',
            'permissions': ['assets:read', 'companies:read', 'measurements:read'],
            'scope': {'companyId': 100 + index, 'siteIds': None}}
        assert access.request('GET', ACCESS_PATH, token=token,
            headers={'X-Company-ID': str(103 - index)}).status_code == 403


@pytest.mark.parametrize('token', [None, 'invalid', 'A' * 43])
def test_missing_invalid_or_unknown_session(access, token):
    result = access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'})
    assert result.status_code == 401
    assert result.headers['www-authenticate'] == 'Bearer'


def test_expired_and_revoked_sessions(access):
    token = authenticate(access).json()['session_token']
    assert access.request('POST', '/api/v1/auth/logout', token=token).status_code == 204
    assert access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 401
    token = authenticate(access).json()['session_token']
    access.h.now += timedelta(days=1)
    assert access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 401


def test_admin_role_has_no_implicit_grants_and_empty_permissions_are_visible(access):
    for row in access.h.memberships:
        if row['user_id'] == 17: row['role'] = 'company_admin'
    for row in access.h.permissions:
        if row['membership_id'] == 51: row['role'] = 'company_admin'
    token = authenticate(access).json()['session_token']
    before = deepcopy(access.h.permissions)
    first = access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'}).json()
    assert first['role'] == 'company_admin'
    assert 'companies:update' not in first['permissions']
    assert access.h.permissions == before
    access.h.permissions[:] = [p for p in access.h.permissions if p['membership_id'] != 51]
    result = access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'})
    assert result.status_code == 200 and result.json()['permissions'] == []


@pytest.mark.parametrize('role', ['reader', 'company_admin'])
def test_active_member_can_login_and_read_own_access_without_business_grants(access, role):
    access.h.memberships[0]['role'] = role
    access.h.permissions[:] = [p for p in access.h.permissions if p['membership_id'] != 51]
    before = deepcopy((access.h.memberships, access.h.permissions, access.h.credentials))
    response = authenticate(access)
    assert response.status_code == 200
    token = response.json()['session_token']
    me = access.request('GET', '/api/v1/auth/me', token=token)
    assert me.status_code == 200
    assert me.json()['companies'] == [{'companyId': 101, 'displayName': None, 'permissions': []}]
    result = access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'})
    assert result.status_code == 200 and result.json()['role'] == role and result.json()['permissions'] == []
    for path in ['/api/v1/equipments', '/api/v1/measurements', COMPANY_USERS_PATH + '?page=1']:
        assert access.request('GET', path, token=token, headers={'X-Company-ID': '101'}).status_code == 403
    assert access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '102'}).status_code == 403
    assert (access.h.memberships, access.h.permissions, access.h.credentials) == before


def test_inactive_membership_or_suspended_account_is_refused(access):
    token = authenticate(access).json()['session_token']
    access.h.memberships[0]['state'] = 'inactive'
    assert access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 403
    access.h.memberships[0]['state'] = 'active'
    access.h.users[0]['state'] = 'suspended'
    assert access.request('GET', ACCESS_PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 403


@pytest.mark.parametrize('query', ['user_id=18', 'company_id=102', 'site_id=1', 'site_id=2&site_id=1'])
def test_no_arbitrary_user_or_company_or_invented_site_scope(access, query):
    token = authenticate(access).json()['session_token']
    assert access.request('GET', ACCESS_PATH + '?' + query, token=token,
        headers={'X-Company-ID': '101'}).status_code == 403


@pytest.mark.parametrize('headers', [{}, {'X-Company-ID': '0'}, {'X-Company-ID': '102'},
    {'X-Company-ID': '101', 'Origin': 'https://foreign.invalid'},
    {'X-Company-ID': '101', 'Sec-Fetch-Site': 'cross-site'}])
def test_company_and_origin_boundaries(access, headers):
    token = authenticate(access).json()['session_token']
    assert access.request('GET', ACCESS_PATH, token=token, headers=headers).status_code == 403
