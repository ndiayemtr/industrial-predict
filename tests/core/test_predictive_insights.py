import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.core.caller_session import CallerForbidden
from app.services import equipment_monitoring as em, predictive_insights as pi
from core.test_equipment_monitoring import NOW, db, prediction, record


def test_priority_counts_before_pagination_and_filters(db):
    prediction(db, 1, True)
    prediction(db, 4, True)
    db.add(em.W(equipment_id=2, title='Inspection', maintenance_type='preventive', status='planned'))
    db.commit()
    pages = [pi.read(db, 1, {'page': str(page), 'page_size': '1'}) for page in (1, 2, 3)]
    assert [page.items[0].id for page in pages] == [2, 1, 3]
    assert all(p.indicators.model_dump() == dict(total=3, action_required=1, statistical_deviation=1, coverage_gap=2) for p in pages)
    assert pi.read(db, 1, {}, 2).actions.maintenance_ids
    assert pi.read(db, 1, {'site_id': '1', 'equipment_id': '1'}).items[0].id == 1
    assert pi.read(db, 2, {}).indicators.total == 1
    assert pi.read(db, 9, {}).pages == 0
    for query in ({'site_id': '2'}, {'equipment_id': '4'}, {'company_id': '2'}):
        with pytest.raises(CallerForbidden):
            pi.read(db, 1, query)
    with pytest.raises(HTTPException) as error:
        pi.read(db, 1, {}, 4)
    assert error.value.status_code == 404


def test_exact_observable_condition_deduplicated_reference_and_read_only(db, monkeypatch):
    from datetime import datetime, timezone
    cutoff = datetime(2026, 12, 31, tzinfo=timezone.utc)

    class Clock(datetime):
        @classmethod
        def now(cls, tz):
            return cutoff

    monkeypatch.setattr(em, 'datetime', Clock)
    monkeypatch.setattr(pi, 'datetime', Clock)
    prediction(db, 1, True, created_at=NOW)
    record(db)
    db.add(em.T(recommendation_id=10, company_id=1, equipment_id=1, status='ACTION_REQUIRED',
        version=1, owner_user_id=1, taken_at=NOW))
    for kind in ('failure_risk', 'rul', 'health_score'):
        prediction(db, 1, True, prediction_type=kind, details={'rul_hours': 123456})
    db.add(em.S(id=10, equipment_id=1, name='Spare', code='T10', sensor_type='temperature', unit='°C'))
    db.commit()
    queries = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        queries.append(statement)

    event.listen(db.bind, 'before_cursor_execute', capture)
    try:
        d = pi.read(db, 1, {}, 1)
        assert d.observable_condition == em.read_monitoring(db, 1, {}, 1).observable_condition
        assert d.equipment.coverage_gap and d.equipment.condition == 'STATISTICAL_DEVIATION'
        assert d.equipment.action_required and d.actions.recommendation_ids == [10]
        assert len(d.observations) == 1 and d.observations[0].alert_id == 1
        assert d.observable_condition.sensors[0].evidence.witness_total == 2
        assert {w.provenance for w in d.observable_condition.sensors[0].evidence.witnesses} == {'SYNTHETIC', 'UNDETERMINED'}
        assert d.capabilities.failure_risk.status == d.capabilities.rul.status == 'NOT_QUALIFIED'
        assert '123456' not in d.model_dump_json()
        assert all(q.lstrip().startswith(('SELECT', 'WITH')) for q in queries)
        queries.clear()
        pi.read(db, 1, {'page_size': '1'})
        one = len(queries)
        queries.clear()
        pi.read(db, 1, {'page_size': '20'})
        assert len(queries) == one == 3
    finally:
        event.remove(db.bind, 'before_cursor_execute', capture)


def test_current_contradiction_is_indeterminate_in_both_views(db):
    prediction(db, 1, False, created_at=NOW)
    record(db)
    assert pi.read(db, 1, {'equipment_id': '1'}).items[0].condition == 'INDETERMINATE'
    assert pi.read(db, 1, {}, 1).equipment.condition == 'INDETERMINATE'
