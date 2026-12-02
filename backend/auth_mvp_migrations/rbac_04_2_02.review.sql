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
       OR current_database() IS DISTINCT FROM current_setting('rbac042.approved_database', true)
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

LOCK TABLE public.company_memberships, public.membership_permissions IN SHARE ROW EXCLUSIVE MODE;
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


ALTER TABLE public.membership_permissions ENABLE ALWAYS TRIGGER rbac042_grant_version;
ALTER TABLE public.company_memberships ENABLE ALWAYS TRIGGER rbac042_membership_version;
-- RBAC-04.2 bounded writer. Loaded only by the explicitly guarded migration.
CREATE FUNCTION public.rbac042_change_permissions_v1(
    p_reference text, p_company integer, p_target integer, p_version bigint,
    p_add text[], p_remove text[], p_reason text, p_audit uuid)
RETURNS TABLE(next_version bigint, audit_event_id uuid, revoked_sessions integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $writer$
DECLARE actor integer; actor_member integer; target_member integer; target_role text;
        stored public.application_sessions%ROWTYPE; current_version bigint; sampled timestamptz;
        v_added text[]; v_removed text[]; new_version bigint; affected integer; session_count integer; lock_target boolean;
        delegated constant text[] := ARRAY['companies:read','companies:update','assets:read','measurements:read',
            'predictions:read','predictions:analyze','maintenance:write'];
BEGIN
    IF p_reference IS NULL OR p_reference !~ '^[0-9a-f]{64}$' OR p_company IS NULL OR p_company <= 0
       OR p_target IS NULL OR p_target <= 0 OR p_version IS NULL OR p_version < 0 OR p_audit IS NULL
       OR p_add IS NULL OR p_remove IS NULL OR cardinality(p_add) + cardinality(p_remove) NOT BETWEEN 1 AND 14
       OR array_position(p_add,NULL) IS NOT NULL OR array_position(p_remove,NULL) IS NOT NULL
       OR NOT (p_add <@ delegated AND p_remove <@ delegated) OR p_add && p_remove
       OR cardinality(p_add) <> (SELECT count(DISTINCT x) FROM unnest(p_add) x)
       OR cardinality(p_remove) <> (SELECT count(DISTINCT x) FROM unnest(p_remove) x)
       OR p_reason IS NULL OR length(p_reason) NOT BETWEEN 8 AND 500 OR p_reason <> btrim(p_reason)
       OR p_reason ~ '[[:cntrl:]]' THEN
        RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='RBAC042_INVALID_REQUEST';
    END IF;
    SELECT user_id INTO actor FROM public.application_sessions WHERE secret_digest=p_reference;
    IF actor IS NULL THEN RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED'; END IF;
    -- Hints only choose lock candidates; all authority/session checks below
    -- remain mandatory after locking. Never lock an arbitrary foreign user.
    SELECT EXISTS (SELECT 1 FROM public.company_memberships a JOIN public.company_memberships t
        ON t.company_id=a.company_id
        WHERE a.user_id=actor AND a.company_id=p_company AND a.state='active' AND a.role='company_admin'
          AND t.user_id=p_target
          AND EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=a.id AND permission='memberships:manage')
          AND EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=a.id AND permission='permissions:manage')) INTO lock_target;
    -- Same ordering as the Python writer and the session store: users first.
    PERFORM id FROM public.local_users WHERE id=actor OR lock_target AND id=p_target ORDER BY id FOR UPDATE;
    SELECT * INTO stored FROM public.application_sessions WHERE secret_digest=p_reference FOR UPDATE;
    sampled := clock_timestamp();
    IF NOT FOUND OR stored.user_id <> actor OR stored.revoked_at IS NOT NULL OR stored.replaced_by IS NOT NULL
       OR stored.contract_version <> 'b2b-session-v1' OR sampled < stored.last_activity_at
       OR sampled >= stored.absolute_expires_at
       OR sampled >= stored.last_activity_at + stored.idle_timeout_seconds * interval '1 second'
       OR NOT EXISTS (SELECT 1 FROM public.local_users WHERE id=actor AND state='active') THEN
        RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED';
    END IF;
    PERFORM e.id FROM public.external_identities e JOIN public.local_credentials c
        ON c.external_identity_id=e.id AND c.user_id=e.user_id
        WHERE e.id=stored.external_identity_id AND e.user_id=actor
          AND e.issuer='urn:industrial-predict:local-password:v1' AND e.subject=c.credential_id::text
        FOR SHARE OF e,c;
    IF NOT FOUND THEN RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED'; END IF;
    SELECT id INTO actor_member FROM public.company_memberships
        WHERE user_id=actor AND company_id=p_company AND state='active' AND role='company_admin' FOR UPDATE;
    IF actor_member IS NULL OR NOT EXISTS (SELECT 1 FROM public.membership_permissions
        WHERE membership_id=actor_member AND permission='memberships:manage' AND role='company_admin')
       OR NOT EXISTS (SELECT 1 FROM public.membership_permissions
        WHERE membership_id=actor_member AND permission='permissions:manage' AND role='company_admin') THEN
        RAISE EXCEPTION 'RBAC042_FORBIDDEN';
    END IF;
    IF actor=p_target THEN RAISE EXCEPTION 'RBAC042_FORBIDDEN'; END IF;
    IF NOT lock_target THEN RAISE EXCEPTION 'RBAC042_TARGET_UNAVAILABLE'; END IF;
    SELECT id,role INTO target_member,target_role FROM public.company_memberships
        WHERE user_id=p_target AND company_id=p_company FOR UPDATE;
    IF target_member IS NULL THEN RAISE EXCEPTION 'RBAC042_TARGET_UNAVAILABLE'; END IF;
    IF NOT EXISTS (SELECT 1 FROM public.local_users WHERE id=p_target AND state='active')
       OR NOT EXISTS (SELECT 1 FROM public.company_memberships WHERE id=target_member AND state='active') THEN
        RAISE EXCEPTION 'RBAC042_TARGET_INACTIVE';
    END IF;
    IF EXISTS (SELECT 1 FROM unnest(p_add || p_remove) AS rights(permission)
        WHERE NOT EXISTS (SELECT 1 FROM public.membership_permissions
            WHERE membership_id=actor_member AND permission=rights.permission AND role='company_admin')
          OR NOT (permission IN ('companies:read','assets:read','measurements:read','predictions:read')
              OR target_role IN ('technician','company_admin') AND permission='maintenance:write'
              OR target_role='company_admin' AND permission IN ('companies:update','predictions:analyze'))) THEN
        RAISE EXCEPTION 'RBAC042_FORBIDDEN';
    END IF;
    SELECT version INTO current_version FROM public.membership_permission_versions
        WHERE membership_id=target_member FOR UPDATE;
    current_version := coalesce(current_version,0);
    IF current_version<>p_version THEN RAISE EXCEPTION 'RBAC042_VERSION_CONFLICT'; END IF;
    SELECT coalesce(array_agg(x ORDER BY x),ARRAY[]::text[]) INTO v_added FROM unnest(p_add) x
        WHERE NOT EXISTS (SELECT 1 FROM public.membership_permissions WHERE membership_id=target_member AND permission=x);
    SELECT coalesce(array_agg(x ORDER BY x),ARRAY[]::text[]) INTO v_removed FROM unnest(p_remove) x
        WHERE EXISTS (SELECT 1 FROM public.membership_permissions WHERE membership_id=target_member AND permission=x);
    IF cardinality(v_added)+cardinality(v_removed)=0 THEN
        RETURN QUERY SELECT current_version,NULL::uuid,0; RETURN;
    END IF;
    DELETE FROM public.membership_permissions WHERE membership_id=target_member AND permission=ANY(v_removed);
    INSERT INTO public.membership_permissions(membership_id,permission,role)
        SELECT target_member,x,target_role FROM unnest(v_added) x;
    -- Triggers increment the version for every effective mutation, never a no-op.
    SELECT version INTO new_version FROM public.membership_permission_versions WHERE membership_id=target_member;
    IF new_version IS NULL OR new_version<=current_version THEN RAISE EXCEPTION 'RBAC042_VERSION_UNAVAILABLE'; END IF;
    PERFORM secret_digest FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL
        ORDER BY secret_digest FOR UPDATE;
    sampled := clock_timestamp();
    IF EXISTS (SELECT 1 FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL
               AND last_activity_at>sampled) THEN RAISE EXCEPTION 'RBAC042_SESSION_CLOCK_MISMATCH'; END IF;
    SELECT count(*) INTO session_count FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL;
    INSERT INTO public.permission_change_audit(id,company_id,actor_user_id,target_user_id,membership_id,
        policy_version,previous_version,next_version,added,removed,reason,occurred_at,revoked_sessions)
        VALUES(p_audit,p_company,actor,p_target,target_member,'professional-permission-delegation-v1',
               current_version,new_version,v_added,v_removed,p_reason,sampled,session_count);
    UPDATE public.application_sessions SET revoked_at=sampled WHERE user_id=p_target AND revoked_at IS NULL;
    GET DIAGNOSTICS affected = ROW_COUNT;
    IF affected<>session_count THEN RAISE EXCEPTION 'RBAC042_REVOCATION_MISMATCH'; END IF;
    -- Recheck actor expiry after all waits, before returning to outer commit.
    sampled := clock_timestamp();
    IF sampled>=stored.absolute_expires_at
       OR sampled>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second' THEN
        RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED';
    END IF;
    RETURN QUERY SELECT new_version,p_audit,affected;
END;
$writer$;
REVOKE ALL ON FUNCTION public.rbac042_change_permissions_v1(text,integer,integer,bigint,text[],text[],text,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.rbac042_change_permissions_v1(text,integer,integer,bigint,text[],text[],text,uuid) TO ui47_app;
-- Only read revision metadata. No permission INSERT/DELETE or audit UPDATE/DELETE grants.
GRANT SELECT(membership_id,version) ON public.membership_permission_versions TO ui47_app;

ROLLBACK;
