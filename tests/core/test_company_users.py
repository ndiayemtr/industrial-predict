"""Existing professional session harness plus real tenant SQL in SQLite memory."""
from datetime import timedelta
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.local_credential import LocalCredentialRecord
from app.api.routes import company_users as users
from app.api.routes.professional_business import Company, create_professional_business_router
from core.test_local_auth import case, authenticate


@pytest.fixture
def catalog():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False})
    for model in (Company, users.LocalUserRecord, users.MembershipRecord, LocalCredentialRecord): model.__table__.create(engine)
    with engine.connect() as connection, Session(connection) as db:
        db.add_all([Company(id=101, name='One', code='ONE'), Company(id=102, name='Two', code='TWO')])
        db.add_all([users.LocalUserRecord(id=i, state='suspended' if i == 19 else 'active') for i in (17, 18, 19)])
        db.add_all([users.MembershipRecord(id=51, user_id=17, company_id=101, state='active', role='company_admin'),
            users.MembershipRecord(id=52, user_id=18, company_id=102, state='active', role='company_admin'),
            users.MembershipRecord(id=53, user_id=19, company_id=101, state='inactive', role='reader')])
        db.commit()
        yield db
    engine.dispose()


@pytest.fixture
def api(catalog, case, monkeypatch):
    for row in case.h.memberships: row['role'] = 'company_admin'
    for row in case.h.permissions: row['role'] = 'company_admin'
    case.h.permissions.extend({'membership_id': n, 'role': 'company_admin', 'permission': 'memberships:manage'} for n in (51, 52))
    reader = users.read_company_users
    read = Mock(side_effect=lambda db, company, page, size: reader(catalog, company, page, size))
    monkeypatch.setattr(users, 'read_company_users', read)
    monkeypatch.setattr('app.b2b_runtime.event.listen', Mock())
    monkeypatch.setattr('app.b2b_runtime.event.remove', Mock())
    case.app.include_router(users.create_company_users_router(runtime=case.runtime, profile=case.profile))
    case.app.include_router(create_professional_business_router(runtime=case.runtime, profile=case.profile))
    return case, read


def test_real_query_is_scoped_paginated_and_minimal(catalog):
    page = users.read_company_users(catalog, 101)
    assert page['total'] == 2 and [u['userId'] for u in page['items']] == [17, 19]
    assert page['items'][1] == {'userId': 19, 'role': 'reader', 'accountState': 'suspended', 'membershipState': 'inactive'}
    assert all(set(row) == {'userId', 'role', 'accountState', 'membershipState'} for row in page['items'])
    assert users.read_company_users(catalog, 102)['items'][0]['userId'] == 18
    assert users.read_company_users(catalog, 101, 2, 1)['items'][0]['userId'] == 19
    empty = users.read_company_users(catalog, 999)
    assert empty['items'] == [] and empty['total'] == empty['pages'] == 0


def test_authorized_sessions_see_only_their_company(api):
    case, read = api
    for index, expected in [(1, [17, 19]), (2, [18])]:
        token = authenticate(case, index).json()['session_token']
        result = case.request('GET', users.COMPANY_USERS_PATH, token=token, headers={'X-Company-ID': str(100 + index)})
        assert result.status_code == 200 and result.headers['cache-control'] == 'no-store'
        assert [row['userId'] for row in result.json()['items']] == expected
        read.reset_mock()
        assert case.request('GET', users.COMPANY_USERS_PATH, token=token,
            headers={'X-Company-ID': str(103 - index)}).status_code == 403
        read.assert_not_called()


@pytest.mark.parametrize('token', [None, 'invalid', 'A' * 43])
def test_absent_invalid_unknown_sessions_are_refused_before_read(api, token):
    case, read = api
    assert case.request('GET', users.COMPANY_USERS_PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 401
    read.assert_not_called()


def test_no_implicit_permission_from_company_admin_role(api):
    case, read = api
    token = authenticate(case).json()['session_token']
    case.h.permissions[:] = [p for p in case.h.permissions if p['permission'] != 'memberships:manage']
    assert case.request('GET', users.COMPANY_USERS_PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 403
    read.assert_not_called()


@pytest.mark.parametrize('change', ['revoked', 'expired', 'inactive'])
def test_expiry_revocation_and_inactive_membership(api, change):
    case, read = api
    token = authenticate(case).json()['session_token']
    if change == 'revoked': case.request('POST', '/api/v1/auth/logout', token=token)
    elif change == 'expired': case.h.now += timedelta(days=1)
    else: case.h.memberships[0]['state'] = 'inactive'
    assert case.request('GET', users.COMPANY_USERS_PATH, token=token,
        headers={'X-Company-ID': '101'}).status_code == (403 if change == 'inactive' else 401)
    read.assert_not_called()


@pytest.mark.parametrize('query', ['user_id=18', 'company_id=102', 'page=1&page=2', 'page_size=101'])
def test_no_arbitrary_target_or_unbounded_page(api, query):
    case, read = api
    token = authenticate(case).json()['session_token']
    response = case.request('GET', users.COMPANY_USERS_PATH + '?' + query, token=token, headers={'X-Company-ID': '101'})
    assert response.status_code == (422 if query == 'page_size=101' else 403)
    read.assert_not_called()


def test_empty_response_and_no_write_method(api):
    case, read = api
    token = authenticate(case).json()['session_token']
    read.side_effect = None
    read.return_value = {'companyId': 101, 'items': [], 'total': 0, 'page': 1, 'page_size': 20, 'pages': 0}
    assert case.request('GET', users.COMPANY_USERS_PATH, token=token, headers={'X-Company-ID': '101'}).json()['items'] == []
    assert case.request('POST', users.COMPANY_USERS_PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 405
