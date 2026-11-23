BEGIN;

-- Running upgrade b2b_0002_analyze -> mvp_0001_local_auth

SET LOCAL search_path TO public,pg_catalog;

CREATE TABLE local_credentials (
    user_id INTEGER NOT NULL, 
    credential_id UUID NOT NULL, 
    external_identity_id INTEGER NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    password_hash VARCHAR(512) NOT NULL, 
    PRIMARY KEY (user_id), 
    FOREIGN KEY(user_id) REFERENCES local_users (id) ON DELETE RESTRICT, 
    FOREIGN KEY(external_identity_id, user_id) REFERENCES external_identities (id, user_id) ON DELETE RESTRICT, 
    CONSTRAINT ck_local_credentials_email CHECK (email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254), 
    CONSTRAINT ck_local_credentials_hash CHECK (password_hash LIKE '$argon2id$%' AND length(password_hash) <= 512), 
    UNIQUE (credential_id), 
    UNIQUE (external_identity_id), 
    UNIQUE (email)
);

CREATE TABLE local_login_buckets (
    bucket VARCHAR(64) NOT NULL, 
    window_started TIMESTAMP WITH TIME ZONE NOT NULL, 
    attempts INTEGER NOT NULL, 
    PRIMARY KEY (bucket), 
    CONSTRAINT ck_local_login_buckets_attempts CHECK (attempts > 0)
);

CREATE INDEX ix_local_login_buckets_window_started ON local_login_buckets (window_started);

REVOKE ALL ON public.local_credentials, public.local_login_buckets FROM PUBLIC;

CREATE FUNCTION public.auth_mvp_identifier_immutable() RETURNS pg_catalog.trigger
LANGUAGE plpgsql SECURITY INVOKER
SET search_path TO pg_catalog, pg_temp
AS $mvp_identifier$
BEGIN
    IF pg_catalog.to_jsonb(NEW)->TG_ARGV[0] IS DISTINCT FROM pg_catalog.to_jsonb(OLD)->TG_ARGV[0] THEN
        RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='MVP_IDENTIFIER_IMMUTABLE';
    END IF;
    RETURN NEW;
END;
$mvp_identifier$;

REVOKE ALL ON FUNCTION public.auth_mvp_identifier_immutable() FROM PUBLIC;

CREATE TRIGGER auth_mvp_immutable_local_users BEFORE UPDATE OF id ON public.local_users FOR EACH ROW EXECUTE FUNCTION public.auth_mvp_identifier_immutable('id');

ALTER TABLE public.local_users ENABLE ALWAYS TRIGGER auth_mvp_immutable_local_users;

CREATE TRIGGER auth_mvp_immutable_external_identities BEFORE UPDATE OF id ON public.external_identities FOR EACH ROW EXECUTE FUNCTION public.auth_mvp_identifier_immutable('id');

ALTER TABLE public.external_identities ENABLE ALWAYS TRIGGER auth_mvp_immutable_external_identities;

CREATE TRIGGER auth_mvp_immutable_company_memberships BEFORE UPDATE OF id ON public.company_memberships FOR EACH ROW EXECUTE FUNCTION public.auth_mvp_identifier_immutable('id');

ALTER TABLE public.company_memberships ENABLE ALWAYS TRIGGER auth_mvp_immutable_company_memberships;

CREATE TRIGGER auth_mvp_immutable_membership_permissions BEFORE UPDATE OF membership_id ON public.membership_permissions FOR EACH ROW EXECUTE FUNCTION public.auth_mvp_identifier_immutable('membership_id');

ALTER TABLE public.membership_permissions ENABLE ALWAYS TRIGGER auth_mvp_immutable_membership_permissions;

GRANT SELECT (id, state) ON TABLE public.local_users TO ui47_app;

GRANT UPDATE (id) ON TABLE public.local_users TO ui47_app;

GRANT SELECT (id, user_id, issuer, subject) ON TABLE public.external_identities TO ui47_app;

GRANT UPDATE (id) ON TABLE public.external_identities TO ui47_app;

GRANT SELECT (id, user_id, company_id, state, role) ON TABLE public.company_memberships TO ui47_app;

GRANT UPDATE (id) ON TABLE public.company_memberships TO ui47_app;

GRANT SELECT (membership_id, permission, role) ON TABLE public.membership_permissions TO ui47_app;

GRANT UPDATE (membership_id) ON TABLE public.membership_permissions TO ui47_app;

GRANT SELECT (secret_digest, csrf_digest, user_id, external_identity_id, authenticated_at, created_at, last_activity_at, absolute_expires_at, idle_timeout_seconds, absolute_timeout_seconds, revoked_at, replaced_by, contract_version) ON TABLE public.application_sessions TO ui47_app;

GRANT INSERT (secret_digest, csrf_digest, user_id, external_identity_id, authenticated_at, created_at, last_activity_at, absolute_expires_at, idle_timeout_seconds, absolute_timeout_seconds, revoked_at, replaced_by, contract_version) ON TABLE public.application_sessions TO ui47_app;

GRANT UPDATE (last_activity_at, revoked_at, replaced_by) ON TABLE public.application_sessions TO ui47_app;

GRANT SELECT (user_id, credential_id, external_identity_id, email, password_hash) ON TABLE public.local_credentials TO ui47_app;

GRANT SELECT (bucket, window_started, attempts) ON TABLE public.local_login_buckets TO ui47_app;

GRANT INSERT (bucket, window_started, attempts) ON TABLE public.local_login_buckets TO ui47_app;

GRANT UPDATE (window_started, attempts) ON TABLE public.local_login_buckets TO ui47_app;

GRANT DELETE ON TABLE public.local_login_buckets TO ui47_app;

UPDATE public.alembic_version SET version_num='mvp_0001_local_auth' WHERE public.alembic_version.version_num = 'b2b_0002_analyze';

COMMIT;

