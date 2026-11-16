"""Read-only isolated catalog contract. No engine, DEV profile or DDL executor.

Reuse the existing B2B column ACL matrix and EVERY lock check. Only fixed role
literals and the corresponding caller-predicate body fingerprints are rebased.
No connection identity/result is rewritten and no SET ROLE is ever used.
"""
import hashlib

from sqlalchemy import text
import b2b_activation as acl
import b2b_locks as locks

APP = 'oidc_isolated_app'
MIGRATOR = 'oidc_isolated_migrator'
LOCK_OWNER = 'oidc_isolated_lock_owner'
REVISION = 'b2b_0002_analyze'
BUSINESS = ('companies', 'sites', 'equipments', 'sensors', 'measurements',
            'maintenance_records', 'prediction_records', 'maintenance_recommendations')
TABLES = (*BUSINESS, *acl.COLUMNS, 'alembic_version')
SEQUENCES = tuple(name + '_id_seq' for name in (*BUSINESS, 'local_users', 'external_identities', 'company_memberships'))


def require(value):
    if not value:
        raise ValueError('ISOLATED_CATALOG_REJECTED')


def lock_functions():
    """Offline requirements only, never installation SQL or account creation."""
    result = []
    for source in locks.FUNCTIONS:
        predicate = "session_user <> 'ui47_app'"
        require(source['body'].count(predicate) == 1)
        body = source['body'].replace(predicate, "session_user <> '" + APP + "'")
        result.append({**source, 'body': body, 'sha256': hashlib.sha256(body.encode()).hexdigest()})
    require(len(result) == 5)
    return tuple(result)


def lock_checks():
    substitutions = {"'ui47_app'": "'" + APP + "'", "'ui47_migrator'": "'" + MIGRATOR + "'",
                     "'" + locks.OWNER + "'": "'" + LOCK_OWNER + "'"}
    substitutions.update({source['sha256']: target['sha256']
                          for source, target in zip(locks.FUNCTIONS, lock_functions(), strict=True)})
    for label, query, expected in locks.checks(app_access=True, columns=acl.COLUMNS):
        for original, isolated in substitutions.items():
            query = query.replace(original, isolated)
        require('ui47_' not in query)
        yield label, query, expected


def scalar(connection, sql, params=None):
    return connection.execute(text(sql), params or {}).scalar_one()


def inspect_acl(connection):
    """Same B2B candidate matrix, direct isolated role/owner observations."""
    require(scalar(connection, 'SELECT current_user') == APP)
    require(scalar(connection, """SELECT count(*) FROM pg_catalog.pg_roles
        WHERE rolname=:role AND rolcanlogin AND NOT (rolinherit OR rolsuper OR rolcreatedb
        OR rolcreaterole OR rolreplication OR rolbypassrls)""", {'role': APP}) == 1)
    require(scalar(connection, "SELECT count(*) FROM pg_catalog.pg_auth_members WHERE member=to_regrole(:role)", {'role': APP}) == 0)
    require(scalar(connection, "SELECT count(*) FROM pg_catalog.pg_roles WHERE left(rolname,5)='ui47_'") == 0)
    matrix = acl.matrix(acl.CANDIDATE)
    for table, columns in acl.COLUMNS.items():
        params = {'name': 'public.' + table, 'role': APP, 'owner': MIGRATOR}
        require(scalar(connection, """SELECT count(*) FROM pg_catalog.pg_class
            WHERE oid=to_regclass(:name) AND relowner=to_regrole(:owner)
            AND relkind='r' AND NOT relrowsecurity AND NOT relforcerowsecurity""", params) == 1)
        shape = connection.execute(text("""SELECT a.attname FROM pg_catalog.pg_attribute a
            WHERE a.attrelid=to_regclass(:name) AND a.attnum>0 AND NOT a.attisdropped ORDER BY a.attnum"""), params).scalars().all()
        require(tuple(shape) == columns)
        require(scalar(connection, """SELECT count(*) FROM (
            SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_class c
              CROSS JOIN LATERAL aclexplode(c.relacl) x WHERE c.oid=to_regclass(:name)
            UNION ALL
            SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_attribute a
              CROSS JOIN LATERAL aclexplode(a.attacl) x
              WHERE a.attrelid=to_regclass(:name) AND a.attnum>0
            ) grants WHERE grantee=0 OR (grantee=to_regrole(:role)
                AND (is_grantable OR grantor<>to_regrole(:owner)))""", params) == 0)
        for privilege in acl.TABLE_PRIVILEGES:
            actual = scalar(connection, 'SELECT has_table_privilege(:role,:name,:privilege)', {**params, 'privilege': privilege})
            require(actual is (privilege in matrix[table]['table']))
        for column in columns:
            for privilege in acl.COLUMN_PRIVILEGES:
                actual = scalar(connection, 'SELECT has_column_privilege(:role,:name,:column,:privilege)',
                                {**params, 'column': column, 'privilege': privilege})
                require(actual is (column in matrix[table]['columns'].get(privilege, ())))
    require(scalar(connection, "SELECT to_regnamespace('b2b_lock')::text") == 'b2b_lock')
    for _, query, expected in lock_checks():
        actual = scalar(connection, query)
        require(type(actual) is type(expected) and actual == expected)


def inspect_schema(connection):
    tables = dict(connection.execute(text("SELECT tablename,tableowner FROM pg_tables WHERE schemaname='public'")).all())
    require(set(tables) == set(TABLES) and set(tables.values()) == {MIGRATOR})
    require(scalar(connection, "SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname='public'") == MIGRATOR)
    sequences = dict(connection.execute(text("SELECT sequencename,sequenceowner FROM pg_sequences WHERE schemaname='public'")).all())
    require(set(sequences) == set(SEQUENCES) and set(sequences.values()) == {MIGRATOR})
    require(scalar(connection, 'SELECT version_num FROM public.alembic_version') == REVISION)
    # Stronger isolated profile: zero industrial/DDL/sequence privileges.
    for privilege in ('CREATE', 'TEMP'):
        require(scalar(connection, 'SELECT has_database_privilege(:role,current_database(),:privilege)', {'role': APP, 'privilege': privilege}) is False)
    require(scalar(connection, "SELECT has_schema_privilege(:role,'public','USAGE')", {'role': APP}) is True)
    require(scalar(connection, "SELECT has_schema_privilege(:role,'public','CREATE')", {'role': APP}) is False)
    for sequence in SEQUENCES:
        for privilege in ('USAGE', 'SELECT', 'UPDATE'):
            require(scalar(connection, 'SELECT has_sequence_privilege(:role,:name,:privilege)',
                           {'role': APP, 'name': 'public.' + sequence, 'privilege': privilege}) is False)
    for table in (*BUSINESS, 'alembic_version'):
        for privilege in acl.TABLE_PRIVILEGES:
            wanted = table == 'alembic_version' and privilege == 'SELECT'
            require(scalar(connection, 'SELECT has_table_privilege(:role,:name,:privilege)',
                           {'role': APP, 'name': 'public.' + table, 'privilege': privilege}) is wanted)
        for privilege in acl.COLUMN_PRIVILEGES:
            wanted = table == 'alembic_version' and privilege == 'SELECT'
            require(scalar(connection, 'SELECT has_any_column_privilege(:role,:name,:privilege)',
                           {'role': APP, 'name': 'public.' + table, 'privilege': privilege}) is wanted)
    inspect_acl(connection)
