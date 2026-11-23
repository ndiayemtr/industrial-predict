BEGIN;

-- Running upgrade mvp_0001_local_auth -> perm_0001_companies_update

SET LOCAL lock_timeout = '5s';

SET LOCAL statement_timeout = '30s';

SET LOCAL search_path TO pg_catalog,public;

DO $auth_perm$
DECLARE actual_check text; check_matches boolean;
BEGIN
    IF current_user <> 'ui47_migrator' OR current_database() <> 'industrial_predict_dev'
       OR (SELECT array_agg(version_num::text) FROM public.alembic_version)
           IS DISTINCT FROM ARRAY['mvp_0001_local_auth']::text[]
       THEN RAISE EXCEPTION 'AUTH_PERM_SOURCE_IDENTITY_OR_REVISION_MISMATCH'; END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_class WHERE oid='public.membership_permissions'::regclass
        AND relkind='r' AND relowner='ui47_migrator'::regrole) THEN
      RAISE EXCEPTION 'AUTH_PERM_PERMISSION_OWNER_MISMATCH'; END IF;

    SELECT pg_catalog.pg_get_expr(c.conbin,c.conrelid,false) INTO actual_check
      FROM pg_catalog.pg_constraint c
      WHERE c.conrelid='public.membership_permissions'::regclass
        AND c.conname='ck_membership_permissions_role_cap' AND c.contype='c'
        AND c.convalidated AND NOT c.connoinherit;
    IF actual_check IS NULL THEN RAISE EXCEPTION 'AUTH_PERM_CHECK_MISSING'; END IF;
    EXECUTE 'SELECT bool_and((' || actual_check || ') IS NOT DISTINCT FROM (' ||
      '(role IN (''reader'', ''technician'', ''company_admin'') AND permission IN (''companies:read'', ''assets:read'', ''measurements:read'', ''predictions:read'')) OR (role IN (''technician'', ''company_admin'') AND permission = ''maintenance:write'') OR (role = ''company_admin'' AND permission IN (''memberships:manage'', ''predictions:analyze''))' || ')) FROM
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

END
$auth_perm$;

ALTER TABLE public.membership_permissions DROP CONSTRAINT ck_membership_permissions_role_cap;

ALTER TABLE public.membership_permissions ADD CONSTRAINT ck_membership_permissions_role_cap CHECK ((role IN ('reader', 'technician', 'company_admin') AND permission IN ('companies:read', 'assets:read', 'measurements:read', 'predictions:read')) OR (role IN ('technician', 'company_admin') AND permission = 'maintenance:write') OR (role = 'company_admin' AND permission IN ('memberships:manage', 'predictions:analyze', 'companies:update')));

DO $auth_perm_grants$
BEGIN
    IF NOT has_column_privilege('ui47_app','public.companies','id','SELECT') THEN
      GRANT SELECT (id) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','name','SELECT') THEN
      GRANT SELECT (name) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','code','SELECT') THEN
      GRANT SELECT (code) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','description','SELECT') THEN
      GRANT SELECT (description) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','created_at','SELECT') THEN
      GRANT SELECT (created_at) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','updated_at','SELECT') THEN
      GRANT SELECT (updated_at) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','name','UPDATE') THEN
      GRANT UPDATE (name) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','code','UPDATE') THEN
      GRANT UPDATE (code) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','description','UPDATE') THEN
      GRANT UPDATE (description) ON TABLE public.companies TO ui47_app;
    END IF;
    IF NOT has_column_privilege('ui47_app','public.companies','updated_at','UPDATE') THEN
      GRANT UPDATE (updated_at) ON TABLE public.companies TO ui47_app;
    END IF;
END
$auth_perm_grants$;

UPDATE public.alembic_version SET version_num='perm_0001_companies_update' WHERE public.alembic_version.version_num = 'mvp_0001_local_auth';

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

ROLLBACK;
