"""Terminal decisions, preserving existing ownership and immutable event rows."""
from alembic import op
import sqlalchemy as sa

revision = 'r102_0003_decisions'
down_revision = 'r102_0002_tracking'
branch_labels = None
depends_on = None

LIFECYCLE = "(status='UNDER_REVIEW' AND version=1) OR (status IN ('ACTION_REQUIRED','REJECTED') AND version IN (1,2))"
TRANSITION = """(from_status='PENDING' AND version=1 OR from_status='UNDER_REVIEW' AND version=2) AND
 ((action='TAKE_OWNERSHIP' AND from_status='PENDING' AND to_status='UNDER_REVIEW' AND comment IS NULL)
 OR (action='CONFIRM_ACTION' AND to_status='ACTION_REQUIRED')
 OR (action='REJECT' AND to_status='REJECTED' AND comment IS NOT NULL))"""


def upgrade():
    op.add_column('r102_recommendation_events', sa.Column('comment', sa.Text, nullable=True), schema='public')
    # Identical Unicode whitespace set to Python/Angular normalization; CRLF -> LF.
    codes = [9,10,13,32,133,160,5760,*range(8192,8203),8232,8233,8239,8287,12288,65279]
    trim = ' || '.join(f'chr({code})' for code in codes)
    op.execute(r"""CREATE FUNCTION public.r102_normalize_comment(value text) RETURNS text
      LANGUAGE sql IMMUTABLE SET search_path=pg_catalog AS $$
        SELECT nullif(btrim(replace(replace(value,E'\r\n',E'\n'),E'\r',E'\n'), """ + trim + "),'') $$")
    op.execute('REVOKE ALL ON FUNCTION public.r102_normalize_comment(text) FROM PUBLIC')
    op.execute('GRANT EXECUTE ON FUNCTION public.r102_normalize_comment(text) TO ui47_app')
    op.drop_constraint('ck_r102_tracking_first_transition', 'r102_recommendation_tracking', schema='public')
    op.create_check_constraint('ck_r102_tracking_lifecycle', 'r102_recommendation_tracking', LIFECYCLE, schema='public')
    op.drop_constraint('ck_r102_event_first_transition', 'r102_recommendation_events', schema='public')
    op.create_check_constraint('ck_r102_event_transition', 'r102_recommendation_events', TRANSITION, schema='public')
    op.create_check_constraint('ck_r102_event_comment', 'r102_recommendation_events', """comment IS NULL OR
      (char_length(comment) BETWEEN 1 AND 500 AND comment IS NOT DISTINCT FROM public.r102_normalize_comment(comment)
       AND comment !~ ('[' || chr(1) || '-' || chr(8) || chr(11) || chr(12) || chr(14) || '-' || chr(31) || chr(127) || ']'))""", schema='public')
    op.execute('DROP TRIGGER r102_immutable ON public.r102_recommendation_tracking')
    op.execute("""CREATE FUNCTION public.r102_tracking_transition_guard() RETURNS trigger
      LANGUAGE plpgsql SET search_path=pg_catalog AS $$ BEGIN
        IF TG_OP='DELETE' THEN RAISE EXCEPTION 'R102_TRACKING_DELETE_REFUSED'; END IF;
        IF TG_OP='INSERT' THEN
          IF NEW.version<>1 THEN RAISE EXCEPTION 'R102_TRACKING_INVALID_INITIAL_VERSION'; END IF;
        ELSE
          IF ROW(NEW.recommendation_id,NEW.company_id,NEW.equipment_id,NEW.owner_user_id,NEW.taken_at)
             IS DISTINCT FROM ROW(OLD.recommendation_id,OLD.company_id,OLD.equipment_id,OLD.owner_user_id,OLD.taken_at)
            OR OLD.status<>'UNDER_REVIEW' OR OLD.version<>1
            OR NEW.status NOT IN ('ACTION_REQUIRED','REJECTED') OR NEW.version<>OLD.version+1
          THEN RAISE EXCEPTION 'R102_TRACKING_TRANSITION_REFUSED'; END IF;
        END IF;
        RETURN NEW;
      END $$""")
    op.execute('REVOKE ALL ON FUNCTION public.r102_tracking_transition_guard() FROM PUBLIC')
    op.execute('CREATE TRIGGER r102_tracking_transition_guard BEFORE INSERT OR UPDATE OR DELETE ON public.r102_recommendation_tracking FOR EACH ROW EXECUTE FUNCTION public.r102_tracking_transition_guard()')
    op.execute("""CREATE OR REPLACE FUNCTION public.r102_tracking_complete() RETURNS trigger
      LANGUAGE plpgsql SET search_path=pg_catalog AS $$
      DECLARE current_row public.r102_recommendation_tracking%ROWTYPE;
              first_event public.r102_recommendation_events%ROWTYPE;
      BEGIN
        SELECT * INTO current_row FROM public.r102_recommendation_tracking WHERE recommendation_id=NEW.recommendation_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'R102_TRACKING_INCOMPLETE'; END IF;
        SELECT * INTO first_event FROM public.r102_recommendation_events WHERE recommendation_id=NEW.recommendation_id AND version=1;
        IF NOT FOUND THEN RAISE EXCEPTION 'R102_TRACKING_INCOMPLETE'; END IF;
        IF NOT EXISTS(SELECT 1 FROM public.r102_recommendations r WHERE r.id=current_row.recommendation_id
            AND r.company_id=current_row.company_id AND r.equipment_id=current_row.equipment_id)
          OR (SELECT count(*) FROM public.r102_recommendation_events WHERE recommendation_id=current_row.recommendation_id)<>current_row.version
          OR first_event.actor_user_id IS DISTINCT FROM current_row.owner_user_id
          OR first_event.occurred_at IS DISTINCT FROM current_row.taken_at
          OR NOT EXISTS(SELECT 1 FROM public.r102_recommendation_events e WHERE e.recommendation_id=current_row.recommendation_id
              AND e.version=current_row.version AND e.to_status=current_row.status)
          OR (current_row.version=2 AND (first_event.action<>'TAKE_OWNERSHIP' OR NOT EXISTS(
              SELECT 1 FROM public.r102_recommendation_events e WHERE e.recommendation_id=current_row.recommendation_id
              AND e.version=2 AND e.from_status='UNDER_REVIEW' AND e.occurred_at>=first_event.occurred_at)))
        THEN RAISE EXCEPTION 'R102_TRACKING_INCOMPLETE'; END IF;
        RETURN NULL;
      END $$""")
    op.execute('DROP TRIGGER r102_tracking_complete ON public.r102_recommendation_tracking')
    op.execute('CREATE CONSTRAINT TRIGGER r102_tracking_complete AFTER INSERT OR UPDATE ON public.r102_recommendation_tracking DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION public.r102_tracking_complete()')
    op.execute("""CREATE OR REPLACE FUNCTION public.r102_event_matches() RETURNS trigger
      LANGUAGE plpgsql SET search_path=pg_catalog AS $$ BEGIN
        IF NOT EXISTS(SELECT 1 FROM public.r102_recommendation_tracking t WHERE t.recommendation_id=NEW.recommendation_id
            AND t.version=NEW.version AND t.status=NEW.to_status
            AND (NEW.version<>1 OR (t.owner_user_id=NEW.actor_user_id AND t.taken_at=NEW.occurred_at)))
          OR (NEW.version=2 AND NOT EXISTS(SELECT 1 FROM public.r102_recommendation_events e
            WHERE e.recommendation_id=NEW.recommendation_id AND e.version=1 AND e.action='TAKE_OWNERSHIP'
            AND e.to_status=NEW.from_status AND e.occurred_at<=NEW.occurred_at))
        THEN RAISE EXCEPTION 'R102_EVENT_MISMATCH'; END IF;
        RETURN NEW;
      END $$""")
    # No UPDATE privilege on ownership/scope/time; no UPDATE/DELETE on events or snapshots.
    op.execute('REVOKE UPDATE ON public.r102_recommendation_tracking FROM ui47_app')
    op.execute('GRANT UPDATE(status,version) ON public.r102_recommendation_tracking TO ui47_app')


def downgrade():
    raise RuntimeError('R102_DECISION_RETENTION_REQUIRES_SEPARATE_APPROVAL')
