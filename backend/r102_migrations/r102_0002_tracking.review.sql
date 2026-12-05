BEGIN;

-- Running upgrade r102_0001 -> r102_0002_tracking

CREATE TABLE public.r102_recommendation_tracking (
    recommendation_id INTEGER NOT NULL,
    company_id INTEGER NOT NULL,
    equipment_id INTEGER NOT NULL,
    status VARCHAR(32) NOT NULL,
    version INTEGER NOT NULL,
    owner_user_id INTEGER NOT NULL,
    taken_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (recommendation_id),
    CONSTRAINT ck_r102_tracking_first_transition CHECK (status='UNDER_REVIEW' AND version=1),
    FOREIGN KEY(recommendation_id) REFERENCES public.r102_recommendations (id) ON DELETE RESTRICT,
    FOREIGN KEY(company_id) REFERENCES public.companies (id) ON DELETE RESTRICT,
    FOREIGN KEY(equipment_id) REFERENCES public.equipments (id) ON DELETE RESTRICT,
    FOREIGN KEY(owner_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT
);

CREATE TABLE public.r102_recommendation_events (
    id SERIAL NOT NULL,
    recommendation_id INTEGER NOT NULL,
    action VARCHAR(32) NOT NULL,
    from_status VARCHAR(32) NOT NULL,
    to_status VARCHAR(32) NOT NULL,
    version INTEGER NOT NULL,
    actor_user_id INTEGER NOT NULL,
    occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_r102_event_first_transition CHECK (action='TAKE_OWNERSHIP' AND from_status='PENDING' AND to_status='UNDER_REVIEW' AND version=1),
    CONSTRAINT uq_r102_event_version UNIQUE (recommendation_id, version),
    FOREIGN KEY(recommendation_id) REFERENCES public.r102_recommendation_tracking (recommendation_id) ON DELETE RESTRICT,
    FOREIGN KEY(actor_user_id) REFERENCES public.local_users (id) ON DELETE RESTRICT
);

CREATE FUNCTION public.r102_tracking_complete() RETURNS trigger LANGUAGE plpgsql
        SET search_path=pg_catalog AS $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM public.r102_recommendations r
            WHERE r.id=NEW.recommendation_id AND r.company_id=NEW.company_id AND r.equipment_id=NEW.equipment_id)
          OR (SELECT count(*) FROM public.r102_recommendation_events e
            WHERE e.recommendation_id=NEW.recommendation_id AND e.version=NEW.version
              AND e.actor_user_id=NEW.owner_user_id AND e.occurred_at=NEW.taken_at) <> 1
          THEN RAISE EXCEPTION 'R102_TRACKING_INCOMPLETE'; END IF;
          RETURN NULL;
        END $$;

CREATE FUNCTION public.r102_event_matches() RETURNS trigger LANGUAGE plpgsql
        SET search_path=pg_catalog AS $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM public.r102_recommendation_tracking t
            WHERE t.recommendation_id=NEW.recommendation_id AND t.version=NEW.version
              AND t.owner_user_id=NEW.actor_user_id AND t.taken_at=NEW.occurred_at)
          THEN RAISE EXCEPTION 'R102_EVENT_MISMATCH'; END IF;
          RETURN NEW;
        END $$;

CREATE CONSTRAINT TRIGGER r102_tracking_complete AFTER INSERT ON public.r102_recommendation_tracking DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION public.r102_tracking_complete();

CREATE TRIGGER r102_event_matches BEFORE INSERT ON public.r102_recommendation_events FOR EACH ROW EXECUTE FUNCTION public.r102_event_matches();

CREATE TRIGGER r102_immutable BEFORE UPDATE OR DELETE ON public.r102_recommendation_tracking FOR EACH ROW EXECUTE FUNCTION public.r102_immutable();

REVOKE ALL ON public.r102_recommendation_tracking FROM PUBLIC, ui47_app;

GRANT SELECT, INSERT ON public.r102_recommendation_tracking TO ui47_app;

CREATE TRIGGER r102_immutable BEFORE UPDATE OR DELETE ON public.r102_recommendation_events FOR EACH ROW EXECUTE FUNCTION public.r102_immutable();

REVOKE ALL ON public.r102_recommendation_events FROM PUBLIC, ui47_app;

GRANT SELECT, INSERT ON public.r102_recommendation_events TO ui47_app;

GRANT USAGE ON SEQUENCE public.r102_recommendation_events_id_seq TO ui47_app;

REVOKE ALL ON FUNCTION public.r102_tracking_complete() FROM PUBLIC;

REVOKE ALL ON FUNCTION public.r102_event_matches() FROM PUBLIC;

UPDATE public.r102_alembic_version SET version_num='r102_0002_tracking' WHERE public.r102_alembic_version.version_num = 'r102_0001';

COMMIT;
