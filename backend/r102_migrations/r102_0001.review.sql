-- OFFLINE REVIEW ONLY. Apply only after human authorization through the guarded r102_migrate.py CLI.
BEGIN;

CREATE TABLE public.r102_alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT r102_alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> r102_0001

CREATE TABLE public.r102_recommendations (
    id SERIAL NOT NULL, 
    company_id INTEGER NOT NULL, 
    equipment_id INTEGER NOT NULL, 
    sensor_id INTEGER NOT NULL, 
    target_measurement_id INTEGER NOT NULL, 
    rule_id VARCHAR(64) NOT NULL, 
    rule_version VARCHAR(32) NOT NULL, 
    synthetic BOOLEAN NOT NULL, 
    author_user_id INTEGER NOT NULL, 
    recorded_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    deduplication_key VARCHAR(64) NOT NULL, 
    snapshot JSON NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_r102_business UNIQUE (deduplication_key), 
    CONSTRAINT ck_r102_key CHECK (deduplication_key ~ '^[a-f0-9]{64}$'), 
    CONSTRAINT ck_r102_eligible CHECK ((snapshot->>'status' = 'COMPUTED' AND snapshot->'recommendation'->>'status' = 'RECOMMENDED') IS TRUE), 
    CONSTRAINT ck_r102_size CHECK (octet_length(snapshot::text) <= 65536), 
    FOREIGN KEY(company_id) REFERENCES public.companies (id) ON DELETE RESTRICT, 
    FOREIGN KEY(equipment_id) REFERENCES public.equipments (id) ON DELETE RESTRICT, 
    FOREIGN KEY(sensor_id) REFERENCES public.sensors (id) ON DELETE RESTRICT, 
    FOREIGN KEY(target_measurement_id) REFERENCES public.measurements (id) ON DELETE RESTRICT, 
    FOREIGN KEY(author_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT
);

CREATE INDEX ix_r102_equipment_history ON public.r102_recommendations (company_id, equipment_id, id);

CREATE FUNCTION public.r102_immutable() RETURNS trigger LANGUAGE plpgsql
        SET search_path=pg_catalog AS $$ BEGIN RAISE EXCEPTION 'R102_IMMUTABLE_HISTORY'; END $$;

CREATE TRIGGER r102_immutable BEFORE UPDATE OR DELETE ON public.r102_recommendations FOR EACH ROW EXECUTE FUNCTION public.r102_immutable();

REVOKE ALL ON FUNCTION public.r102_immutable() FROM PUBLIC;

REVOKE ALL ON public.r102_recommendations FROM PUBLIC, ui47_app;

GRANT SELECT, INSERT ON public.r102_recommendations TO ui47_app;

GRANT USAGE ON SEQUENCE public.r102_recommendations_id_seq TO ui47_app;

CREATE FUNCTION public.r102_lock_sources(integer,integer,integer,integer)
        RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
        BEGIN
          LOCK TABLE public.measurements IN SHARE MODE;
          IF NOT EXISTS(SELECT 1 FROM public.sensors n JOIN public.equipments e ON e.id=n.equipment_id
            JOIN public.sites s ON s.id=e.site_id JOIN public.measurements m ON m.sensor_id=n.id
            WHERE s.company_id=$1 AND e.id=$2 AND n.id=$3 AND m.id=$4)
          THEN RAISE EXCEPTION 'R102_SOURCE_SCOPE_REFUSED'; END IF;
        END $$;

REVOKE ALL ON FUNCTION public.r102_lock_sources(integer,integer,integer,integer) FROM PUBLIC;

GRANT EXECUTE ON FUNCTION public.r102_lock_sources(integer,integer,integer,integer) TO ui47_app;

INSERT INTO public.r102_alembic_version (version_num) VALUES ('r102_0001') RETURNING public.r102_alembic_version.version_num;

COMMIT;

