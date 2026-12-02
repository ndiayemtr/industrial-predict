-- RBAC-04.2-01 REVIEW ONLY. Not an Alembic migration or activation artifact.
-- Never run from the web service; never supply migrator credentials to it.
-- Does not advance alembic_version and always ends with ROLLBACK.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL search_path = pg_catalog, public;

DO $preconditions$
DECLARE expression text; matches boolean;
BEGIN
    IF current_user <> 'ui47_migrator'
       OR current_database() <> 'industrial_predict_dev'
       OR (SELECT array_agg(version_num::text) FROM public.alembic_version)
          IS DISTINCT FROM ARRAY['inv_0001_company_invitations']::text[] THEN
        RAISE EXCEPTION 'RBAC042_SOURCE_IDENTITY_OR_REVISION_MISMATCH';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_class WHERE oid IN
        ('public.membership_permissions'::regclass, 'public.company_memberships'::regclass,
         'public.application_sessions'::regclass) AND relowner <> 'ui47_migrator'::regrole) THEN
        RAISE EXCEPTION 'RBAC042_OWNER_MISMATCH';
    END IF;
    IF to_regclass('public.membership_permission_versions') IS NOT NULL
       OR to_regclass('public.permission_change_audit') IS NOT NULL THEN
        RAISE EXCEPTION 'RBAC042_OBJECT_ALREADY_PRESENT';
    END IF;
    SELECT pg_catalog.pg_get_expr(c.conbin, c.conrelid, false) INTO expression
        FROM pg_catalog.pg_constraint c
        WHERE c.conrelid = 'public.membership_permissions'::regclass
          AND c.conname = 'ck_membership_permissions_role_cap' AND c.contype = 'c'
          AND c.convalidated AND NOT c.connoinherit;
    IF expression IS NULL THEN RAISE EXCEPTION 'RBAC042_SOURCE_CHECK_MISSING'; END IF;
    -- The expression is from the owner-checked catalog, never browser input.
    EXECUTE 'SELECT bool_and((' || expression || ') IS NOT DISTINCT FROM (
        (role IN (''reader'',''technician'',''company_admin'') AND permission IN
            (''companies:read'',''assets:read'',''measurements:read'',''predictions:read'')) OR
        (role IN (''technician'',''company_admin'') AND permission = ''maintenance:write'') OR
        (role = ''company_admin'' AND permission IN
            (''memberships:manage'',''predictions:analyze'',''companies:update''))))
        FROM (VALUES (''reader''),(''technician''),(''company_admin''),(''platform_admin''),(''''),(NULL)) r(role)
        CROSS JOIN (VALUES (''companies:read''),(''companies:update''),(''companies:create''),
            (''assets:read''),(''measurements:read''),(''predictions:read''),(''predictions:analyze''),
            (''maintenance:write''),(''memberships:manage''),(''permissions:manage''),(''unknown''),(''''),(NULL)) p(permission)'
        INTO matches;
    IF matches IS DISTINCT FROM true THEN RAISE EXCEPTION 'RBAC042_SOURCE_CHECK_MISMATCH'; END IF;
END;
$preconditions$;

LOCK TABLE public.company_memberships, public.membership_permissions IN SHARE ROW EXCLUSIVE MODE;

-- Exact explicit ceilings; no grants and no new business roles.
ALTER TABLE public.membership_permissions DROP CONSTRAINT ck_membership_permissions_role_cap;
ALTER TABLE public.membership_permissions ADD CONSTRAINT ck_membership_permissions_role_cap CHECK (
    (role IN ('reader', 'technician', 'company_admin') AND permission IN
        ('companies:read', 'assets:read', 'measurements:read', 'predictions:read')) OR
    (role IN ('technician', 'company_admin') AND permission = 'maintenance:write') OR
    (role = 'company_admin' AND permission IN
        ('memberships:manage', 'predictions:analyze', 'companies:update', 'permissions:manage'))
);

CREATE TABLE public.membership_permission_versions (
    membership_id integer PRIMARY KEY REFERENCES public.company_memberships(id) ON DELETE RESTRICT,
    version bigint NOT NULL DEFAULT 0 CHECK (version >= 0)
);
-- Metadata initialization only; existing grants are never inserted or changed.
INSERT INTO public.membership_permission_versions(membership_id, version)
    SELECT id, 0 FROM public.company_memberships;

CREATE TABLE public.permission_change_audit (
    id uuid PRIMARY KEY,
    company_id integer NOT NULL REFERENCES public.companies(id) ON DELETE RESTRICT,
    actor_user_id integer NOT NULL REFERENCES public.local_users(id) ON DELETE RESTRICT,
    target_user_id integer NOT NULL REFERENCES public.local_users(id) ON DELETE RESTRICT,
    membership_id integer NOT NULL REFERENCES public.company_memberships(id) ON DELETE RESTRICT,
    policy_version text NOT NULL CHECK (policy_version = 'professional-permission-delegation-v1'),
    previous_version bigint NOT NULL CHECK (previous_version >= 0),
    next_version bigint NOT NULL CHECK (next_version > previous_version),
    added text[] NOT NULL,
    removed text[] NOT NULL,
    reason varchar(500) NOT NULL CHECK (length(trim(reason)) BETWEEN 8 AND 500),
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    revoked_sessions integer NOT NULL CHECK (revoked_sessions >= 0),
    CHECK (actor_user_id <> target_user_id),
    CHECK (cardinality(added) + cardinality(removed) > 0 AND NOT (added && removed)),
    CHECK (array_position(added, NULL) IS NULL AND array_position(removed, NULL) IS NULL),
    CHECK (added <@ ARRAY['companies:read','companies:update','assets:read','measurements:read',
                         'predictions:read','predictions:analyze','maintenance:write']::text[]),
    CHECK (removed <@ ARRAY['companies:read','companies:update','assets:read','measurements:read',
                           'predictions:read','predictions:analyze','maintenance:write']::text[]),
    UNIQUE (membership_id, next_version)
);
CREATE INDEX ix_permission_change_audit_company_time
    ON public.permission_change_audit(company_id, occurred_at, id);

-- No SECURITY DEFINER, arbitrary SQL, or app privilege escalation here.
-- Future writers must lock users in sorted order BEFORE session/membership/grant
-- locks. Parent locks serialize empty grant sets and concurrent first versions.
CREATE FUNCTION public.rbac042_bump_permission_version() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, pg_temp AS $bump$
DECLARE target integer;
BEGIN
    IF TG_TABLE_NAME = 'company_memberships' THEN
        IF NEW.role IS NOT DISTINCT FROM OLD.role AND NEW.state IS NOT DISTINCT FROM OLD.state THEN
            RETURN NEW;
        END IF;
        target := NEW.id;
    ELSE
        IF TG_OP = 'UPDATE' THEN
            IF NEW.membership_id <> OLD.membership_id THEN
                RAISE EXCEPTION 'RBAC042_MEMBERSHIP_IMMUTABLE';
            END IF;
            IF ROW(NEW.membership_id, NEW.permission, NEW.role)
               IS NOT DISTINCT FROM ROW(OLD.membership_id, OLD.permission, OLD.role) THEN
                RETURN NEW;
            END IF;
        END IF;
        IF TG_OP = 'DELETE' THEN target := OLD.membership_id;
        ELSE target := NEW.membership_id; END IF;
    END IF;
    PERFORM id FROM public.company_memberships WHERE id = target FOR UPDATE;
    INSERT INTO public.membership_permission_versions(membership_id, version) VALUES(target, 1)
        ON CONFLICT (membership_id) DO UPDATE
        SET version = public.membership_permission_versions.version + 1;
    IF TG_OP = 'DELETE' THEN RETURN OLD; ELSE RETURN NEW; END IF;
END;
$bump$;
REVOKE ALL ON FUNCTION public.rbac042_bump_permission_version() FROM PUBLIC;
CREATE TRIGGER rbac042_grant_version AFTER INSERT OR UPDATE OR DELETE
    ON public.membership_permissions FOR EACH ROW
    EXECUTE FUNCTION public.rbac042_bump_permission_version();
CREATE TRIGGER rbac042_membership_version AFTER UPDATE OF role, state
    ON public.company_memberships FOR EACH ROW
    EXECUTE FUNCTION public.rbac042_bump_permission_version();

-- Fail closed: this review installs NO application write authority.
REVOKE ALL ON public.membership_permission_versions, public.permission_change_audit FROM PUBLIC, ui47_app;

-- Next qualified contract, NOT delivered/activated by this review:
-- * keep ui47_app's existing membership_permissions rights unchanged;
-- * SELECT specific revision/audit columns only if a scoped API needs them;
-- * EXECUTE one reviewed bounded mutation function, not table-wide INSERT/DELETE;
-- * owner-controlled audit: no app UPDATE/DELETE/TRUNCATE or sequence access;
-- * the bounded writer must verify the persisted actor session, company,
--   administrative authority, target ceiling, delta and expected version;
-- * same transaction: grants -> audit -> ALL target-user sessions revoked -> commit.
-- No arbitrary actor id is accepted as proof of authority, even by that function.
-- Reuse clock/session invariants and acquire target user/session locks before
-- sampling clock_timestamp(). revoked_at must be >= every last_activity_at.
-- Do NOT call revoke_for_user(): it owns a separate transaction.
-- Only after commit may a success DTO be delivered; uncertain commit -> no retry.
-- Requalify AUTH-MVP and RBAC-03 exact revision/ACL guards before any activation.
-- Existing invitation guards must never be disabled or replaced by a true callback.
ROLLBACK;
