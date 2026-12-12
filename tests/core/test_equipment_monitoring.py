"""Isolated SQLite and session doubles only; no DEV connection or mutation."""
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from app.api.routes import professional_business as business
from app.services import equipment_monitoring as em
from core.test_local_auth import case, authenticate

NOW = datetime(2026, 12, 12, tzinfo=timezone.utc)


@pytest.fixture
def db():
    engine = create_engine('sqlite://')
    models = [business.Company, business.Site, em.E, em.S, em.M, em.W, em.P, em.R, em.T, em.L]
    for model in models:
        model.__table__.create(engine)
    with Session(engine, expire_on_commit=False) as session:
        for cid in (1, 2):
            session.add(business.Company(id=cid, name=f'Company {cid}', code=f'C{cid}'))
            session.add(business.Site(id=cid, company_id=cid, name=f'Site {cid}', code=f'S{cid}'))
        for eid in (1, 2, 3, 4):
            session.add(em.E(id=eid, site_id=2 if eid == 4 else 1, name=f'Pump {eid}', code=f'E{eid}', equipment_type='pump'))
        for eid in (1, 2, 4):
            session.add(em.S(id=eid, equipment_id=eid, name=f'Temperature {eid}', code=f'T{eid}', sensor_type='temperature', unit='°C'))
            session.add(em.M(id=eid, sensor_id=eid, timestamp=NOW, value=40 + eid))
        session.commit()
        yield session
    engine.dispose()


def prediction(db, eid, alert, mid=None, stamp=NOW, **changes):
    values = dict(equipment_id=eid, sensor_id=eid, measurement_id=mid or eid,
        prediction_type='anomaly', model_name='statistical_deviation', model_version='p101-dev-stat-v1',
        is_alert=alert, score=int(alert), predicted_at=stamp, details={'reason': 'Observed deviation'})
    db.add(em.P(**(values | changes)))
    db.commit()


def record(db, *, rid=10, company=1, eid=1, synthetic=True):
    db.add(em.R(id=rid, company_id=company, equipment_id=eid, sensor_id=eid, target_measurement_id=eid,
        rule_id='R102-THERMAL-P101', rule_version='1.0.0', synthetic=synthetic, author_user_id=1,
        recorded_at=NOW, deduplication_key=str(rid)*10,
        snapshot={'status': 'COMPUTED', 'is_alert': True, 'synthetic': synthetic,
            'statistics': {'mean': 20}, 'recommendation': {'title': 'Inspect', 'explanation': 'Deviation'}}))
    db.commit()


def test_empty_tenant_and_no_analysis(db):
    empty = em.read_monitoring(db, 9, {})
    assert empty.total == 0 and empty.kpis.total == 0 and empty.pages == 0
    page = em.read_monitoring(db, 1, {})
    assert page.total == 3 and page.kpis.insufficient_data == 3
    assert page.items[2].last_measurement_id is None
    assert em.read_monitoring(db, 2, {}).total == 1


def test_states_latest_target_and_coverage(db):
    prediction(db, 1, True)
    prediction(db, 2, False)
    prediction(db, 4, True)
    page = em.read_monitoring(db, 1, {})
    assert [i.analysis_state for i in page.items] == ['ANOMALY', 'NO_ANOMALY', 'INSUFFICIENT_DATA']
    assert page.kpis.anomaly == 1 and page.kpis.insufficient_data == 1
    # A newer measurement invalidates a negative conclusion on the old target.
    db.add(em.M(id=20, sensor_id=2, timestamp=NOW + timedelta(hours=1), value=80))
    db.commit()
    assert em.read_monitoring(db, 1, {}, 2).equipment.analysis_state == 'INSUFFICIENT_DATA'
    prediction(db, 2, True, mid=20, stamp=NOW + timedelta(hours=1))
    prediction(db, 2, False, stamp=NOW + timedelta(hours=2))
    assert em.read_monitoring(db, 1, {}, 2).equipment.analysis_state == 'ANOMALY'


def test_unknown_model_and_foreign_sensor_are_not_analysis(db):
    prediction(db, 1, False, model_name='health_score')
    prediction(db, 2, False, sensor_id=4, measurement_id=4)
    assert em.read_monitoring(db, 1, {}).kpis.insufficient_data == 3


def test_partial_coverage_and_open_work_remain_independent(db):
    prediction(db, 1, False)
    db.add(em.S(id=10, equipment_id=1, name='Vibration', code='V10', sensor_type='vibration', unit='mm/s'))
    db.add(em.W(equipment_id=2, title='Inspection', maintenance_type='preventive', status='planned'))
    db.commit()
    page = em.read_monitoring(db, 1, {})
    assert page.items[0].analysis_state == 'INSUFFICIENT_DATA'
    assert page.items[0].analyzed_sensor_count == 1 and page.items[0].sensor_count == 2
    assert page.items[1].action_required and page.items[1].analysis_state == 'INSUFFICIENT_DATA'
    assert em.read_monitoring(db, 1, {'signal': 'ACTION_REQUIRED'}).items[0].id == 2


def test_r102_and_linked_maintenance_states(db):
    record(db)
    db.add(em.T(recommendation_id=10, company_id=1, equipment_id=1, status='ACTION_REQUIRED',
        version=1, owner_user_id=1, taken_at=NOW))
    db.commit()
    detail = em.read_monitoring(db, 1, {}, 1)
    assert detail.equipment.action_required and detail.equipment.analysis_state == 'ANOMALY'
    assert detail.analyses[0].source == 'R102' and detail.analyses[0].synthetic is True
    assert detail.recommendations[0].status == 'ACTION_REQUIRED'
    db.add(em.W(id=10, equipment_id=1, title='Inspection', maintenance_type='corrective', status='completed'))
    db.add(em.L(recommendation_id=10, company_id=1, equipment_id=1, maintenance_id=10,
        tracking_version=1, created_by_user_id=1, created_at=NOW, creation_payload={}))
    db.commit()
    detail = em.read_monitoring(db, 1, {}, 1)
    assert not detail.equipment.action_required
    assert detail.equipment.analysis_state == 'ANOMALY'  # Closing work never clears evidence.
    assert detail.recommendations[0].maintenance_id == detail.interventions[0].id == 10
    db.get(em.W, 10).status = 'in_progress'
    db.commit()
    assert em.read_monitoring(db, 1, {}).kpis.action_required == 1
    db.get(em.W, 10).status = 'cancelled'
    db.commit()
    assert em.read_monitoring(db, 1, {}).kpis.action_required == 1


def test_filters_pagination_and_tenant_checks(db):
    prediction(db, 1, True)
    page = em.read_monitoring(db, 1, {'page_size': '1', 'page': '2'})
    assert page.total == 3 and page.pages == 3 and page.items[0].id == 2 and page.kpis.total == 3
    page = em.read_monitoring(db, 1, {'signal': 'ANOMALY'})
    assert [i.id for i in page.items] == [1] and page.kpis.total == 3
    assert em.read_monitoring(db, 1, {'search': 'Pump 2', 'site_id': '1'}).total == 1
    assert em.read_monitoring(db, 1, {'search': '%'}).total == 0
    for query in ({'company_id': '2'}, {'site_id': '2'}, {'unknown': 'x'}):
        with pytest.raises(business.CallerForbidden):
            em.read_monitoring(db, 1, query)
    for query in ({'page_size': '101'}, {'signal': 'healthy'}, {'search': ' '}):
        with pytest.raises(HTTPException):
            em.read_monitoring(db, 1, query)
    with pytest.raises(HTTPException) as error:
        em.read_monitoring(db, 1, {}, 4)
    assert error.value.status_code == 404


def test_history_bounded_and_query_count_independent_of_equipment_count(db):
    for n in range(110):
        db.add(em.M(sensor_id=1, timestamp=NOW + timedelta(seconds=n+1), value=n))
    db.commit()
    detail = em.read_monitoring(db, 1, {}, 1)
    assert len(detail.sensors[0].readings) == 100
    assert detail.sensors[0].readings[0].value == 109
    queries = []
    def capture(*args): queries.append(args[2])
    event.listen(db.bind, 'before_cursor_execute', capture)
    try:
        em.read_monitoring(db, 1, {})
        assert len(queries) == 4
        queries.clear()
        for n in range(10, 40):
            db.add(em.E(id=n, site_id=1, name=f'Pump {n}', code=f'E{n}', equipment_type='pump'))
        db.commit()
        queries.clear()
        em.read_monitoring(db, 1, {})
        assert len(queries) == 4
    finally:
        event.remove(db.bind, 'before_cursor_execute', capture)


def test_router_permissions_and_admission(case, monkeypatch):
    case.h.permissions.append(dict(membership_id=51, role='reader', permission='predictions:read'))
    monkeypatch.setattr('app.b2b_runtime.event.listen', Mock())
    monkeypatch.setattr('app.b2b_runtime.event.remove', Mock())
    result = Mock()
    result.model_dump.return_value = {'items': []}
    read = Mock(return_value=result)
    monkeypatch.setattr(em, 'read_monitoring', read)
    case.app.include_router(business.create_professional_business_router(runtime=case.runtime, profile=case.profile))
    path = '/api/v1/equipment-monitoring'
    headers = {'X-Company-ID': '101'}
    assert case.request('GET', path, headers=headers).status_code == 401
    token = authenticate(case).json()['session_token']
    assert case.request('GET', path, token=token, headers=headers).status_code == 200
    assert case.request('GET', path+'/303', token=token, headers=headers).status_code == 200
    read.reset_mock()
    for p in ('assets:read', 'predictions:read', 'measurements:read'):
        original = list(case.h.permissions)
        case.h.permissions[:] = [v for v in original if v['permission'] != p]
        assert case.request('GET', path, token=token, headers=headers).status_code == 403
        case.h.permissions[:] = original
    for suffix, extra in [('?page=1&page=2', {}), ('', {'Origin': 'https://foreign.invalid'}), ('', {'X-Company-ID': '102'})]:
        assert case.request('GET', path+suffix, token=token, headers=headers | extra).status_code == 403
    read.assert_not_called()
