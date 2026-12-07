"""Offline permissions/capabilities reads. No DEV database or permission writes."""
from copy import deepcopy
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.api.routes import company_user_access as api_module
from app.api.routes.professional_business import Company
from app.models.local_credential import LocalCredentialRecord
from app.models.professional_account import LocalUserRecord, MembershipRecord, MembershipPermissionRecord
from app.services import professional_capabilities as catalog_module
from app.services.professional_capabilities import read_collaborator_access
from core.test_local_auth import case, authenticate


@pytest.fixture
def catalog():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False})
    for model in (Company, LocalUserRecord, MembershipRecord, MembershipPermissionRecord, LocalCredentialRecord):
        model.__table__.create(engine)
    with engine.connect() as connection, Session(connection) as db:
        db.add_all([Company(id=101, name='One', code='ONE'), Company(id=102, name='Two', code='TWO')])
        db.add_all([LocalUserRecord(id=i, state='suspended' if i == 19 else 'active') for i in (17, 18, 19, 20)])
        db.add_all([MembershipRecord(id=51, user_id=17, company_id=101, role='company_admin', state='active'),
                    MembershipRecord(id=52, user_id=18, company_id=102, role='company_admin', state='active'),
                    MembershipRecord(id=53, user_id=19, company_id=101, role='reader', state='inactive'),
                    MembershipRecord(id=54, user_id=20, company_id=101, role='reader', state='active')])
        db.add_all([MembershipPermissionRecord(membership_id=51, role='company_admin', permission=p)
                    for p in ('companies:read', 'assets:read', 'measurements:read', 'memberships:manage')])
        db.add(MembershipPermissionRecord(membership_id=53, role='reader', permission='predictions:read'))
        db.commit()
        yield db
    engine.dispose()


def actions(result):
    return {(c['module'], c['action']): c for c in result['capabilities']}


def test_real_scoped_query_minimal_dto_no_write(catalog):
    statements = []
    def observe(conn, cursor, statement, params, context, many): statements.append(statement)
    event.listen(catalog.connection(), 'before_cursor_execute', observe)
    try:
        result = read_collaborator_access(catalog, company_id=101, user_id=17)
        assert result['scope'] == dict(companyId=101, level='COMPANY', siteIds=None, equipmentIds=None)
        assert result['resourceAuthorization'] == 'NOT_EVALUATED'
        assert result['assignedPermissions'] == result['effectivePermissions']
        assert all(s.lstrip().startswith('SELECT') for s in statements) and len(statements) == 2
        assert 'password_hash' not in statements[1] and 'credential_id' not in statements[1]
        query = statements[0].lower()
        assert not any(word in query for word in ('credential', 'email', 'session', 'password', 'subject'))
        assert set(result) == {'catalogVersion', 'userId', 'companyId', 'membershipId', 'role', 'accountState',
            'membershipState', 'assignedPermissions', 'effectivePermissions', 'incompatibilities', 'scope', 'resourceAuthorization', 'capabilities'}
        assert not catalog.new and not catalog.dirty and not catalog.deleted
        assert read_collaborator_access(catalog, company_id=101, user_id=18) is None
        assert read_collaborator_access(catalog, company_id=101, user_id=999) is None
    finally:
        event.remove(catalog.connection(), 'before_cursor_execute', observe)


def test_missing_permission_vs_unavailable_vs_precondition(catalog):
    before = actions(read_collaborator_access(catalog, company_id=101, user_id=17))
    assert before['dashboard', 'read']['status'] == 'AUTHORIZED'
    assert before['predictions', 'read']['status'] == 'FORBIDDEN'
    assert before['predictions', 'analyze_p101']['reason'] == 'MISSING_PERMISSION'
    assert before['sites', 'update']['status'] == 'UNAVAILABLE'
    assert before['sites', 'update']['permissionStatus'] == 'NOT_DEFINED'
    assert before['notifications', 'read']['availability'] == 'FUTURE'
    assert before['invitations', 'read']['status'] == 'UNAVAILABLE'
    # Synthetic test data only; no SQL runs against DEV.
    catalog.add_all([MembershipPermissionRecord(membership_id=51, role='company_admin', permission=p)
                     for p in ('predictions:read', 'predictions:analyze')]); catalog.flush()
    after = actions(read_collaborator_access(catalog, company_id=101, user_id=17, invitations_installed=True))
    assert after['predictions', 'read']['status'] == 'AUTHORIZED'
    assert after['predictions', 'analyze_p101']['status'] == 'PRECONDITION_REQUIRED'
    assert after['invitations', 'read']['status'] == 'AUTHORIZED'
    assert after['invitations', 'create']['status'] == 'PRECONDITION_REQUIRED'
    assert after['recommendations', 'read']['status'] == 'UNAVAILABLE'


def test_inactive_target_retains_assigned_grants_but_no_effective_permissions(catalog):
    result = read_collaborator_access(catalog, company_id=101, user_id=19)
    assert result['assignedPermissions'] == ['predictions:read'] and result['effectivePermissions'] == []
    assert actions(result)['predictions', 'read']['reason'] == 'ACCOUNT_INACTIVE'


def test_zero_grants_and_role_ceiling(catalog):
    result = read_collaborator_access(catalog, company_id=101, user_id=20)
    assert result['assignedPermissions'] == result['effectivePermissions'] == []
    assert actions(result)['permissions', 'read_self']['status'] == 'AUTHORIZED'
    assert actions(result)['predictions', 'analyze_p101']['reason'] == 'ROLE_INCOMPATIBLE'
    assert len(result['capabilities']) == len({(c['module'], c['action']) for c in result['capabilities']})
    assert {c['module'] for c in result['capabilities']} >= {'dashboard', 'companies', 'sites', 'equipments', 'sensors',
        'measurements', 'predictions', 'recommendations', 'maintenance', 'users', 'invitations', 'permissions', 'notifications', 'reports', 'settings'}


def test_incoherent_snapshot_fails_closed_without_fabricated_identity(monkeypatch):
    monkeypatch.setattr(catalog_module,'member_labels',lambda *a,**kw:{})
    db = Mock()
    db.execute.return_value.mappings.return_value.all.return_value = [dict(membershipId=51, userId=17,
        role='reader', membershipState='active', accountState='active', permission='predictions:analyze', grantRole='reader')]
    result = read_collaborator_access(db, company_id=101, user_id=17)
    assert result['assignedPermissions'] == ['predictions:analyze'] and not result['effectivePermissions']
    assert 'ROLE_PERMISSION_MISMATCH' in result['incompatibilities']
    assert all(c['status'] == 'FORBIDDEN' for c in result['capabilities'] if c['permissionStatus'] != 'NOT_DEFINED')


@pytest.fixture
def api(catalog, case, monkeypatch):
    for row in case.h.memberships: row['role'] = 'company_admin'
    for row in case.h.permissions: row['role'] = 'company_admin'
    case.h.permissions.extend(dict(membership_id=n, role='company_admin', permission='memberships:manage') for n in (51, 52))
    read = Mock(side_effect=lambda db, **args: read_collaborator_access(catalog, **args))
    monkeypatch.setattr(api_module, 'read_collaborator_access', read)
    monkeypatch.setattr('app.b2b_runtime.event.listen', Mock())
    monkeypatch.setattr('app.b2b_runtime.event.remove', Mock())
    case.app.include_router(api_module.create_company_user_access_router(runtime=case.runtime, profile=case.profile))
    return case, read


PATH = '/api/v1/professional/users/17/access'


def test_authorized_read_isolated_from_foreign_or_absent_target(api):
    case, read = api
    token = authenticate(case).json()['session_token']; headers = {'X-Company-ID': '101'}
    before = deepcopy(case.h.permissions)
    result = case.request('GET', PATH, token=token, headers=headers)
    assert result.status_code == 200 and result.headers['cache-control'] == 'no-store'
    assert result.json()['companyId'] == 101 and result.json()['userId'] == 17
    assert case.h.permissions == before
    for target in (18, 999):
        result = case.request('GET', f'/api/v1/professional/users/{target}/access', token=token, headers=headers)
        assert result.status_code == 404 and result.json() == {'detail': 'COLLABORATOR_UNAVAILABLE'}
    read.reset_mock()
    assert case.request('GET', PATH, token=token, headers={'X-Company-ID': '102'}).status_code == 403
    read.assert_not_called()


@pytest.mark.parametrize('token', [None, 'invalid', 'A' * 43])
def test_session_required_before_subject_read(api, token):
    case, read = api
    assert case.request('GET', PATH, token=token, headers={'X-Company-ID': '101'}).status_code == 401
    read.assert_not_called()


def test_no_implicit_administration_and_no_writes(api):
    case, read = api
    token = authenticate(case).json()['session_token']; headers = {'X-Company-ID': '101'}
    for method in ('POST', 'PATCH', 'DELETE', 'PUT'):
        assert case.request(method, PATH, token=token, headers=headers).status_code == 405
    read.assert_not_called()
    case.h.permissions[:] = [p for p in case.h.permissions if p['permission'] != 'memberships:manage']
    assert case.request('GET', PATH, token=token, headers=headers).status_code == 403
    read.assert_not_called()


@pytest.mark.parametrize('change', ['origin', 'query', 'runtime', 'expired', 'membership'])
def test_admission_runtime_and_fresh_session(api, change):
    from datetime import timedelta
    case, read = api
    token = authenticate(case).json()['session_token']; headers = {'X-Company-ID': '101'}; path = PATH
    expected = 403
    if change == 'origin': headers['Origin'] = 'https://foreign.invalid'
    elif change == 'query': path += '?company_id=102'
    elif change == 'runtime': case.app.state.b2b_auth_runtime = None; expected = 503
    elif change == 'expired': case.h.now += timedelta(days=1); expected = 401
    else: case.h.memberships[0]['state'] = 'inactive'
    assert case.request('GET', path, token=token, headers=headers).status_code == expected
    read.assert_not_called()
