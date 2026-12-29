"""SEN-WRITE-01 explicit SQL extension. No startup migration or default grant."""
from pathlib import Path
from sqlalchemy import inspect, text
from app.auth_mvp import require

SQL_PATH = Path(__file__).resolve().parents[1] / 'auth_mvp_migrations/sen_write_01.sql'
INSERT = {'name','code','sensor_type','unit','description','status','equipment_id','created_at','updated_at'}
UPDATE = {'name','code','description','status','updated_at'}
AUDIT = {'id','actor_user_id','company_id','sensor_id','operation','before_version','after_version'}


def qualify(connection):
    require(connection.dialect.name == 'postgresql')
    require(connection.execute(text('SELECT version_num FROM public.alembic_version')).scalar_one() == 'rbac_042_permissions')
    require(connection.execute(text('''SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
        AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member=r.oid)
        FROM pg_roles r WHERE rolname='ui47_app' ''')).scalar_one() is True)
    for table in ('sensors','sensor_write_grants','sensor_write_audit'):
        require(connection.execute(text('''SELECT relowner='ui47_migrator'::regrole
            AND relkind='r' AND NOT relrowsecurity AND NOT relforcerowsecurity
            FROM pg_class WHERE oid=to_regclass(:table)'''), dict(table='public.'+table)).scalar_one() is True)
        if table != 'sensors':
            require(connection.execute(text("SELECT obj_description(to_regclass(:table),'pg_class')"),
                dict(table='public.'+table)).scalar_one() == 'SEN-WRITE-01:v1')
        for privilege in ('INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'):
            require(connection.execute(text("SELECT has_table_privilege('ui47_app',:table,:p)"),
                dict(table='public.'+table,p=privilege)).scalar_one() is False)
        columns = inspect(connection).get_columns(table, schema='public')
        expected = {
            'sensor_write_grants': [('membership_id',False),('can_create',False),('can_update',False)],
            'sensor_write_audit': [('id',False),('actor_user_id',False),('company_id',False),('sensor_id',False),
                ('operation',False),('before_version',True),('after_version',False),('occurred_at',False)],
        }
        if table in expected:
            require([(c['name'],c['nullable']) for c in columns] == expected[table])
            require(inspect(connection).get_pk_constraint(table,schema='public')['constrained_columns']
                == (['membership_id'] if table=='sensor_write_grants' else ['id']))
            checks = connection.execute(text('''SELECT count(*),bool_and(convalidated) FROM pg_constraint
                WHERE conrelid=to_regclass(:table) AND contype IN ('c','f')'''),dict(table='public.'+table)).one()
            require(checks[0] == (1 if table=='sensor_write_grants' else 6) and checks[1] is True)
        # No PUBLIC privilege, delegation, unexpected grantor or owner bypass.
        require(connection.execute(text('''SELECT NOT EXISTS (SELECT FROM (
            SELECT x.* FROM pg_class c, LATERAL aclexplode(c.relacl) x WHERE c.oid=to_regclass(:table)
            UNION ALL SELECT x.* FROM pg_attribute a, LATERAL aclexplode(a.attacl) x WHERE a.attrelid=to_regclass(:table)
            ) q WHERE grantee=0 OR (grantee='ui47_app'::regrole AND (is_grantable OR grantor<>'ui47_migrator'::regrole)))'''),
            dict(table='public.'+table)).scalar_one() is True)
        for column in columns:
            for privilege in ('INSERT','UPDATE','SELECT','REFERENCES'):
                wanted = (table == 'sensors' and (privilege == 'INSERT' and column['name'] in INSERT
                    or privilege == 'UPDATE' and column['name'] in UPDATE or privilege == 'SELECT')
                    or table == 'sensor_write_grants' and privilege == 'SELECT'
                    or table == 'sensor_write_audit' and privilege == 'INSERT' and column['name'] in AUDIT)
                for suffix, expected in (('',wanted),(' WITH GRANT OPTION',False)):
                    require(connection.execute(text("SELECT has_column_privilege('ui47_app',:table,:column,:p)"),
                        dict(table='public.'+table,column=column['name'],p=privilege+suffix)).scalar_one() is bool(expected))
    require(connection.execute(text('''SELECT tgenabled='A' AND tgtype=31 AND NOT tgisinternal
        AND tgfoid='public.sensor_write_grant_lock()'::regprocedure AND tgqual IS NULL
        FROM pg_trigger WHERE tgrelid='public.sensor_write_grants'::regclass AND tgname='sensor_write_grant_lock' ''')).scalar_one() is True)
    body = SQL_PATH.read_text(encoding='utf-8').split('$sensor_grant$')[1]
    require(connection.execute(text('''SELECT prosrc=:body AND proowner='ui47_migrator'::regrole
        AND NOT prosecdef AND proconfig=ARRAY['search_path=pg_catalog, pg_temp']
        FROM pg_proc WHERE oid='public.sensor_write_grant_lock()'::regprocedure'''), dict(body=body)).scalar_one() is True)
    require(connection.execute(text('''SELECT NOT EXISTS (SELECT FROM pg_proc p,
        LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
        WHERE p.oid='public.sensor_write_grant_lock()'::regprocedure AND (x.grantee=0 OR x.grantee='ui47_app'::regrole))''')).scalar_one() is True)
    sequence = connection.execute(text("SELECT pg_get_serial_sequence('public.sensors','id')")).scalar_one()
    for privilege in ('USAGE','SELECT','UPDATE','USAGE WITH GRANT OPTION'):
        require(connection.execute(text("SELECT has_sequence_privilege('ui47_app',:seq,:p)"),
            dict(seq=sequence,p=privilege)).scalar_one() is (privilege == 'USAGE'))


def install(connection):
    require(connection.execute(text('SELECT current_user')).scalar_one() == 'ui47_migrator')
    require(connection.execute(text('SELECT version_num FROM public.alembic_version')).scalar_one() == 'rbac_042_permissions')
    for name in ('sensor_write_grants','sensor_write_audit'):
        require(connection.execute(text('SELECT to_regclass(:name)'), dict(name='public.'+name)).scalar_one() is None)
    # The caller owns a single transaction and verifies destination/TLS first.
    connection.exec_driver_sql(SQL_PATH.read_text(encoding='utf-8'), execution_options={'no_parameters': True})
    qualify(connection)
