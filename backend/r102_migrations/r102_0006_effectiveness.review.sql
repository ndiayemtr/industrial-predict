BEGIN;

-- Running upgrade r102_0005_execution -> r102_0006_effectiveness

CREATE TABLE public.maintenance_effectiveness (
    id SERIAL NOT NULL, 
    maintenance_id INTEGER NOT NULL, 
    company_id INTEGER NOT NULL, 
    equipment_id INTEGER NOT NULL, 
    sequence INTEGER NOT NULL, 
    actor_user_id INTEGER NOT NULL, 
    evaluated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    rules_version VARCHAR(60) NOT NULL, 
    outcome VARCHAR(30) NOT NULL, 
    evidence_sha256 VARCHAR(64) NOT NULL, 
    evidence JSONB NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(actor_user_id, company_id) REFERENCES public.company_memberships (user_id, company_id) ON DELETE RESTRICT, 
    CONSTRAINT uq_effectiveness_sequence UNIQUE (maintenance_id, sequence), 
    CONSTRAINT ck_effectiveness_outcome CHECK (sequence>0 AND outcome IN ('EFFECTIVE','PARTIALLY_EFFECTIVE','INEFFECTIVE','INSUFFICIENT_DATA')), 
    CONSTRAINT ck_effectiveness_evidence CHECK (evidence_sha256 ~ '^[0-9a-f]{64}$' AND jsonb_typeof(evidence)='object'), 
    FOREIGN KEY(maintenance_id) REFERENCES public.maintenance_records (id) ON DELETE RESTRICT, 
    FOREIGN KEY(company_id) REFERENCES public.companies (id) ON DELETE RESTRICT, 
    FOREIGN KEY(equipment_id) REFERENCES public.equipments (id) ON DELETE RESTRICT, 
    FOREIGN KEY(actor_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT
);

CREATE INDEX ix_maintenance_effectiveness_company_id ON public.maintenance_effectiveness (company_id);

CREATE INDEX ix_maintenance_effectiveness_maintenance_id ON public.maintenance_effectiveness (maintenance_id);

-- Additive, immutable history. Privileges are reviewed/applied separately.
REVOKE ALL ON public.maintenance_effectiveness FROM PUBLIC;
-- Existing application role, new objects only. Applied only with migration approval.
GRANT SELECT,INSERT ON public.maintenance_effectiveness TO ui47_app;
GRANT USAGE ON SEQUENCE public.maintenance_effectiveness_id_seq TO ui47_app;
CREATE FUNCTION public.maintenance_effectiveness_guard() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE m public.maintenance_records%%ROWTYPE; cid integer;
BEGIN
 IF TG_OP <> 'INSERT' THEN
  RAISE EXCEPTION 'MAINTENANCE_EFFECTIVENESS_IMMUTABLE';
 END IF;
 SELECT * INTO m FROM public.maintenance_records WHERE id=NEW.maintenance_id FOR UPDATE;
 SELECT s.company_id INTO cid FROM public.equipments e JOIN public.sites s ON s.id=e.site_id WHERE e.id=m.equipment_id;
 IF m.id IS NULL OR m.status<>'completed' OR m.started_at IS NULL OR m.completed_at IS NULL
  OR m.started_at>m.completed_at OR NEW.company_id IS DISTINCT FROM cid
  OR NEW.equipment_id IS DISTINCT FROM m.equipment_id
  OR NEW.sequence<>(SELECT coalesce(max(sequence),0)+1 FROM public.maintenance_effectiveness WHERE maintenance_id=m.id)
  OR NEW.rules_version<>'r102-effectiveness-v1'
  OR NEW.evaluated_at<m.completed_at
  OR NEW.evidence->>'schema_version' IS DISTINCT FROM 'r102-effectiveness-evidence-v1'
  OR NEW.evidence->>'outcome' IS DISTINCT FROM NEW.outcome
  OR (NEW.evidence->>'company_id')::integer IS DISTINCT FROM NEW.company_id
  OR (NEW.evidence->'intervention'->>'maintenance_id')::integer IS DISTINCT FROM NEW.maintenance_id
  OR (NEW.evidence->'intervention'->>'equipment_id')::integer IS DISTINCT FROM NEW.equipment_id
  OR (NEW.evidence->'intervention'->>'started_at')::timestamptz IS DISTINCT FROM m.started_at
  OR (NEW.evidence->'intervention'->>'completed_at')::timestamptz IS DISTINCT FROM m.completed_at
  OR (NEW.evidence->'intervention'->>'execution_version')::integer IS DISTINCT FROM
     coalesce((SELECT version FROM public.maintenance_execution WHERE maintenance_id=m.id),0)
  OR NEW.evidence->'intervention'->>'declared_outcome' IS DISTINCT FROM
     (SELECT outcome FROM public.maintenance_execution WHERE maintenance_id=m.id)
 THEN RAISE EXCEPTION 'MAINTENANCE_EFFECTIVENESS_INCONSISTENT'; END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION public.maintenance_effectiveness_guard() FROM PUBLIC;
CREATE TRIGGER maintenance_effectiveness_guard BEFORE INSERT OR UPDATE OR DELETE ON public.maintenance_effectiveness
FOR EACH ROW EXECUTE FUNCTION public.maintenance_effectiveness_guard();
CREATE TRIGGER maintenance_effectiveness_no_truncate BEFORE TRUNCATE ON public.maintenance_effectiveness
FOR EACH STATEMENT EXECUTE FUNCTION public.maintenance_effectiveness_guard();;

UPDATE public.r102_alembic_version SET version_num='r102_0006_effectiveness' WHERE public.r102_alembic_version.version_num = 'r102_0005_execution';

COMMIT;

