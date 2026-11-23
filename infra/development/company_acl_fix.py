"""Offline ACL review preparation, not a launcher or an SQL executor."""
from hashlib import sha256
from pathlib import Path

from manage import COMPANY_COLUMNS, COMPANY_UPDATE_COLUMNS, REPO


def literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def acl_snapshot_sql():
    # Snapshot EVERY other ACL entry, including other roles' UPDATE privileges.
    return """SELECT COALESCE(jsonb_agg(to_jsonb(q) ORDER BY scope,column_name,grantee,grantor,privilege_type,is_grantable),'[]'::jsonb)
      FROM (
        SELECT 'table' AS scope,'' AS column_name,x.* FROM pg_catalog.pg_class c
          CROSS JOIN LATERAL aclexplode(c.relacl) x WHERE c.oid='public.companies'::regclass
        UNION ALL
        SELECT 'column',a.attname::text,x.* FROM pg_catalog.pg_attribute a
          CROSS JOIN LATERAL aclexplode(a.attacl) x WHERE a.attrelid='public.companies'::regclass
            AND a.attnum>0 AND NOT a.attisdropped
      ) q WHERE NOT (grantee='ui47_app'::regrole AND privilege_type='UPDATE')"""


def review_sql(destination):
    # Supplied from the existing pinned policy; never open its private profile.
    d = destination
    update_names = ','.join(literal(c) for c in COMPANY_UPDATE_COLUMNS)
    all_names = ','.join(literal(c) for c in sorted(COMPANY_COLUMNS))
    sql = f"""-- AUTH-PERM-02-ACL-FIX -- REVIEW ONLY, never a migration or permission grant.
-- Persistent execution requires a separate human approval of this exact plan/hash.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL search_path TO pg_catalog,public;
DO $company_acl_fix$
DECLARE before_other_acl jsonb; after_other_acl jsonb; flags record; column_right record;
BEGIN
    IF current_user <> 'ui47_migrator'
      OR current_database() <> {literal(d['database'])}
      OR (SELECT oid FROM pg_catalog.pg_database WHERE datname=current_database()) <> {int(d['database_oid'])}
      OR current_setting('app.development_instance_id',true) IS DISTINCT FROM {literal(d['instance_id'])}
      OR current_setting('cluster_name') <> 'industrial-predict-development'
      OR current_setting('server_version') NOT LIKE '17.10%'
      OR (SELECT system_identifier::text FROM pg_catalog.pg_control_system()) <> {literal(d['cluster_identifier'])}
      OR (SELECT ssl FROM pg_catalog.pg_stat_ssl WHERE pid=pg_backend_pid()) IS DISTINCT FROM true
      OR (SELECT array_agg(version_num::text) FROM public.alembic_version)
          IS DISTINCT FROM ARRAY['mvp_0001_local_auth']::text[] THEN
      RAISE EXCEPTION 'COMPANY_ACL_DEV_IDENTITY_OR_REVISION_MISMATCH'; END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname=current_user
        AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))
      OR NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname='ui47_app' AND rolcanlogin
        AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))
      OR EXISTS (SELECT 1 FROM pg_catalog.pg_auth_members WHERE member='ui47_app'::regrole)
      OR NOT EXISTS (SELECT 1 FROM pg_catalog.pg_class WHERE oid='public.companies'::regclass
        AND relkind='r' AND relowner='ui47_migrator'::regrole AND NOT relrowsecurity AND NOT relforcerowsecurity)
      OR (SELECT nspowner FROM pg_catalog.pg_namespace WHERE nspname='public') <> 'ui47_migrator'::regrole THEN
      RAISE EXCEPTION 'COMPANY_ACL_ROLE_OR_OWNER_MISMATCH'; END IF;
    -- Bounded table lock: concurrent reads/writes may wait; no business row is changed.
    LOCK TABLE public.companies IN ACCESS EXCLUSIVE MODE;
    IF (SELECT array_agg(attname::text ORDER BY attname) FROM pg_catalog.pg_attribute
          WHERE attrelid='public.companies'::regclass AND attnum>0 AND NOT attisdropped)
        IS DISTINCT FROM ARRAY[{all_names}]::text[] THEN
      RAISE EXCEPTION 'COMPANY_ACL_COLUMNS_MISMATCH'; END IF;
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_attribute WHERE attrelid='public.companies'::regclass
        AND attnum>0 AND NOT attisdropped AND attacl IS NOT NULL)
      OR EXISTS (SELECT 1 FROM pg_catalog.pg_class c CROSS JOIN LATERAL aclexplode(c.relacl) x
        WHERE c.oid='public.companies'::regclass AND x.grantee=0)
      OR (SELECT count(*) FROM pg_catalog.pg_class c CROSS JOIN LATERAL aclexplode(c.relacl) x
          WHERE c.oid='public.companies'::regclass AND x.grantee='ui47_app'::regrole) <> 4
      OR (SELECT count(*) FROM pg_catalog.pg_class c CROSS JOIN LATERAL aclexplode(c.relacl) x
          WHERE c.oid='public.companies'::regclass AND x.grantee='ui47_app'::regrole
            AND x.grantor='ui47_migrator'::regrole AND NOT x.is_grantable
            AND x.privilege_type IN ('SELECT','INSERT','UPDATE','DELETE')) <> 4 THEN
      RAISE EXCEPTION 'COMPANY_ACL_BASELINE_CHANGED_REVIEW_REQUIRED'; END IF;
    FOR flags IN SELECT p,
        has_table_privilege('ui47_app','public.companies',p) AS allowed,
        has_table_privilege('ui47_app','public.companies',p||' WITH GRANT OPTION') AS delegated
        FROM (VALUES ('SELECT'),('INSERT'),('UPDATE'),('DELETE'),('TRUNCATE'),('REFERENCES'),('TRIGGER'),('MAINTAIN')) v(p)
    LOOP
      IF flags.allowed IS DISTINCT FROM (flags.p IN ('SELECT','INSERT','UPDATE','DELETE'))
        OR flags.delegated THEN RAISE EXCEPTION 'COMPANY_ACL_EFFECTIVE_BASELINE_MISMATCH'; END IF;
    END LOOP;
    SELECT snapshot INTO before_other_acl FROM ({acl_snapshot_sql()}) saved(snapshot);

    REVOKE UPDATE ON TABLE public.companies FROM ui47_app;
    GRANT UPDATE (name, code, description, updated_at) ON TABLE public.companies TO ui47_app;

    SELECT snapshot INTO after_other_acl FROM ({acl_snapshot_sql()}) saved(snapshot);
    IF before_other_acl IS DISTINCT FROM after_other_acl THEN
      RAISE EXCEPTION 'COMPANY_ACL_OTHER_PRIVILEGES_CHANGED'; END IF;
    IF has_table_privilege('ui47_app','public.companies','UPDATE') THEN
      RAISE EXCEPTION 'COMPANY_ACL_TABLE_UPDATE_REMAINS'; END IF;
    FOR column_right IN SELECT a.attname,
        has_column_privilege('ui47_app',a.attrelid,a.attnum,'UPDATE') AS allowed,
        has_column_privilege('ui47_app',a.attrelid,a.attnum,'UPDATE WITH GRANT OPTION') AS delegated,
        has_column_privilege('ui47_app',a.attrelid,a.attnum,'SELECT') AS readable,
        has_column_privilege('ui47_app',a.attrelid,a.attnum,'SELECT WITH GRANT OPTION') AS delegate_read
        FROM pg_catalog.pg_attribute a WHERE a.attrelid='public.companies'::regclass
          AND a.attnum>0 AND NOT a.attisdropped
    LOOP
      IF column_right.allowed IS DISTINCT FROM (column_right.attname IN ({update_names}))
        OR column_right.delegated OR NOT column_right.readable OR column_right.delegate_read THEN
        RAISE EXCEPTION 'COMPANY_ACL_COLUMN_POSTCONDITION_FAILED'; END IF;
    END LOOP;
    FOR flags IN SELECT p,has_table_privilege('ui47_app','public.companies',p) AS allowed,
        has_table_privilege('ui47_app','public.companies',p||' WITH GRANT OPTION') AS delegated
        FROM (VALUES ('SELECT'),('INSERT'),('DELETE')) v(p)
    LOOP
      IF NOT flags.allowed OR flags.delegated THEN
        RAISE EXCEPTION 'COMPANY_ACL_SELECT_INSERT_DELETE_CHANGED'; END IF;
    END LOOP;
END
$company_acl_fix$;
ROLLBACK;
"""
    return '\n'.join(line.rstrip() for line in sql.splitlines()) + '\n'


def write_review(destination):
    """Write offline review bytes only. No apply or connection facility exists."""
    target = REPO / 'backend/auth_mvp_migrations/companies_acl_fix.review.sql'
    payload = review_sql(destination).encode('utf-8')
    target.write_bytes(payload)
    target.with_suffix('.sql.sha256').write_bytes((sha256(payload).hexdigest() + '  ' + target.name + '\n').encode('ascii'))
