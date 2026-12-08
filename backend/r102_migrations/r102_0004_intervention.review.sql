BEGIN;

-- Running upgrade r102_0003_decisions -> r102_0004_intervention

CREATE TABLE public.r102_maintenance_links (
    recommendation_id INTEGER NOT NULL,
    company_id INTEGER NOT NULL,
    equipment_id INTEGER NOT NULL,
    maintenance_id INTEGER NOT NULL,
    tracking_version INTEGER NOT NULL,
    created_by_user_id INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    creation_payload JSONB NOT NULL,
    PRIMARY KEY (recommendation_id),
    CONSTRAINT uq_r102_maintenance_link UNIQUE (maintenance_id),
    CONSTRAINT ck_r102_link_version CHECK (tracking_version IN (1,2)),
    FOREIGN KEY(recommendation_id) REFERENCES public.r102_recommendations (id) ON DELETE RESTRICT,
    FOREIGN KEY(company_id) REFERENCES public.companies (id) ON DELETE RESTRICT,
    FOREIGN KEY(equipment_id) REFERENCES public.equipments (id) ON DELETE RESTRICT,
    FOREIGN KEY(maintenance_id) REFERENCES public.maintenance_records (id) ON DELETE RESTRICT,
    FOREIGN KEY(created_by_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT
);

CREATE INDEX ix_r102_maintenance_links_company_id ON public.r102_maintenance_links (company_id);

-- No general maintenance INSERT/UPDATE/DELETE privilege is granted to the server.
REVOKE ALL ON public.r102_maintenance_links FROM PUBLIC,ui47_app;
GRANT SELECT ON public.r102_maintenance_links TO ui47_app;
CREATE TRIGGER r102_immutable BEFORE UPDATE OR DELETE ON public.r102_maintenance_links
FOR EACH ROW EXECUTE FUNCTION public.r102_immutable();

CREATE FUNCTION public.r102_intervention_link_guard() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM public.r102_recommendations r
   JOIN public.r102_recommendation_tracking t ON t.recommendation_id=r.id
   JOIN public.maintenance_records m ON m.id=NEW.maintenance_id
   JOIN public.equipments e ON e.id=m.equipment_id JOIN public.sites s ON s.id=e.site_id
   WHERE r.id=NEW.recommendation_id AND r.company_id=NEW.company_id AND r.equipment_id=NEW.equipment_id
     AND t.company_id=r.company_id AND t.equipment_id=r.equipment_id
     AND t.status='ACTION_REQUIRED' AND t.version=NEW.tracking_version
     AND m.equipment_id=r.equipment_id AND s.company_id=r.company_id
     AND m.status='planned' AND m.created_at=NEW.created_at AND m.updated_at=NEW.created_at
     AND NEW.creation_payload=jsonb_build_object('title',m.title,'maintenance_type',m.maintenance_type,
       'priority',m.priority,'description',m.description,'planned_at',m.planned_at,'status',m.status))
 THEN RAISE EXCEPTION 'R102_INTERVENTION_LINK_MISMATCH'; END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION public.r102_intervention_link_guard() FROM PUBLIC;
CREATE TRIGGER r102_intervention_link_guard BEFORE INSERT ON public.r102_maintenance_links
FOR EACH ROW EXECUTE FUNCTION public.r102_intervention_link_guard();

CREATE FUNCTION public.r102_intervention_equipment_guard() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$ BEGIN
 IF NEW.equipment_id IS DISTINCT FROM OLD.equipment_id AND EXISTS(
   SELECT 1 FROM public.r102_maintenance_links WHERE maintenance_id=OLD.id)
 THEN RAISE EXCEPTION 'R102_INTERVENTION_SCOPE_IMMUTABLE'; END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION public.r102_intervention_equipment_guard() FROM PUBLIC;
CREATE TRIGGER r102_intervention_equipment_guard BEFORE UPDATE OF equipment_id ON public.maintenance_records
FOR EACH ROW EXECUTE FUNCTION public.r102_intervention_equipment_guard();

CREATE FUNCTION public.r102_create_intervention_v1(p_reference text,p_company integer,p_record integer,
 p_version integer,p_title text,p_type text,p_priority text,p_description text,p_planned timestamptz)
RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE actor integer; member integer; member_role text; stored public.application_sessions%%ROWTYPE;
        source public.r102_recommendations%%ROWTYPE; tracking public.r102_recommendation_tracking%%ROWTYPE;
        sampled timestamptz; intervention integer;
BEGIN
 IF p_reference IS NULL OR p_reference !~ '^[0-9a-f]{64}$' OR p_company IS NULL OR p_company<=0
   OR p_record IS NULL OR p_record<=0 OR p_version IS NULL OR p_version NOT IN (1,2)
   OR p_title IS NULL OR char_length(p_title) NOT BETWEEN 1 AND 255 OR p_title IS DISTINCT FROM public.r102_normalize_comment(p_title)
   OR (p_planned IS NOT NULL AND (NOT isfinite(p_planned) OR p_planned<'0001-01-01T00:00:00Z'::timestamptz OR p_planned>='10000-01-01T00:00:00Z'::timestamptz))
   OR p_title ~ '[[:cntrl:]]' OR p_type IS NULL OR p_type NOT IN ('preventive','corrective','predictive')
   OR p_priority IS NULL OR p_priority NOT IN ('low','medium','high','critical')
   OR (p_description IS NOT NULL AND (char_length(p_description) NOT BETWEEN 1 AND 2000
     OR p_description IS DISTINCT FROM public.r102_normalize_comment(p_description)
     OR p_description ~ ('[' || chr(1) || '-' || chr(8) || chr(11) || chr(12) || chr(14) || '-' || chr(31) || chr(127) || ']')))
 THEN RAISE EXCEPTION 'R102_INTERVENTION_INVALID_REQUEST'; END IF;
 SELECT user_id INTO actor FROM public.application_sessions WHERE secret_digest=p_reference;
 IF actor IS NULL THEN RAISE EXCEPTION 'R102_INTERVENTION_SESSION_REQUIRED'; END IF;
 -- Same authority lock ordering as the qualified professional session store.
 PERFORM id FROM public.local_users WHERE id=actor AND state='active' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'R102_INTERVENTION_SESSION_REQUIRED'; END IF;
 SELECT * INTO stored FROM public.application_sessions WHERE secret_digest=p_reference FOR UPDATE;
 sampled:=clock_timestamp();
 IF NOT FOUND OR stored.user_id<>actor OR stored.revoked_at IS NOT NULL OR stored.replaced_by IS NOT NULL
   OR stored.contract_version<>'b2b-session-v1' OR sampled<stored.last_activity_at
   OR sampled>=stored.absolute_expires_at
   OR sampled>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second'
   OR EXISTS(SELECT 1 FROM public.platform_sessions WHERE secret_digest=p_reference)
 THEN RAISE EXCEPTION 'R102_INTERVENTION_SESSION_REQUIRED'; END IF;
 PERFORM id FROM public.external_identities WHERE id=stored.external_identity_id AND user_id=actor FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'R102_INTERVENTION_SESSION_REQUIRED'; END IF;
 SELECT id,role INTO member,member_role FROM public.company_memberships
   WHERE user_id=actor AND company_id=p_company AND state='active' AND role IN ('technician','company_admin') FOR UPDATE;
 IF member IS NULL THEN RAISE EXCEPTION 'R102_INTERVENTION_FORBIDDEN'; END IF;
 PERFORM permission FROM public.membership_permissions WHERE membership_id=member FOR SHARE;
 IF (SELECT count(DISTINCT permission) FROM public.membership_permissions WHERE membership_id=member AND role=member_role
   AND permission IN ('assets:read','measurements:read','predictions:read','maintenance:write'))<>4
 THEN RAISE EXCEPTION 'R102_INTERVENTION_FORBIDDEN'; END IF;
 SELECT * INTO source FROM public.r102_recommendations WHERE id=p_record AND company_id=p_company;
 IF NOT FOUND THEN RAISE EXCEPTION 'R102_INTERVENTION_FORBIDDEN'; END IF;
 PERFORM e.id FROM public.equipments e JOIN public.sites s ON s.id=e.site_id
   WHERE e.id=source.equipment_id AND s.company_id=p_company FOR SHARE OF e,s;
 IF NOT FOUND THEN RAISE EXCEPTION 'R102_INTERVENTION_FORBIDDEN'; END IF;
 SELECT * INTO tracking FROM public.r102_recommendation_tracking WHERE recommendation_id=p_record FOR UPDATE;
 IF NOT FOUND OR tracking.status<>'ACTION_REQUIRED' OR tracking.company_id<>p_company
   OR tracking.equipment_id<>source.equipment_id THEN RAISE EXCEPTION 'R102_ACTION_REQUIRED'; END IF;
 IF tracking.version<>p_version THEN RAISE EXCEPTION 'R102_TRACKING_VERSION_CONFLICT'; END IF;
 IF EXISTS(SELECT 1 FROM public.r102_maintenance_links WHERE recommendation_id=p_record)
 THEN RAISE EXCEPTION 'R102_INTERVENTION_EXISTS'; END IF;
 sampled:=clock_timestamp();
 IF sampled>=stored.absolute_expires_at OR sampled>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second'
 THEN RAISE EXCEPTION 'R102_INTERVENTION_SESSION_REQUIRED'; END IF;
 INSERT INTO public.maintenance_records(equipment_id,maintenance_type,status,priority,title,description,
   planned_at,created_at,updated_at) VALUES(source.equipment_id,p_type,'planned',p_priority,p_title,
   p_description,p_planned,sampled,sampled) RETURNING id INTO intervention;
 INSERT INTO public.r102_maintenance_links(recommendation_id,company_id,equipment_id,maintenance_id,
   tracking_version,created_by_user_id,created_at,creation_payload)
 VALUES(p_record,p_company,source.equipment_id,intervention,p_version,actor,sampled,
   jsonb_build_object('title',p_title,'maintenance_type',p_type,'priority',p_priority,
     'description',p_description,'planned_at',p_planned,'status','planned'));
 IF clock_timestamp()>=stored.absolute_expires_at OR clock_timestamp()>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second'
 THEN RAISE EXCEPTION 'R102_INTERVENTION_SESSION_REQUIRED'; END IF;
 RETURN intervention;
END $$;
REVOKE ALL ON FUNCTION public.r102_create_intervention_v1(text,integer,integer,integer,text,text,text,text,timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.r102_create_intervention_v1(text,integer,integer,integer,text,text,text,text,timestamptz) TO ui47_app;;

UPDATE public.r102_alembic_version SET version_num='r102_0004_intervention' WHERE public.r102_alembic_version.version_num = 'r102_0003_decisions';

COMMIT;
