BEGIN;

-- Running upgrade r102_0004_intervention -> r102_0005_execution

CREATE TABLE public.maintenance_execution (
    maintenance_id INTEGER NOT NULL,
    company_id INTEGER NOT NULL,
    equipment_id INTEGER NOT NULL,
    version INTEGER NOT NULL,
    status VARCHAR(30) NOT NULL,
    assignee_user_id INTEGER NOT NULL,
    started_by_user_id INTEGER NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE NOT NULL,
    completed_by_user_id INTEGER,
    completed_at TIMESTAMP WITH TIME ZONE,
    completion_report TEXT,
    outcome VARCHAR(30),
    PRIMARY KEY (maintenance_id),
    CONSTRAINT fk_execution_assignee_user_id_company FOREIGN KEY(assignee_user_id, company_id) REFERENCES public.company_memberships (user_id, company_id) ON DELETE RESTRICT,
    CONSTRAINT fk_execution_started_by_user_id_company FOREIGN KEY(started_by_user_id, company_id) REFERENCES public.company_memberships (user_id, company_id) ON DELETE RESTRICT,
    CONSTRAINT fk_execution_completed_by_user_id_company FOREIGN KEY(completed_by_user_id, company_id) REFERENCES public.company_memberships (user_id, company_id) ON DELETE RESTRICT,
    CONSTRAINT ck_execution_lifecycle CHECK ((version=1 AND status='in_progress' AND completed_at IS NULL AND completed_by_user_id IS NULL AND completion_report IS NULL AND outcome IS NULL) OR (version=2 AND status='completed' AND completed_at IS NOT NULL AND completed_at>=started_at AND completed_by_user_id IS NOT NULL AND completion_report IS NOT NULL AND length(completion_report) BETWEEN 1 AND 5000 AND outcome IS NOT NULL AND outcome IN ('RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED'))),
    FOREIGN KEY(maintenance_id) REFERENCES public.maintenance_records (id) ON DELETE RESTRICT,
    FOREIGN KEY(company_id) REFERENCES public.companies (id) ON DELETE RESTRICT,
    FOREIGN KEY(equipment_id) REFERENCES public.equipments (id) ON DELETE RESTRICT,
    FOREIGN KEY(assignee_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT,
    FOREIGN KEY(started_by_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT,
    FOREIGN KEY(completed_by_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT
);

CREATE INDEX ix_maintenance_execution_company_id ON public.maintenance_execution (company_id);

CREATE TABLE public.maintenance_execution_events (
    id SERIAL NOT NULL,
    maintenance_id INTEGER NOT NULL,
    version INTEGER NOT NULL,
    action VARCHAR(20) NOT NULL,
    from_status VARCHAR(30) NOT NULL,
    to_status VARCHAR(30) NOT NULL,
    actor_user_id INTEGER NOT NULL,
    occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
    payload JSONB NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_maintenance_execution_event_version UNIQUE (maintenance_id, version),
    CONSTRAINT ck_execution_event_transition CHECK ((version=1 AND action='START' AND from_status='planned' AND to_status='in_progress') OR (version=2 AND action='COMPLETE' AND from_status='in_progress' AND to_status='completed')),
    FOREIGN KEY(maintenance_id) REFERENCES public.maintenance_execution (maintenance_id) ON DELETE RESTRICT,
    FOREIGN KEY(actor_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT
);

CREATE INDEX ix_execution_events_maintenance ON public.maintenance_execution_events (maintenance_id);

-- Prepared only. Reuse existing app role; no RBAC permission or default grant added.
REVOKE ALL ON public.maintenance_execution,public.maintenance_execution_events FROM PUBLIC,ui47_app;
GRANT SELECT,INSERT,UPDATE ON public.maintenance_execution TO ui47_app;
GRANT SELECT,INSERT ON public.maintenance_execution_events TO ui47_app;
GRANT USAGE ON SEQUENCE public.maintenance_execution_events_id_seq TO ui47_app;
CREATE TRIGGER execution_event_immutable BEFORE UPDATE OR DELETE ON public.maintenance_execution_events
FOR EACH ROW EXECUTE FUNCTION public.r102_immutable();
CREATE FUNCTION public.maintenance_execution_transition_guard() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$ BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'MAINTENANCE_EXECUTION_IMMUTABLE'; END IF;
 IF TG_OP='INSERT' THEN
  IF NEW.version<>1 OR NEW.status<>'in_progress' THEN RAISE EXCEPTION 'MAINTENANCE_EXECUTION_INVALID_START'; END IF;
 ELSE
  IF OLD.version<>1 OR OLD.status<>'in_progress' OR NEW.version<>2 OR NEW.status<>'completed'
   OR ROW(NEW.maintenance_id,NEW.company_id,NEW.equipment_id,NEW.assignee_user_id,NEW.started_by_user_id,NEW.started_at)
    IS DISTINCT FROM ROW(OLD.maintenance_id,OLD.company_id,OLD.equipment_id,OLD.assignee_user_id,OLD.started_by_user_id,OLD.started_at)
  THEN RAISE EXCEPTION 'MAINTENANCE_EXECUTION_TRANSITION_REFUSED'; END IF;
 END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION public.maintenance_execution_transition_guard() FROM PUBLIC;
CREATE TRIGGER execution_transition_guard BEFORE INSERT OR UPDATE OR DELETE ON public.maintenance_execution
FOR EACH ROW EXECUTE FUNCTION public.maintenance_execution_transition_guard();
CREATE FUNCTION public.maintenance_execution_consistency() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE rid integer; x public.maintenance_execution%%ROWTYPE; m public.maintenance_records%%ROWTYPE;
BEGIN
 IF TG_TABLE_NAME='maintenance_records' THEN rid:=NEW.id; ELSE rid:=NEW.maintenance_id; END IF;
 SELECT * INTO x FROM public.maintenance_execution WHERE maintenance_id=rid;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO m FROM public.maintenance_records WHERE id=rid;
 IF NOT FOUND OR m.status<>x.status OR m.equipment_id<>x.equipment_id
  OR m.started_at IS DISTINCT FROM x.started_at OR m.completed_at IS DISTINCT FROM x.completed_at
  OR NOT EXISTS(SELECT 1 FROM public.equipments e JOIN public.sites s ON s.id=e.site_id WHERE e.id=x.equipment_id AND s.company_id=x.company_id)
  OR (SELECT count(*) FROM public.maintenance_execution_events WHERE maintenance_id=rid)<>x.version
  OR NOT EXISTS(SELECT 1 FROM public.maintenance_execution_events e WHERE e.maintenance_id=rid AND e.version=1
   AND e.action='START' AND e.actor_user_id=x.started_by_user_id AND e.occurred_at=x.started_at
   AND e.payload=jsonb_build_object('assignee_user_id',x.assignee_user_id))
 THEN RAISE EXCEPTION 'MAINTENANCE_EXECUTION_INCOMPLETE'; END IF;
 IF x.version=2 AND (
  length(x.completion_report) NOT BETWEEN 1 AND 5000 OR x.completion_report IS DISTINCT FROM public.r102_normalize_comment(x.completion_report)
  OR m.action_taken IS NULL OR length(m.action_taken) NOT BETWEEN 1 AND 5000 OR m.action_taken IS DISTINCT FROM public.r102_normalize_comment(m.action_taken)
  OR x.completion_report ~ ('[' || chr(1) || '-' || chr(8) || chr(11) || chr(12) || chr(14) || '-' || chr(31) || chr(127) || ']')
  OR m.action_taken ~ ('[' || chr(1) || '-' || chr(8) || chr(11) || chr(12) || chr(14) || '-' || chr(31) || chr(127) || ']')
  OR m.downtime_minutes<0 OR m.cost<0 OR m.cost IN ('NaN'::float8,'Infinity'::float8,'-Infinity'::float8)
  OR NOT EXISTS(SELECT 1 FROM public.maintenance_execution_events e WHERE e.maintenance_id=rid AND e.version=2
   AND e.action='COMPLETE' AND e.actor_user_id=x.completed_by_user_id AND e.occurred_at=x.completed_at
   AND e.payload=jsonb_build_object('completion_report',x.completion_report,'action_taken',m.action_taken,'outcome',x.outcome,'downtime_minutes',m.downtime_minutes,'cost',m.cost)))
 THEN RAISE EXCEPTION 'MAINTENANCE_EXECUTION_COMPLETION_INCOMPLETE'; END IF;
 RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION public.maintenance_execution_consistency() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER execution_consistency AFTER INSERT OR UPDATE ON public.maintenance_execution
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION public.maintenance_execution_consistency();
CREATE CONSTRAINT TRIGGER execution_event_consistency AFTER INSERT ON public.maintenance_execution_events
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION public.maintenance_execution_consistency();
CREATE CONSTRAINT TRIGGER maintenance_execution_consistency AFTER UPDATE ON public.maintenance_records
DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION public.maintenance_execution_consistency();;

UPDATE public.r102_alembic_version SET version_num='r102_0005_execution' WHERE public.r102_alembic_version.version_num = 'r102_0004_intervention';

COMMIT;
