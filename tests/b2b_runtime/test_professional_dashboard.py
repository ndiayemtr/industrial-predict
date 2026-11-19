"""In-process ASGI and transactional doubles; no real identity or industrial DB."""
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from b2b_runtime.test_browser_auth import case, offline, request, callback, payload
from app.core.caller_session import CallerProviderUnavailable

pytestmark = pytest.mark.parametrize('case', [True], indirect=True)
PATH = '/api/v1/professional/dashboard'
QUERY = '?company_id=2&start_time=2026-01-01T00:00:00Z&end_time=2026-01-02T00:00:00Z'


@pytest.fixture
def service(case, monkeypatch):
    # The transactional interpreter is not an ORM Session event target.
    # A separate real-Session regression below exercises the commit barrier.
    monkeypatch.setattr('app.b2b_runtime.event', NS(listen=Mock(), remove=Mock()))
    case.h.memberships[0].update(company_id=2, role='reader')
    case.h.permissions = [dict(membership_id=51, role='reader', permission=p)
                          for p in ('companies:read', 'assets:read', 'measurements:read')]
    body = {'scope': {'company_id': 2, 'site_id': None, 'equipment_id': None}}
    factory = Mock(return_value=NS(get_dashboard=Mock(return_value=NS(model_dump=lambda **kw: body))))
    monkeypatch.setattr('app.services.dashboard_service.DashboardService', factory)
    return factory


def test_authorized_reader_reuses_service_in_same_transaction(case, service):
    response = request(case, path=PATH + QUERY)
    assert response.status_code == 200
    assert response.json()['scope']['company_id'] == 2
    assert response.headers['cache-control'] == 'no-store'
    assert service.call_count == 1
    assert service.call_args.args[0].h is case.h
    assert service.return_value.get_dashboard.call_args.kwargs['company_id'] == 2
    assert 'commit' not in case.h.events


@pytest.mark.parametrize('fault,code', [('foreign', 403), ('suspended', 403), ('inactive', 403),
    ('missing_grant', 403), ('role_only', 403), ('unknown_session', 401), ('revoked', 401)])
def test_denial_precedes_any_business_read(case, service, fault, code):
    path = PATH + QUERY
    headers = case.headers
    if fault == 'foreign':
        path = path.replace('company_id=2', 'company_id=3')
    elif fault == 'suspended':
        case.h.users[0]['state'] = 'suspended'
    elif fault == 'inactive':
        case.h.memberships[0]['state'] = 'inactive'
        case.h.permissions.clear()
    elif fault == 'missing_grant':
        case.h.permissions.pop()
    elif fault == 'role_only':
        case.h.permissions.clear()
    elif fault == 'unknown_session':
        headers = {**headers, 'Authorization': 'Bearer ' + 'A' * 43}
    elif fault == 'revoked':
        case.h.rows[case.issued.record.reference.digest]['revoked_at'] = case.h.now
    response = request(case, path=path, headers=headers)
    assert response.status_code == code
    service.assert_not_called()
    assert response.headers['cache-control'] == 'no-store'


def test_removed_permission_is_effective_on_next_read(case, service):
    assert request(case, path=PATH + QUERY).status_code == 200
    service.reset_mock()
    case.h.permissions.pop()
    assert request(case, path=PATH + QUERY).status_code == 403
    service.assert_not_called()


@pytest.mark.parametrize('extra', ['&company_id=3', '&site_id=9', '&session_token=private'])
def test_ambiguous_or_extended_scope_refused(case, service, extra):
    assert request(case, path=PATH + QUERY + extra).status_code == 403
    service.assert_not_called()


def test_cross_origin_and_failed_qualification_refused(case, service):
    assert request(case, path=PATH + QUERY, headers={**case.headers, 'Origin': 'https://other.test'}).status_code == 403
    case.state.guard.side_effect = CallerProviderUnavailable()
    assert request(case, path=PATH + QUERY).status_code == 503
    service.assert_not_called()


def test_readiness_distinguishes_dashboard_and_legacy_surface_stays_closed(case, service):
    response = request(case, path='/api/v1/auth/readiness', headers={})
    assert response.json()['profile'] == 'professional-dashboard'
    for path in ('/api/v1/dashboard' + QUERY, '/api/v1/companies/', '/api/v1/sites/'):
        assert request(case, path=path).status_code == 404
    service.assert_not_called()


def test_unknown_identity_cannot_create_session_even_in_dashboard_profile(case, service):
    before = dict(case.h.rows)
    case.lookup.return_value = ()
    response = callback(case)
    assert response.status_code == 403
    assert payload(response)['error'] == 'denied'
    assert case.h.rows == before
    service.assert_not_called()
