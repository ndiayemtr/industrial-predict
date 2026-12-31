-- Additive DEV-DATA-01-FIX-02 contract. Apply only through the guarded operator.
CREATE TABLE public.maintenance_assignments (
 maintenance_id integer NOT NULL REFERENCES public.maintenance_records(id) ON DELETE RESTRICT,
 version integer NOT NULL CHECK (version>0),
 company_id integer NOT NULL REFERENCES public.companies(id) ON DELETE RESTRICT,
 equipment_id integer NOT NULL REFERENCES public.equipments(id) ON DELETE RESTRICT,
 assignee_user_id integer NOT NULL REFERENCES public.local_users(id) ON DELETE RESTRICT,
 actor_user_id integer NOT NULL REFERENCES public.local_users(id) ON DELETE RESTRICT,
 assigned_at timestamptz NOT NULL,
 PRIMARY KEY(maintenance_id,version),
 FOREIGN KEY(assignee_user_id,company_id) REFERENCES public.company_memberships(user_id,company_id) ON DELETE RESTRICT,
 FOREIGN KEY(actor_user_id,company_id) REFERENCES public.company_memberships(user_id,company_id) ON DELETE RESTRICT
);
REVOKE ALL ON public.maintenance_assignments FROM PUBLIC,ui47_app;
GRANT SELECT,INSERT ON public.maintenance_assignments TO ui47_app;
CREATE TRIGGER assignment_immutable BEFORE UPDATE OR DELETE ON public.maintenance_assignments
 FOR EACH ROW EXECUTE FUNCTION public.r102_immutable();
CREATE FUNCTION public.maintenance_assignment_guard() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE m public.maintenance_records%ROWTYPE; previous integer;
BEGIN
 SELECT * INTO m FROM public.maintenance_records WHERE id=NEW.maintenance_id FOR UPDATE;
 IF NOT FOUND OR m.status<>'planned' OR m.started_at IS NOT NULL OR m.completed_at IS NOT NULL
  OR m.equipment_id<>NEW.equipment_id
  OR NOT EXISTS(SELECT 1 FROM public.equipments e JOIN public.sites s ON s.id=e.site_id WHERE e.id=m.equipment_id AND s.company_id=NEW.company_id)
  OR EXISTS(SELECT 1 FROM public.maintenance_execution WHERE maintenance_id=m.id)
 THEN RAISE EXCEPTION 'MAINTENANCE_ASSIGNMENT_REFUSED' USING ERRCODE='23514'; END IF;
 SELECT coalesce(max(version),0) INTO previous FROM public.maintenance_assignments WHERE maintenance_id=m.id;
 IF NEW.version<>previous+1 THEN RAISE EXCEPTION 'MAINTENANCE_ASSIGNMENT_CONFLICT' USING ERRCODE='23505'; END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION public.maintenance_assignment_guard() FROM PUBLIC;
CREATE TRIGGER assignment_guard BEFORE INSERT ON public.maintenance_assignments
 FOR EACH ROW EXECUTE FUNCTION public.maintenance_assignment_guard();
ALTER TABLE public.membership_permissions DROP CONSTRAINT ck_membership_permissions_role_cap;
ALTER TABLE public.membership_permissions ADD CONSTRAINT ck_membership_permissions_role_cap CHECK (
 (role IN ('reader','technician','company_admin') AND permission IN ('companies:read','assets:read','measurements:read','predictions:read')) OR
 (role IN ('technician','company_admin') AND permission='maintenance:write') OR
 (role='company_admin' AND permission IN ('memberships:manage','predictions:analyze','companies:update','permissions:manage','maintenance:assign'))
);
