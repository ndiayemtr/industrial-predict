"""PI-01 uses the existing opt-in disposable PostgreSQL schema."""
from analytics_postgres.test_analytics import isolated
from sqlalchemy import event

from app.services import predictive_insights as pi


def test_real_postgres_pi_detail_witness_union_and_tenant_counts(isolated):
    # The existing fixture uses a historical R102 payload without its protocol tag.
    # Add the tag in the disposable schema to exercise the observable P101/R102 union.
    isolated.execute(pi.em.R.__table__.update().where(pi.em.R.id == 10).values(snapshot={
        'status': 'COMPUTED', 'protocol_version': 'p101-dev-stat-v1',
        'is_alert': True, 'synthetic': True, 'recommendation': {'status': 'RECOMMENDED'},
    }))
    connection = isolated.connection()
    statements = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(connection, 'before_cursor_execute', capture)
    try:
        page = pi.read(isolated, 1, {})
        detail = pi.read(isolated, 1, {}, 1)
        assert page.indicators.total == 1
        assert page.items[0].condition == detail.equipment.condition == 'STATISTICAL_DEVIATION'
        assert pi.read(isolated, 2, {}).items[0].id == 2
        # Engine 1's latest target is measurement 2. Its P101 witness is newer than both R102 rows.
        evidence = detail.observable_condition.sensors[0].evidence
        assert evidence.witness_total == 1 and evidence.older_witness_total == 2
        assert evidence.witnesses[0].provenance == 'SYNTHETIC'
        assert detail.observations[0].alert_id == 2
        assert all(q.lstrip().startswith(('SELECT', 'WITH')) for q in statements)
    finally:
        event.remove(connection, 'before_cursor_execute', capture)
