"""AUTH-MVP assembly with synthetic session/SQL doubles; no live database."""
import json
from unittest.mock import Mock

from fastapi import FastAPI
import httpx
import pytest

from app.core.b2b_browser import BrowserAuthProfile
from app.local_auth_runtime import install_local_professional
from app.api.routes import professional_predictions as module
from b2b_runtime.test_runtime import case, offline, SECRET, NOW

ORIGIN = 'https://localhost:4443'
PATH = '/api/v1/equipments/303/'
BODY = dict(company_id=101, site_id=202, sensor_id=404,
            target_measurement_id=11, cutoff_utc=NOW.isoformat())


@pytest.fixture
def mounted(case, tmp_path, monkeypatch):
    (tmp_path / 'index.html').write_text('<html>P101 offline build</html>', encoding='utf-8')
    (tmp_path / 'local-auth-profile.json').write_text(json.dumps({'profile': 'local-auth', 'origin': ORIGIN}), encoding='utf-8')
    # Reuse precisely the existing session/runtime fixture, never a second instance.
    monkeypatch.setattr('app.local_auth_runtime.create_route_runtime', lambda **kwargs: case.runtime)
    monkeypatch.setattr(module, 'PredictionService', Mock(return_value=case.reads))
    app = FastAPI()
    app.state.sql_runtime = case.sql
    runtime = install_local_professional(app, sql=case.sql,
        profile=BrowserAuthProfile(ORIGIN, Mock(return_value=None)), build=tmp_path)
    assert runtime is case.runtime and app.state.b2b_auth_runtime is runtime
    assert getattr(app.state, 'b2b_runtime', None) is None and runtime.analysis is None

    def request(method, suffix, *, headers=None, authenticated=True, **kwargs):
        merged = {'Origin': ORIGIN, 'Sec-Fetch-Site': 'same-origin', 'X-Company-ID': '101'}
        if authenticated:
            merged['Authorization'] = 'Bearer ' + SECRET
        merged.update(headers or {})
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=ORIGIN) as client:
                return await client.request(method, suffix if suffix.startswith('/') else PATH + suffix,
                                            headers=merged, **kwargs)
        return case.client.loop.run_until_complete(send())
    case.request = request
    case.mounted = app
    return case


def test_history_reuses_service_and_explicit_permissions_without_commit(mounted):
    result = mounted.request('GET', 'predictions?page=1&page_size=20')
    assert result.status_code == 200, result.text
    assert result.json()['items'] == []
    mounted.reads.get_paginated.assert_called_once()
    from app.schemas.prediction_record import PredictionRecordRead
    assert mounted.reads.get_paginated.call_args.kwargs['read_columns']==tuple(PredictionRecordRead.model_fields)
    assert mounted.state.committed == 0
    mounted.state.permissions.remove('predictions:read')
    assert mounted.request('GET', 'predictions').status_code == 403
    assert mounted.reads.get_paginated.call_count == 1


@pytest.mark.parametrize('suffix,method', [('predictions', 'GET'), ('p101-analysis', 'POST')])
def test_missing_session_is_401_without_business_access(mounted, suffix, method):
    result = mounted.request(method, suffix, authenticated=False, **({'json': BODY} if method == 'POST' else {}))
    assert result.status_code == 401
    assert mounted.state.calls == [] and mounted.state.committed == 0


def test_p101_remains_unavailable_without_verified_provenance(mounted):
    mounted.runtime.sql.engine.connect = Mock(side_effect=AssertionError('No analysis connection allowed'))
    result = mounted.request('POST', 'p101-analysis', json=BODY)
    assert result.status_code == 503, result.text
    assert mounted.state.calls[-1] == 'sensor'
    mounted.runtime.sql.engine.connect.assert_not_called()
    assert mounted.state.committed == 0
    mounted.state.permissions.remove('predictions:analyze')
    mounted.state.calls.clear()
    assert mounted.request('POST', 'p101-analysis', json=BODY).status_code == 403
    assert 'scope' not in mounted.state.calls


@pytest.mark.parametrize('changes', [
    {'headers': {'Origin': 'https://foreign.invalid'}},
    {'headers': {'Sec-Fetch-Site': 'cross-site'}},
    {'headers': {'X-Company-ID': '999'}},
    {'json': BODY | {'site_id': 999}},
])
def test_analysis_rejects_foreign_origin_company_or_site(mounted, changes):
    args = {'json': BODY} | changes
    assert mounted.request('POST', 'p101-analysis', **args).status_code == 403
    assert mounted.state.committed == 0


@pytest.mark.parametrize('extra', [{'synthetic': False}, {'user_id': 17}, {'provenance_source': 'browser'}])
def test_client_cannot_supply_identity_or_provenance(mounted, extra):
    assert mounted.request('POST', 'p101-analysis', json=BODY | extra).status_code == 422
    assert not mounted.state.calls


@pytest.mark.parametrize('method,suffix', [
    ('POST', 'predictions'), ('GET', 'p101-analysis'), ('POST', 'rul'),
    ('POST', 'health-score'), ('GET', 'recommendations'), ('POST', 'recommendations'),
])
def test_other_equipment_routes_remain_closed(mounted, method, suffix):
    assert mounted.request(method, suffix, json={}).status_code == 404
    assert not mounted.state.calls


def test_history_company_and_query_validation_and_angular_fallback(mounted):
    assert mounted.request('GET', 'predictions', headers={'X-Company-ID': '999'}).status_code == 403
    mounted.reads.get_paginated.assert_not_called()
    for query, code in [('page=1&page=2', 403), ('unknown=1', 403),
                        ('start_time=2026-11-01T00:00:00', 422), ('page_size=101', 422)]:
        assert mounted.request('GET', 'predictions?' + query).status_code == code
    assert mounted.request('GET', '/predictions').status_code == 200
    assert mounted.state.committed == 0


def test_monitoring_routes_admitted_by_real_assembly_without_mutation(mounted, monkeypatch):
    from app.services import equipment_monitoring as em
    mounted.state.permissions.extend(['assets:read', 'measurements:read'])
    result = Mock()
    result.model_dump.return_value = {'company_id': 101, 'items': []}
    read = Mock(return_value=result)
    monkeypatch.setattr(em, 'read_monitoring', read)
    for path in ('/api/v1/equipment-monitoring', '/api/v1/equipment-monitoring/303'):
        response = mounted.request('GET', path)
        assert response.status_code == 200, response.text
        assert mounted.request('POST', path, json={}).status_code == 403
    assert read.call_count == 2
    assert mounted.request('GET', '/equipment-monitoring/303?company_id=101').status_code == 200
    assert mounted.state.committed == 0
