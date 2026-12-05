"""First ownership transition only. Explicit migration; never run at startup."""
from alembic import op
import sqlalchemy as sa

revision = 'r102_0002_tracking'
down_revision = 'r102_0001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('r102_recommendation_tracking',
        sa.Column('recommendation_id', sa.Integer, sa.ForeignKey('public.r102_recommendations.id', ondelete='RESTRICT'), primary_key=True),
        sa.Column('company_id', sa.Integer, sa.ForeignKey('public.companies.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('equipment_id', sa.Integer, sa.ForeignKey('public.equipments.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('status', sa.String(32), nullable=False),
        sa.Column('version', sa.Integer, nullable=False),
        sa.Column('owner_user_id', sa.Integer, sa.ForeignKey('public.local_users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('taken_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status='UNDER_REVIEW' AND version=1", name='ck_r102_tracking_first_transition'), schema='public')
    op.create_table('r102_recommendation_events',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('recommendation_id', sa.Integer, sa.ForeignKey('public.r102_recommendation_tracking.recommendation_id', ondelete='RESTRICT'), nullable=False),
        sa.Column('action', sa.String(32), nullable=False),
        sa.Column('from_status', sa.String(32), nullable=False),
        sa.Column('to_status', sa.String(32), nullable=False),
        sa.Column('version', sa.Integer, nullable=False),
        sa.Column('actor_user_id', sa.Integer, sa.ForeignKey('public.local_users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("action='TAKE_OWNERSHIP' AND from_status='PENDING' AND to_status='UNDER_REVIEW' AND version=1", name='ck_r102_event_first_transition'),
        sa.UniqueConstraint('recommendation_id', 'version', name='uq_r102_event_version'), schema='public')
    # Both halves must exist and agree at COMMIT, including writes outside the ORM.
    op.execute("""CREATE FUNCTION public.r102_tracking_complete() RETURNS trigger LANGUAGE plpgsql
        SET search_path=pg_catalog AS $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM public.r102_recommendations r
            WHERE r.id=NEW.recommendation_id AND r.company_id=NEW.company_id AND r.equipment_id=NEW.equipment_id)
          OR (SELECT count(*) FROM public.r102_recommendation_events e
            WHERE e.recommendation_id=NEW.recommendation_id AND e.version=NEW.version
              AND e.actor_user_id=NEW.owner_user_id AND e.occurred_at=NEW.taken_at) <> 1
          THEN RAISE EXCEPTION 'R102_TRACKING_INCOMPLETE'; END IF;
          RETURN NULL;
        END $$""")
    op.execute("""CREATE FUNCTION public.r102_event_matches() RETURNS trigger LANGUAGE plpgsql
        SET search_path=pg_catalog AS $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM public.r102_recommendation_tracking t
            WHERE t.recommendation_id=NEW.recommendation_id AND t.version=NEW.version
              AND t.owner_user_id=NEW.actor_user_id AND t.taken_at=NEW.occurred_at)
          THEN RAISE EXCEPTION 'R102_EVENT_MISMATCH'; END IF;
          RETURN NEW;
        END $$""")
    op.execute('CREATE CONSTRAINT TRIGGER r102_tracking_complete AFTER INSERT ON public.r102_recommendation_tracking DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION public.r102_tracking_complete()')
    op.execute('CREATE TRIGGER r102_event_matches BEFORE INSERT ON public.r102_recommendation_events FOR EACH ROW EXECUTE FUNCTION public.r102_event_matches()')
    for table in ('r102_recommendation_tracking', 'r102_recommendation_events'):
        op.execute(f'CREATE TRIGGER r102_immutable BEFORE UPDATE OR DELETE ON public.{table} FOR EACH ROW EXECUTE FUNCTION public.r102_immutable()')
        op.execute(f'REVOKE ALL ON public.{table} FROM PUBLIC, ui47_app')
        op.execute(f'GRANT SELECT, INSERT ON public.{table} TO ui47_app')
    op.execute('GRANT USAGE ON SEQUENCE public.r102_recommendation_events_id_seq TO ui47_app')
    for function in ('r102_tracking_complete', 'r102_event_matches'):
        op.execute(f'REVOKE ALL ON FUNCTION public.{function}() FROM PUBLIC')


def downgrade():
    raise RuntimeError('R102_TRACKING_RETENTION_REQUIRES_SEPARATE_APPROVAL')
