-- Additive opt-in extension of rbac_042_permissions. Caller verifies DEV identity.
-- No business row changes, seed, base revision change or automatic startup apply.
CREATE TABLE public.sensor_write_grants (
    membership_id integer PRIMARY KEY REFERENCES public.company_memberships(id) ON DELETE RESTRICT,
    can_create boolean NOT NULL DEFAULT false,
    can_update boolean NOT NULL DEFAULT false
);
COMMENT ON TABLE public.sensor_write_grants IS 'SEN-WRITE-01:v1';
CREATE TABLE public.sensor_write_audit (
    id uuid PRIMARY KEY,
    actor_user_id integer NOT NULL CHECK (actor_user_id > 0),
    company_id integer NOT NULL CHECK (company_id > 0),
    sensor_id integer NOT NULL CHECK (sensor_id > 0),
    operation text NOT NULL CHECK (operation IN ('create','update')),
    before_version varchar(64),
    after_version varchar(64) NOT NULL CHECK (after_version ~ '^[a-f0-9]{64}$'),
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK ((operation='create' AND before_version IS NULL)
        OR (operation='update' AND before_version IS NOT NULL AND before_version ~ '^[a-f0-9]{64}$'))
);
COMMENT ON TABLE public.sensor_write_audit IS 'SEN-WRITE-01:v1';
-- Grant changes serialize on the same user lock as session authorization.
-- Application credentials cannot change grants or disable this owner trigger.
CREATE FUNCTION public.sensor_write_grant_lock() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path TO pg_catalog, pg_temp AS $sensor_grant$
BEGIN
    IF TG_OP='UPDATE' AND NEW.membership_id IS DISTINCT FROM OLD.membership_id THEN
        RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='SENSOR_GRANT_MEMBERSHIP_IMMUTABLE';
    END IF;
    PERFORM u.id FROM public.local_users u JOIN public.company_memberships m ON m.user_id=u.id
        WHERE m.id=CASE WHEN TG_OP='DELETE' THEN OLD.membership_id ELSE NEW.membership_id END
        FOR UPDATE OF u;
    IF TG_OP='DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END;
$sensor_grant$;
REVOKE ALL ON FUNCTION public.sensor_write_grant_lock() FROM PUBLIC;
CREATE TRIGGER sensor_write_grant_lock BEFORE INSERT OR UPDATE OR DELETE ON public.sensor_write_grants
    FOR EACH ROW EXECUTE FUNCTION public.sensor_write_grant_lock();
ALTER TABLE public.sensor_write_grants ENABLE ALWAYS TRIGGER sensor_write_grant_lock;
REVOKE ALL ON public.sensor_write_grants, public.sensor_write_audit FROM PUBLIC, ui47_app;
GRANT SELECT ON public.sensor_write_grants TO ui47_app;
GRANT INSERT (id,actor_user_id,company_id,sensor_id,operation,before_version,after_version)
    ON public.sensor_write_audit TO ui47_app;
-- Replace historical broad Sensors DML by the exact command contract.
REVOKE INSERT, UPDATE, DELETE ON public.sensors FROM ui47_app;
GRANT INSERT (name,code,sensor_type,unit,description,status,equipment_id,created_at,updated_at)
    ON public.sensors TO ui47_app;
GRANT UPDATE (name,code,description,status,updated_at) ON public.sensors TO ui47_app;
DO $sequence$ DECLARE seq regclass;
BEGIN
    seq := pg_get_serial_sequence('public.sensors','id')::regclass;
    IF seq IS NULL THEN RAISE EXCEPTION 'SENSOR_SEQUENCE_REQUIRED'; END IF;
    EXECUTE format('REVOKE ALL ON SEQUENCE %s FROM ui47_app',seq);
    EXECUTE format('GRANT USAGE ON SEQUENCE %s TO ui47_app',seq);
END; $sequence$;
