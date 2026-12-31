"""Explicit composite SQL contract. Import does not connect or activate routes."""
from pathlib import Path
from sqlalchemy import inspect, text
from app import auth_mvp, invitation_activation
from app.models.company_permission_management import MembershipPermissionVersion, PermissionChangeAudit

SOURCE_REVISION = invitation_activation.REVISION
REVISION = 'rbac_042_permissions'
WRITER_SIGNATURE = 'public.rbac042_change_permissions_v1(text,integer,integer,bigint,text[],text[],text,uuid)'
SQL_DIR = Path(__file__).resolve().parents[1] / 'auth_mvp_migrations'


def foundation_sql():
    return (SQL_DIR / 'rbac_04_2_permissions.review.sql').read_text(encoding='utf-8-sig')


def writer_sql():
    return (SQL_DIR / 'rbac_04_2_writer.sql').read_text(encoding='utf-8-sig')


def storage_sql():
    sql = foundation_sql().split('-- Exact explicit ceilings;', 1)[1].split('-- Next qualified contract', 1)[0]
    # The omitted marker also contained commentary on its first line.
    sql = sql.split('\n', 1)[1]
    return ("LOCK TABLE public.company_memberships, public.membership_permissions IN SHARE ROW EXCLUSIVE MODE;\n"
        + sql + '\nALTER TABLE public.membership_permissions ENABLE ALWAYS TRIGGER rbac042_grant_version;\n'
        + 'ALTER TABLE public.company_memberships ENABLE ALWAYS TRIGGER rbac042_membership_version;\n')


def review_sql():
    source = foundation_sql().split('-- Exact explicit ceilings;', 1)[0]
    # An explicit approved review destination is mandatory, with no DEV default.
    # This setting is NOT approval by itself: the operator must first validate
    # isolated server/cluster/database/role coordinates. No runtime sets it.
    source = source.replace("current_database() <> 'industrial_predict_dev'",
        "current_database() IS DISTINCT FROM current_setting('rbac042.approved_database', true)")
    return source + storage_sql() + writer_sql() + '\nROLLBACK;\n'


def _body(sql, tag):
    return sql.split(tag)[1]


def check_source(connection):
    """Schema/source check only; the caller must ALSO prove approved destination identity."""
    auth_mvp.require(connection.dialect.name == 'postgresql')
    auth_mvp.require(connection.execute(text('SELECT current_user')).scalar_one() == 'ui47_migrator')
    invitation_activation.after(connection)  # Preserves the exact RBAC-03 source revision and all its invariants.
    for table in ('membership_permission_versions', 'permission_change_audit'):
        auth_mvp.require(connection.execute(text('SELECT to_regclass(:name)'),
            dict(name='public.'+table)).scalar_one() is None)
    for signature in (WRITER_SIGNATURE, 'public.rbac042_bump_permission_version()'):
        auth_mvp.require(connection.execute(text('SELECT to_regprocedure(:name)'), dict(name=signature)).scalar_one() is None)


def qualify(connection):
    """Read-only exact future contract; NEVER a replacement true callback."""
    require = auth_mvp.require
    require(connection.dialect.name == 'postgresql')
    require(connection.execute(text('SELECT version_num FROM public.alembic_version')).scalar_one() == REVISION)
    invitation_activation.check_storage_invariants(connection)
    auth_mvp.require(connection.execute(text("""SELECT bool_and(convalidated)
        FROM pg_catalog.pg_constraint WHERE conrelid IN ('public.membership_permissions'::regclass,
            'public.company_memberships'::regclass) AND contype IN ('c','f')""")).scalar_one() is True)
    inspector = inspect(connection)
    for model in (MembershipPermissionVersion, PermissionChangeAudit):
        table = model.__table__
        columns = inspector.get_columns(table.name, schema='public')
        require([(c['name'], c['nullable']) for c in columns] == [(c.name, c.nullable) for c in table.columns])
        require([str(c['type'].compile(dialect=connection.dialect)) for c in columns]
                == [str(c.type.compile(dialect=connection.dialect)) for c in table.columns])
        require(inspector.get_pk_constraint(table.name, schema='public')['constrained_columns']
                == [c.name for c in table.primary_key.columns])
        actual_fks = inspector.get_foreign_keys(table.name, schema='public')
        require(len(actual_fks) == len(table.foreign_key_constraints))
        for fk in table.foreign_key_constraints:
            require(any(row['constrained_columns'] == [e.parent.name for e in fk.elements]
                and row['referred_table'] == list(fk.elements)[0].column.table.name
                and row.get('referred_schema') in (None, 'public')
                and row['referred_columns'] == [e.column.name for e in fk.elements]
                and (row.get('options', {}).get('ondelete') or '').upper() == 'RESTRICT' for row in actual_fks))
        checks = connection.execute(text('''SELECT convalidated FROM pg_catalog.pg_constraint
            WHERE conrelid=to_regclass(:name) AND contype='c' '''), dict(name='public.'+table.name)).scalars().all()
        require(len(checks) == (1 if table.name == 'membership_permission_versions' else 10) and all(checks))
        require(connection.execute(text("SELECT bool_and(convalidated) FROM pg_catalog.pg_constraint WHERE conrelid=to_regclass(:name) AND contype='f'"),
            dict(name='public.'+table.name)).scalar_one() is True)
        require(connection.execute(text('''SELECT relowner='ui47_migrator'::regrole
            AND relkind='r' AND NOT relrowsecurity AND NOT relforcerowsecurity
            FROM pg_catalog.pg_class WHERE oid=to_regclass(:name)'''), {'name': 'public.'+table.name}).scalar_one() is True)
        for privilege in ('SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'):
            require(connection.execute(text('SELECT has_table_privilege(\'ui47_app\',:name,:privilege)'),
                dict(name='public.'+table.name, privilege=privilege)).scalar_one() is False)
        for column in table.columns:
            for privilege in ('SELECT','INSERT','UPDATE','REFERENCES'):
                wanted = table.name == 'membership_permission_versions' and privilege == 'SELECT'
                require(connection.execute(text('SELECT has_column_privilege(\'ui47_app\',:name,:column,:privilege)'),
                    dict(name='public.'+table.name,column=column.name,privilege=privilege)).scalar_one() is wanted)
                require(connection.execute(text('SELECT has_column_privilege(\'ui47_app\',:name,:column,:privilege)'),
                    dict(name='public.'+table.name,column=column.name,privilege=privilege+' WITH GRANT OPTION')).scalar_one() is False)
        # PUBLIC or grant options may not silently widen the approved boundary.
        require(connection.execute(text('''SELECT NOT EXISTS (SELECT 1 FROM (
            SELECT x.grantee,x.is_grantable FROM pg_catalog.pg_class c,
                LATERAL aclexplode(COALESCE(c.relacl,acldefault('r',c.relowner))) x WHERE c.oid=to_regclass(:name)
            UNION ALL SELECT x.grantee,x.is_grantable FROM pg_catalog.pg_attribute a,
                LATERAL aclexplode(a.attacl) x WHERE a.attrelid=to_regclass(:name)) q
            WHERE grantee=0 OR (grantee='ui47_app'::regrole AND is_grantable))'''),
            dict(name='public.'+table.name)).scalar_one() is True)
    for signature, expected, definer in (
        (WRITER_SIGNATURE, _body(writer_sql(), '$writer$'), True),
        ('public.rbac042_bump_permission_version()', _body(foundation_sql(), '$bump$'), False),
    ):
        row = connection.execute(text('''SELECT p.prosrc,p.prosecdef,p.proconfig,
            p.proowner::regrole::text AS owner,l.lanname FROM pg_catalog.pg_proc p
            JOIN pg_catalog.pg_language l ON l.oid=p.prolang WHERE p.oid=to_regprocedure(:name)'''),
            dict(name=signature)).mappings().one()
        require(row['prosrc'] == expected and row['prosecdef'] is definer
                and row['owner']=='ui47_migrator' and row['lanname']=='plpgsql'
                and row['proconfig']==['search_path=pg_catalog, pg_temp'])
        require(connection.execute(text('''SELECT NOT EXISTS (SELECT 1 FROM pg_catalog.pg_proc p,
            LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
            WHERE p.oid=to_regprocedure(:name) AND (x.grantee=0 OR
                x.grantee='ui47_app'::regrole AND (x.is_grantable OR x.grantor<>'ui47_migrator'::regrole)))'''),
            dict(name=signature)).scalar_one() is True)
        require(connection.execute(text("SELECT has_function_privilege('ui47_app',:name,'EXECUTE')"),
            dict(name=signature)).scalar_one() is definer)
    unique = inspector.get_unique_constraints('permission_change_audit', schema='public')
    require(any(item['column_names'] == ['membership_id','next_version'] for item in unique))
    require(any(item['name'] == 'ix_permission_change_audit_company_time' and item['column_names'] == ['company_id','occurred_at','id']
        for item in inspector.get_indexes('permission_change_audit', schema='public')))
    for name, table, mask in (('rbac042_grant_version','membership_permissions',29),('rbac042_membership_version','company_memberships',17)):
        require(connection.execute(text('''SELECT tgenabled='A' AND NOT tgisinternal
            AND tgfoid='public.rbac042_bump_permission_version()'::regprocedure
            AND tgtype=:mask AND tgqual IS NULL AND octet_length(tgargs)=0
            FROM pg_catalog.pg_trigger WHERE tgrelid=to_regclass(:table) AND tgname=:name'''),
            dict(table='public.'+table,name=name,mask=mask)).scalar_one() is True)
    from app.company_permission_plan import check_sql, NEW_CHECK
    expected = NEW_CHECK.replace("'companies:update'))", "'companies:update', 'permissions:manage'))")
    # Accept the additive assignment ceiling only when its separate table is installed.
    if connection.execute(text("SELECT to_regclass('public.maintenance_assignments')")).scalar_one() is not None:
        expected = expected.replace("'permissions:manage'))", "'permissions:manage', 'maintenance:assign'))")
    matrix = check_sql(expected).replace("(''unknown:permission'')", "(''permissions:manage''),(''unknown:permission'')")
    matrix = matrix.replace("(''unknown:permission'')", "(''maintenance:assign''),(''unknown:permission'')")
    connection.execute(text('DO $check$ DECLARE actual_check text; check_matches boolean; BEGIN '+matrix+' END; $check$'))
