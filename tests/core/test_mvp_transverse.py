"""Cross-module read consistency on explicitly prepared isolated A/B states.

No acquisition, analysis or maintenance automation is implied by the fixtures.
Command services and real P101 calculation have their own targeted tests.
"""
from datetime import datetime, timedelta

from sqlalchemy import event

from app.services import alerts, equipment_monitoring as em, predictive_insights as pi
from core.test_analytics import db, storage, read, work, evaluation
from core.test_equipment_monitoring import NOW, prediction, record


def test_acknowledgement_and_completed_work_preserve_observation_across_modules(db, monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz):
            return NOW + timedelta(days=5)

    monkeypatch.setattr(em, 'datetime', Clock)
    monkeypatch.setattr(pi, 'datetime', Clock)
    monkeypatch.setattr(alerts, 'member_labels', lambda *args, **kwargs: {7: 'Fixture operator'})
    prediction(db, 1, True)
    prediction(db, 4, True)  # Company B owns equipment/sensor/measurement 4.
    record(db)
    db.add(em.T(recommendation_id=10, company_id=1, equipment_id=1,
                status='ACTION_REQUIRED', version=1, owner_user_id=7, taken_at=NOW))
    db.commit()
    assert pi.read(db, 1, {}, 1).equipment.action_required

    alerts.acknowledge(db, 1, 1, 7, NOW)
    db.commit()
    work(db)  # Explicitly seed a completed intervention, not an automatic transition.
    db.add(em.L(recommendation_id=10, company_id=1, equipment_id=1,
                maintenance_id=10, tracking_version=1, created_by_user_id=7,
                created_at=NOW, creation_payload={}))
    db.commit()
    evaluation(db, 1, 'INSUFFICIENT_DATA')

    statements = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(db.bind, 'before_cursor_execute', capture)
    try:
        monitoring = em.read_monitoring(db, 1, {}, 1)
        insight = pi.read(db, 1, {}, 1)
        alert = alerts.read(db, 1, {}, 1)
        analytics = read(db)
        assert insight.observable_condition == monitoring.observable_condition
        assert insight.equipment.condition == 'STATISTICAL_DEVIATION'
        assert not insight.equipment.action_required
        assert insight.observations[0].measurement_id == alert.id == 1
        assert insight.observations[0].alert_id == alert.id
        assert alert.status == 'ACKNOWLEDGED'
        assert insight.recommendations[0].maintenance_id == insight.interventions[0].id == 10
        assert analytics.alerts.total == analytics.alerts.acknowledged == 1
        assert analytics.maintenance.r102_conversion.percentage == 100
        assert {value.value: value.count for value in analytics.effectiveness.outcomes}['INSUFFICIENT_DATA'] == 1
        assert analytics.effectiveness.global_effectiveness_rate is None
        assert insight.capabilities.failure_risk.status == insight.capabilities.rul.status == 'NOT_QUALIFIED'
        assert insight.capabilities.health_score.status == 'DESCRIPTIVE_ONLY'
        assert insight.observable_condition.data_coverage.operational_freshness == 'NOT_QUALIFIED'
        assert pi.read(db, 2, {}).indicators.total == 1
        assert alerts.read(db, 2, {}).indicators.acknowledged == 0
        assert all(statement.lstrip().upper().startswith(('SELECT', 'WITH')) for statement in statements)
        assert not db.new and not db.dirty and not db.deleted
    finally:
        event.remove(db.bind, 'before_cursor_execute', capture)
