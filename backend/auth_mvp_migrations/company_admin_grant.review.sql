-- AUTH-PERM-02: separate administrative permission/session approval required.
-- Review only. Verify company id=2 and the account before replacing ROLLBACK.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL search_path TO pg_catalog,public;
DO $auth_perm_post$
DECLARE actual_check text; check_matches boolean;
BEGIN
    IF (SELECT array_agg(version_num::text) FROM public.alembic_version)
        IS DISTINCT FROM ARRAY['perm_0001_companies_update']::text[] THEN
      RAISE EXCEPTION 'AUTH_PERM_TARGET_REVISION_MISMATCH'; END IF;
    
    SELECT pg_catalog.pg_get_expr(c.conbin,c.conrelid,false) INTO actual_check
      FROM pg_catalog.pg_constraint c
      WHERE c.conrelid='public.membership_permissions'::regclass
        AND c.conname='ck_membership_permissions_role_cap' AND c.contype='c'
        AND c.convalidated AND NOT c.connoinherit;
    IF actual_check IS NULL THEN RAISE EXCEPTION 'AUTH_PERM_CHECK_MISSING'; END IF;
    EXECUTE 'SELECT bool_and((' || actual_check || ') IS NOT DISTINCT FROM (' ||
      '(role IN (''reader'', ''technician'', ''company_admin'') AND permission IN (''companies:read'', ''assets:read'', ''measurements:read'', ''predictions:read'')) OR (role IN (''technician'', ''company_admin'') AND permission = ''maintenance:write'') OR (role = ''company_admin'' AND permission IN (''memberships:manage'', ''predictions:analyze'', ''companies:update''))' || ')) FROM
      (VALUES (''reader''),(''technician''),(''company_admin''),(''platform_admin''),(''''),(NULL)) r(role)
      CROSS JOIN (VALUES (''companies:read''),(''companies:update''),(''companies:create''),
      (''assets:read''),(''measurements:read''),(''predictions:read''),(''predictions:analyze''),
      (''maintenance:write''),(''memberships:manage''),(''unknown:permission''),(''''),(NULL)) p(permission)'
      INTO check_matches;
    IF check_matches IS DISTINCT FROM true THEN RAISE EXCEPTION 'AUTH_PERM_CHECK_MISMATCH'; END IF;

    
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname='ui47_app'
        AND rolcanlogin AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))
      OR EXISTS (SELECT 1 FROM pg_catalog.pg_auth_members WHERE member='ui47_app'::regrole)
      OR NOT EXISTS (SELECT 1 FROM pg_catalog.pg_class WHERE oid='public.companies'::regclass
          AND relkind='r' AND relowner='ui47_migrator'::regrole AND NOT relrowsecurity AND NOT relforcerowsecurity)
      THEN RAISE EXCEPTION 'AUTH_PERM_ROLE_OR_OWNER_MISMATCH'; END IF;
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_attribute a
        WHERE a.attrelid='public.companies'::regclass AND a.attnum>0 AND NOT a.attisdropped
          AND (has_column_privilege('ui47_app','public.companies',a.attname,'UPDATE')
               AND a.attname NOT IN ('name','code','description','updated_at')
            OR has_column_privilege('ui47_app','public.companies',a.attname,'UPDATE WITH GRANT OPTION')
            OR has_column_privilege('ui47_app','public.companies',a.attname,'SELECT WITH GRANT OPTION')))
      THEN RAISE EXCEPTION 'AUTH_PERM_EXISTING_ACL_TOO_WIDE_SEPARATE_APPROVAL_REQUIRED'; END IF;
    IF NOT has_schema_privilege('ui47_app','public','USAGE') THEN
      RAISE EXCEPTION 'AUTH_PERM_SCHEMA_USAGE_REQUIRED'; END IF;

        IF NOT has_column_privilege('ui47_app','public.companies','id','SELECT') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','name','SELECT') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','code','SELECT') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','description','SELECT') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','created_at','SELECT') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','updated_at','SELECT') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','name','UPDATE') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','code','UPDATE') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','description','UPDATE') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','updated_at','UPDATE') THEN
      RAISE EXCEPTION 'AUTH_PERM_REQUIRED_ACL_MISSING'; END IF;
END
$auth_perm_post$;
DO $company_admin_grant$
DECLARE target_user integer; locked_user integer; member integer; account_state text;
        revoke_time timestamptz;
BEGIN
    IF current_user <> 'ui47_migrator' OR current_database() <> 'industrial_predict_dev' THEN
      RAISE EXCEPTION 'AUTH_PERM_ADMIN_IDENTITY_MISMATCH'; END IF;
    SELECT user_id INTO STRICT target_user FROM public.local_credentials
      WHERE email='admin@entreprise2.com';
    SELECT id,state INTO STRICT locked_user,account_state FROM public.local_users
      WHERE id=target_user FOR UPDATE;
    IF account_state <> 'active' THEN RAISE EXCEPTION 'AUTH_PERM_ADMIN_INACTIVE'; END IF;
    PERFORM e.id FROM public.external_identities e JOIN public.local_credentials c
      ON c.external_identity_id=e.id AND c.user_id=e.user_id
      WHERE c.user_id=locked_user AND c.email='admin@entreprise2.com'
        AND e.issuer='urn:industrial-predict:local-password:v1' AND e.subject=c.credential_id::text
      FOR SHARE OF e,c;
    IF NOT FOUND THEN RAISE EXCEPTION 'AUTH_PERM_ADMIN_LINK_MISMATCH'; END IF;
    SELECT id INTO STRICT member FROM public.company_memberships
      WHERE user_id=locked_user AND company_id=2 AND state='active' AND role='company_admin'
      FOR UPDATE;
    PERFORM membership_id FROM public.membership_permissions
      WHERE membership_id=member ORDER BY permission FOR UPDATE;
    IF EXISTS (SELECT 1 FROM public.membership_permissions
        WHERE membership_id=member AND permission='companies:update') THEN
      RAISE EXCEPTION 'AUTH_PERM_ALREADY_GRANTED_REVIEW_REQUIRED'; END IF;
    INSERT INTO public.membership_permissions(membership_id,permission,role)
      VALUES (member,'companies:update','company_admin');
    -- Existing administrative contract: invalidate this user's sessions atomically.
    PERFORM secret_digest FROM public.application_sessions WHERE user_id=locked_user
      AND revoked_at IS NULL ORDER BY secret_digest FOR UPDATE;
    revoke_time := clock_timestamp();
    IF EXISTS (SELECT 1 FROM public.application_sessions WHERE user_id=locked_user
        AND revoked_at IS NULL AND last_activity_at>revoke_time) THEN
      RAISE EXCEPTION 'AUTH_PERM_SESSION_CLOCK_MISMATCH'; END IF;
    UPDATE public.application_sessions SET revoked_at=revoke_time
      WHERE user_id=locked_user AND revoked_at IS NULL;
    IF (SELECT count(*) FROM public.membership_permissions WHERE membership_id=member
          AND permission='companies:update' AND role='company_admin') <> 1
      OR EXISTS (SELECT 1 FROM public.application_sessions
          WHERE user_id=locked_user AND revoked_at IS NULL) THEN
      RAISE EXCEPTION 'AUTH_PERM_ADMIN_POSTCONDITION_FAILED'; END IF;
END
$company_admin_grant$;
ROLLBACK;
