-- AUTH-LOCAL-01: review artifact ONLY; never executed by application startup.
-- Requires existing public.local_users/external_identities and their composite
-- UNIQUE(id,user_id). Installation requires explicit approval of destination,
-- schema and ACLs. This file is NOT an enabled general Alembic migration.
BEGIN;
CREATE TABLE public.local_credentials (
    user_id integer PRIMARY KEY REFERENCES public.local_users(id) ON DELETE RESTRICT,
    credential_id uuid NOT NULL UNIQUE,
    external_identity_id integer NOT NULL UNIQUE,
    email varchar(254) NOT NULL UNIQUE,
    password_hash varchar(512) NOT NULL,
    CONSTRAINT fk_local_credentials_identity FOREIGN KEY (external_identity_id, user_id)
        REFERENCES public.external_identities(id, user_id) ON DELETE RESTRICT,
    CONSTRAINT ck_local_credentials_email CHECK (email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254),
    CONSTRAINT ck_local_credentials_hash CHECK (password_hash LIKE '$argon2id$%' AND length(password_hash) <= 512)
);
CREATE TABLE public.local_login_buckets (
    bucket varchar(64) PRIMARY KEY,
    window_started timestamptz NOT NULL,
    attempts integer NOT NULL CHECK (attempts > 0)
);
CREATE INDEX ix_local_login_buckets_window_started ON public.local_login_buckets(window_started);
REVOKE ALL ON public.local_credentials, public.local_login_buckets FROM PUBLIC;
-- No role names or automatic GRANT: approve the existing runtime role explicitly.
-- Required: SELECT only on credentials; SELECT/INSERT/UPDATE/DELETE on buckets.
-- No credential INSERT/UPDATE/DELETE, identity creation or membership grants
-- are needed by the login runtime. Provisioning uses a separate admin authority.
COMMIT;
