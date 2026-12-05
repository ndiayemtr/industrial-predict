"""Append-only R102 snapshots. Never invoked by application startup."""
from alembic import op
import sqlalchemy as sa

revision = 'r102_0001'
down_revision = None
branch_labels = ('r102_history',)
depends_on = None


def upgrade():
    op.create_table('r102_recommendations',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('company_id', sa.Integer, sa.ForeignKey('public.companies.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('equipment_id', sa.Integer, sa.ForeignKey('public.equipments.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('sensor_id', sa.Integer, sa.ForeignKey('public.sensors.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('target_measurement_id', sa.Integer, sa.ForeignKey('public.measurements.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('rule_id', sa.String(64), nullable=False),
        sa.Column('rule_version', sa.String(32), nullable=False),
        sa.Column('synthetic', sa.Boolean, nullable=False),
        sa.Column('author_user_id', sa.Integer, sa.ForeignKey('public.local_users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('deduplication_key', sa.String(64), nullable=False),
        sa.Column('snapshot', sa.JSON, nullable=False),
        sa.UniqueConstraint('deduplication_key', name='uq_r102_business'),
        sa.CheckConstraint("deduplication_key ~ '^[a-f0-9]{64}$'", name='ck_r102_key'),
        sa.CheckConstraint("(snapshot->>'status' = 'COMPUTED' AND snapshot->'recommendation'->>'status' = 'RECOMMENDED') IS TRUE", name='ck_r102_eligible'),
        sa.CheckConstraint('octet_length(snapshot::text) <= 65536', name='ck_r102_size'), schema='public')
    op.create_index('ix_r102_equipment_history', 'r102_recommendations', ['company_id', 'equipment_id', 'id'], schema='public')
    op.execute("""CREATE FUNCTION public.r102_immutable() RETURNS trigger LANGUAGE plpgsql
        SET search_path=pg_catalog AS $$ BEGIN RAISE EXCEPTION 'R102_IMMUTABLE_HISTORY'; END $$""")
    op.execute('CREATE TRIGGER r102_immutable BEFORE UPDATE OR DELETE ON public.r102_recommendations FOR EACH ROW EXECUTE FUNCTION public.r102_immutable()')
    op.execute('REVOKE ALL ON FUNCTION public.r102_immutable() FROM PUBLIC')
    op.execute('REVOKE ALL ON public.r102_recommendations FROM PUBLIC, ui47_app')
    op.execute('GRANT SELECT, INSERT ON public.r102_recommendations TO ui47_app')
    op.execute('GRANT USAGE ON SEQUENCE public.r102_recommendations_id_seq TO ui47_app')
    # Narrow lock capability; no UPDATE privilege granted on industrial sources.
    op.execute("""CREATE FUNCTION public.r102_lock_sources(integer,integer,integer,integer)
        RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
        BEGIN
          LOCK TABLE public.measurements IN SHARE MODE;
          IF NOT EXISTS(SELECT 1 FROM public.sensors n JOIN public.equipments e ON e.id=n.equipment_id
            JOIN public.sites s ON s.id=e.site_id JOIN public.measurements m ON m.sensor_id=n.id
            WHERE s.company_id=$1 AND e.id=$2 AND n.id=$3 AND m.id=$4)
          THEN RAISE EXCEPTION 'R102_SOURCE_SCOPE_REFUSED'; END IF;
        END $$""")
    op.execute('REVOKE ALL ON FUNCTION public.r102_lock_sources(integer,integer,integer,integer) FROM PUBLIC')
    op.execute('GRANT EXECUTE ON FUNCTION public.r102_lock_sources(integer,integer,integer,integer) TO ui47_app')


def downgrade():
    raise RuntimeError('R102_HISTORY_RETENTION_REQUIRES_SEPARATE_APPROVAL')
