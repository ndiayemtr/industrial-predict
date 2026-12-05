"""Read-only qualification of the separately installed platform extension."""
from pathlib import Path
from sqlalchemy import text,inspect

def qualify(c):
    if c.dialect.name!='postgresql':raise ValueError('PLATFORM_POSTGRES_REQUIRED')
    if c.execute(text('SELECT version_num FROM public.alembic_version')).scalar_one()!='rbac_042_permissions':raise ValueError('PLATFORM_RBAC_BASE_REQUIRED')
    if c.execute(text('SELECT version_num FROM public.platform_alembic_version')).scalar_one()!='admin_0001':raise ValueError('PLATFORM_SCHEMA_REQUIRED')
    from app.models.platform_admin import PlatformAdministrator,PlatformEntitlement,PlatformSession,PlatformAudit
    inspector=inspect(c)
    for model in (PlatformAdministrator,PlatformEntitlement,PlatformSession,PlatformAudit):
        expected=model.__table__;actual=inspector.get_columns(expected.name,schema='public')
        if [(x['name'],x['nullable'],str(x['type'].compile(dialect=c.dialect))) for x in actual]!=[(x.name,x.nullable,str(x.type.compile(dialect=c.dialect))) for x in expected.columns]:raise ValueError('PLATFORM_COLUMNS_MISMATCH')
        if inspector.get_pk_constraint(expected.name,schema='public')['constrained_columns']!=[x.name for x in expected.primary_key.columns]:raise ValueError('PLATFORM_PRIMARY_KEY_MISMATCH')
        if len(inspector.get_foreign_keys(expected.name,schema='public'))!=len(expected.foreign_key_constraints):raise ValueError('PLATFORM_FOREIGN_KEY_MISMATCH')
    for name in ('platform_administrators','platform_entitlements','platform_sessions','platform_admin_audit','platform_alembic_version'):
        if c.execute(text("SELECT relowner='ui47_migrator'::regrole FROM pg_class WHERE oid=to_regclass(:name)"),{'name':'public.'+name}).scalar_one() is not True:raise ValueError('PLATFORM_OWNER_REQUIRED')
        for privilege in ('SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'):
            expected=(privilege=='SELECT' and name!='platform_admin_audit') or (privilege=='INSERT' and name=='platform_sessions')
            actual=c.execute(text("SELECT has_table_privilege('ui47_app',:name,:privilege)"),dict(name='public.'+name,privilege=privilege)).scalar_one()
            if actual is not expected:raise ValueError('PLATFORM_PRIVILEGE_MISMATCH')
        for column in inspector.get_columns(name,schema='public'):
            for privilege in ('SELECT','INSERT','UPDATE','REFERENCES'):
                wanted=(privilege=='SELECT' and name!='platform_admin_audit') or (privilege=='INSERT' and name=='platform_sessions')
                if c.execute(text("SELECT has_column_privilege('ui47_app',:name,:column,:privilege)"),dict(name='public.'+name,column=column['name'],privilege=privilege)).scalar_one() is not wanted:raise ValueError('PLATFORM_COLUMN_PRIVILEGE_MISMATCH')
        if c.execute(text("""SELECT EXISTS(SELECT 1 FROM pg_class t,
            LATERAL aclexplode(coalesce(t.relacl,acldefault('r',t.relowner))) a
            WHERE t.oid=to_regclass(:name) AND (a.grantee=0 OR
              a.grantee='ui47_app'::regrole AND a.is_grantable))"""),dict(name='public.'+name)).scalar_one() is not False:raise ValueError('PLATFORM_TABLE_ACL_MISMATCH')
    sql=(Path(__file__).resolve().parents[1]/'admin_migrations/writer.sql').read_text(encoding='utf-8')
    for signature,tag in (
        ('public.admin01_change_permissions(text,integer,integer,integer,bigint,text[],text[],text,text)','$body$'),
        ('public.admin01_lock_authority(integer)','$locks$'),
    ):
        definition=c.execute(text("SELECT prosrc,prosecdef,proowner='ui47_migrator'::regrole AS owned,proconfig FROM pg_proc WHERE oid=to_regprocedure(:signature)"),{'signature':signature}).mappings().one()
        if (definition['prosrc'].strip()!=sql.split(tag)[1].strip() or not definition['prosecdef'] or not definition['owned']
            or definition['proconfig']!=['search_path=pg_catalog']):raise ValueError('PLATFORM_WRITER_MISMATCH')
        if c.execute(text("SELECT has_function_privilege('ui47_app',:signature,'EXECUTE')"),{'signature':signature}).scalar_one() is not True:raise ValueError('PLATFORM_EXECUTE_REQUIRED')
        if c.execute(text("""SELECT EXISTS(SELECT 1 FROM pg_proc p,
            LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) x
            WHERE p.oid=to_regprocedure(:signature) AND (x.grantee=0 OR
              x.grantee='ui47_app'::regrole AND x.is_grantable))"""),{'signature':signature}).scalar_one() is not False:raise ValueError('PLATFORM_FUNCTION_ACL_MISMATCH')
    if c.execute(text("SELECT count(*) FROM pg_trigger WHERE tgrelid='public.platform_admin_audit'::regclass AND tgname='admin01_audit_immutable' AND tgenabled='A' AND tgtype=27 AND tgfoid='public.admin01_audit_immutable()'::regprocedure AND NOT tgisinternal")).scalar_one()!=1:raise ValueError('PLATFORM_AUDIT_GUARD_REQUIRED')
