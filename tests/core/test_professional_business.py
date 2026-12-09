"""Offline session admission and real SQL tenant predicates; never connects to DEV."""
from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.routes import professional_business as business
from app.core.caller_session import CallerForbidden
from core.test_local_auth import case, authenticate


@pytest.fixture
def data():
    engine = create_engine('sqlite://')
    for model, _, _ in business.RESOURCES.values():
        model.__table__.create(engine)
    with Session(engine, expire_on_commit=False) as db:
        for cid in (101, 102):
            db.add(business.Company(id=cid, name=f'Company {cid}', code=f'C{cid}'))
            db.add(business.Site(id=cid, company_id=cid, name='Site', code=f'S{cid}'))
            db.add(business.Equipment(id=cid, site_id=cid, name='Equipment', code=f'E{cid}', equipment_type='pump'))
            db.add(business.Sensor(id=cid, equipment_id=cid, name='Sensor', code=f'T{cid}', sensor_type='temperature', unit='C'))
            db.add(business.Measurement(id=cid, sensor_id=cid, timestamp=datetime.now(timezone.utc), value=1))
            db.add(business.MaintenanceRecord(id=cid, equipment_id=cid, title='Inspection', maintenance_type='preventive'))
        retained = list(db.new)  # Keep SQLite from reloading timezone-aware PostgreSQL values as naive datetimes.
        db.commit()
        yield db
    engine.dispose()


@pytest.mark.parametrize('resource', business.RESOURCES)
def test_real_queries_scope_list_count_detail_and_parent(data, resource):
    page = business.read_business(data, resource, 101, {})
    assert page['total'] == 1 and [r['id'] for r in page['items']] == [101]
    assert business.read_business(data, resource, 102, {}, 102)['id'] == 102
    with pytest.raises(HTTPException) as denied:
        business.read_business(data, resource, 101, {}, 102)
    assert denied.value.status_code == 404
    with pytest.raises(CallerForbidden):
        business.read_business(data, resource, 101, {'company_id': '102'})


@pytest.mark.parametrize('resource,parent', [('equipments', 'site_id'), ('sensors', 'equipment_id'),
                                           ('measurements', 'sensor_id'), ('maintenance', 'equipment_id')])
def test_foreign_parent_refused(data, resource, parent):
    with pytest.raises(CallerForbidden):
        business.read_business(data, resource, 101, {parent: '102'})


def test_router_uses_existing_session_permissions_and_logout(case, monkeypatch):
    # The existing session harness interprets SQL but is not an ORM Session.
    listen, remove = Mock(), Mock()
    monkeypatch.setattr('app.b2b_runtime.event.listen', listen)
    monkeypatch.setattr('app.b2b_runtime.event.remove', remove)
    case.app.include_router(business.create_professional_business_router(runtime=case.runtime, profile=case.profile))
    read = Mock(return_value={'items': [], 'total': 0, 'page': 1, 'page_size': 20, 'pages': 0})
    monkeypatch.setattr(business, 'read_business', read)
    path = '/api/v1/equipments'
    assert case.request('GET', path, headers={'X-Company-ID': '101'}).status_code == 401
    for index in (1, 2):
        token = authenticate(case, index).json()['session_token']
        headers = {'X-Company-ID': str(100 + index)}
        assert case.request('GET', path, token=token, headers=headers).status_code == 200
        read.assert_called_once()
        assert listen.call_args.args[1] == 'before_commit'
        assert remove.call_args.args == listen.call_args.args
        read.reset_mock()
        assert case.request('GET', path, token=token, headers={'X-Company-ID': str(103-index)}).status_code == 403
        assert case.request('GET', path, token=token, headers={**headers, 'Origin': 'https://elsewhere.invalid'}).status_code == 403
        read.assert_not_called()
        assert case.request('POST', '/api/v1/auth/logout', token=token).status_code == 204
        assert case.request('GET', path, token=token, headers=headers).status_code == 401
    token = authenticate(case).json()['session_token']
    case.h.permissions.clear()
    assert case.request('GET', path, token=token, headers={'X-Company-ID': '101'}).status_code == 403
    read.assert_not_called()


def test_original_dashboard_service_receives_validated_company_and_parent_filters(data, monkeypatch):
    from app.services.dashboard_service import DashboardService
    result = Mock()
    result.model_dump.return_value = {'scope': {'company_id': 101}}
    original = Mock(return_value=result)
    monkeypatch.setattr(DashboardService, 'get_dashboard', original)
    query = {'company_id': '101', 'start_time': '2026-01-01T00:00:00Z', 'end_time': '2026-01-02T00:00:00Z',
             'site_id': '101', 'equipment_id': '101'}
    assert business.read_dashboard(data, 101, query)['scope']['company_id'] == 101
    assert original.call_args.kwargs['site_id'] == 101
    assert original.call_args.kwargs['equipment_id'] == 101
    original.reset_mock()
    for changes in ({'company_id': '102'}, {'site_id': '102'}, {'equipment_id': '102'}, {'extra': '1'}):
        with pytest.raises(CallerForbidden):
            business.read_dashboard(data, 101, {**query, **changes})
    original.assert_not_called()


def test_original_dashboard_router_preserves_all_professional_permissions(case, monkeypatch):
    monkeypatch.setattr('app.b2b_runtime.event.listen', Mock())
    monkeypatch.setattr('app.b2b_runtime.event.remove', Mock())
    read = Mock(return_value={'scope': {'company_id': 101}})
    monkeypatch.setattr(business, 'read_dashboard', read)
    case.app.include_router(business.create_professional_business_router(runtime=case.runtime, profile=case.profile))
    path = '/api/v1/dashboard?company_id=101&start_time=2026-01-01T00:00:00Z&end_time=2026-01-02T00:00:00Z'
    assert case.request('GET', path, headers={'X-Company-ID': '101'}).status_code == 401
    token = authenticate(case).json()['session_token']
    assert case.request('GET', path, token=token, headers={'X-Company-ID': '101'}).status_code == 200
    read.assert_called_once()
    read.reset_mock()
    assert case.request('GET', path, token=token, headers={'X-Company-ID': '102'}).status_code == 403
    case.h.permissions[:] = [p for p in case.h.permissions if p['permission'] != 'measurements:read']
    assert case.request('GET', path, token=token, headers={'X-Company-ID': '101'}).status_code == 403
    read.assert_not_called()


def test_maintenance_creation_descending_ties_pagination_and_half_open_period(data):
    # IDs intentionally disagree with creation dates; other company stays excluded.
    old=datetime(2026,12,1,tzinfo=timezone.utc);new=datetime(2026,12,2,tzinfo=timezone.utc)
    existing=data.get(business.MaintenanceRecord,101);existing.created_at=old
    for mid,date,equipment in [(1,new,101),(2,new,101),(3,old,101),(4,new,102)]:
        data.add(business.MaintenanceRecord(id=mid,equipment_id=equipment,title='SORT QUALIFICATION',maintenance_type='preventive',created_at=date))
    data.flush()
    query={'equipment_id':'101','page_size':'2'}
    first=business.read_business(data,'maintenance',101,query)
    second=business.read_business(data,'maintenance',101,query|{'page':'2'})
    assert first['total']==4 and [r['id'] for r in first['items']]==[2,1]
    assert [r['id'] for r in second['items']]==[101,3]
    period=business.read_business(data,'maintenance',101,query|{'start_time':old.isoformat(),'end_time':new.isoformat()})
    assert period['total']==2 and [r['id'] for r in period['items']]==[101,3]
