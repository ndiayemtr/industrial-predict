"""Local-only additive schema/ACL contract. No engine, DDL executor or secrets."""
import argparse
from pathlib import Path
import re

from sqlalchemy import text
import b2b_activation as activation
import b2b_policy

TABLES = ('local_credentials', 'local_login_buckets')
COLUMNS = {
    'local_credentials': (('user_id', 'integer'), ('credential_id', 'uuid'),
        ('external_identity_id', 'integer'), ('email', 'character varying(254)'), ('password_hash', 'character varying(512)')),
    'local_login_buckets': (('bucket', 'character varying(64)'), ('window_started', 'timestamp with time zone'), ('attempts', 'integer')),
}
TABLE_RIGHTS = {'local_credentials': (), 'local_login_buckets': ('DELETE',)}
COLUMN_RIGHTS = {
    'local_credentials': {'SELECT': tuple(c for c, _ in COLUMNS['local_credentials'])},
    'local_login_buckets': {
        'SELECT': tuple(c for c, _ in COLUMNS['local_login_buckets']),
        'INSERT': tuple(c for c, _ in COLUMNS['local_login_buckets']),
        'UPDATE': ('window_started', 'attempts'),
    },
}


def expression_tokens(value):
    """Closed check-expression vocabulary; preserve literals, remove text casts.

    Only parentheses/text casts and PG's TRIM/LIKE spellings differ. The exact
    remaining AND-only token sequences are pinned below, never arbitrary SQL.
    """
    pattern = r"'(?:''|[^'])*'|::|[a-zA-Z_][a-zA-Z_0-9]*|[0-9]+|>=|<=|~~|[>=(),]"
    tokens, end = [], 0
    raw = []
    for match in re.finditer(pattern, value):
        if value[end:match.start()].strip():
            raise ValueError('Unknown local CHECK syntax')
        raw.append(match.group() if match.group().startswith("'") else match.group().lower())
        end = match.end()
    if value[end:].strip():
        raise ValueError('Unknown local CHECK suffix')
    i = 0
    while i < len(raw):
        item = raw[i]
        if item == '::':
            if raw[i+1:i+2] != ['text']:
                raise ValueError('Unexpected local CHECK cast')
            i += 2
            continue
        if item not in ('(', ')', 'check'):
            tokens.append('~~' if item == 'like' else item)
        i += 1
    # PostgreSQL may print trim(email) as TRIM(BOTH FROM email) or btrim(email).
    result = ' '.join(tokens).replace('trim both from', 'btrim')
    return re.sub(r'\btrim email\b', 'btrim email', result)


CHECKS = {
    'local_credentials': {
        "email = lower btrim email and length email between 3 and 254",
        "password_hash ~~ '$argon2id$%' and length password_hash <= 512",
    },
    'local_login_buckets': {'attempts > 0'},
}


def inspect(connection):
    """Read-only checks, in addition to ALL existing candidate/lock checks."""
    if connection.exec_driver_sql('SELECT current_user').scalar_one() != activation.ROLE:
        raise ValueError('Local auth requires the existing app role')
    for table in TABLES:
        params = {'name': 'public.' + table, 'role': activation.ROLE}
        owner = connection.execute(text("""SELECT count(*) FROM pg_catalog.pg_class
            WHERE oid=to_regclass(:name) AND relowner='ui47_migrator'::regrole
              AND relkind='r' AND NOT relrowsecurity AND NOT relforcerowsecurity"""), params).scalar_one()
        if owner != 1:
            raise ValueError('Local relation owner/policy mismatch')
        columns = connection.execute(text("""SELECT a.attname,format_type(a.atttypid,a.atttypmod) AS type,
            a.attnotnull,a.atthasdef,a.attidentity,a.attgenerated FROM pg_catalog.pg_attribute a
            WHERE a.attrelid=to_regclass(:name) AND a.attnum>0 AND NOT a.attisdropped ORDER BY a.attnum"""), params).all()
        if list(columns) != [(name, kind, True, False, '', '') for name, kind in COLUMNS[table]]:
            raise ValueError('Local column types/nullability/defaults mismatch')
        constraints = connection.execute(text("""SELECT c.contype,
            ARRAY(SELECT a.attname::text FROM unnest(c.conkey) WITH ORDINALITY k(num,pos)
              JOIN pg_catalog.pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=k.num ORDER BY k.pos) AS columns,
            CASE WHEN c.contype='f' THEN c.confrelid::regclass::text ELSE '' END AS target,
            ARRAY(SELECT a.attname::text FROM unnest(c.confkey) WITH ORDINALITY k(num,pos)
              JOIN pg_catalog.pg_attribute a ON a.attrelid=c.confrelid AND a.attnum=k.num ORDER BY k.pos) AS target_columns,
            c.confdeltype,c.confupdtype,c.confmatchtype,c.convalidated,c.condeferrable,c.condeferred,
            CASE WHEN c.contype='c' THEN pg_get_constraintdef(c.oid,true) ELSE '' END AS definition
            FROM pg_catalog.pg_constraint c WHERE c.conrelid=to_regclass(:name)"""), params).mappings().all()
        expected_keys = {('p', ('user_id',)), ('u', ('credential_id',)), ('u', ('external_identity_id',)), ('u', ('email',))} if table == 'local_credentials' else {('p', ('bucket',))}
        keys, foreign, checks = set(), set(), []
        for c in constraints:
            if not c['convalidated'] or c['condeferrable'] or c['condeferred']:
                raise ValueError('Local deferred/unvalidated constraint')
            if c['contype'] in ('p', 'u'):
                key = (c['contype'], tuple(c['columns']))
                if key in keys:
                    raise ValueError('Duplicate local key constraint')
                keys.add(key)
            elif c['contype'] == 'f':
                foreign.add((tuple(c['columns']), c['target'].removeprefix('public.'), tuple(c['target_columns']),
                             c['confdeltype'], c['confupdtype'], c['confmatchtype']))
            elif c['contype'] == 'c':
                normalized = expression_tokens(c['definition'])
                normalized = normalized.replace('length email >= 3 and length email <= 254', 'length email between 3 and 254')
                checks.append(normalized)
            else:
                raise ValueError('Unexpected local constraint type')
        expected_foreign = {(('user_id',), 'local_users', ('id',), 'r', 'a', 's'),
            (('external_identity_id', 'user_id'), 'external_identities', ('id', 'user_id'), 'r', 'a', 's')} if table == 'local_credentials' else set()
        if keys != expected_keys or foreign != expected_foreign or len(checks) != len(CHECKS[table]) or set(checks) != CHECKS[table]:
            raise ValueError('Local keys/FKs/CHECKs mismatch')
        unsafe = connection.execute(text("""SELECT count(*) FROM (
            SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_class c
              CROSS JOIN LATERAL aclexplode(c.relacl) x WHERE c.oid=to_regclass(:name)
            UNION ALL SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_attribute a
              CROSS JOIN LATERAL aclexplode(a.attacl) x WHERE a.attrelid=to_regclass(:name) AND a.attnum>0
            ) grants WHERE grantee=0 OR (grantee=to_regrole(:role)
                AND (is_grantable OR grantor<>'ui47_migrator'::regrole))"""), params).scalar_one()
        if unsafe != 0:
            raise ValueError('Unsafe local ACL provenance')
        for privilege in activation.TABLE_PRIVILEGES:
            actual = connection.execute(text('SELECT has_table_privilege(:role,:name,:privilege)'),
                {**params, 'privilege': privilege}).scalar_one()
            if actual is not (privilege in TABLE_RIGHTS[table]):
                raise ValueError('Local table ACL mismatch')
        for name, _ in COLUMNS[table]:
            for privilege in activation.COLUMN_PRIVILEGES:
                actual = connection.execute(text('SELECT has_column_privilege(:role,:name,:column,:privilege)'),
                    {**params, 'column': name, 'privilege': privilege}).scalar_one()
                if actual is not (name in COLUMN_RIGHTS[table].get(privilege, ())):
                    raise ValueError('Local column ACL mismatch')
        if connection.execute(text("""SELECT count(*) FROM pg_catalog.pg_trigger
            WHERE tgrelid=to_regclass(:name) AND NOT tgisinternal"""), params).scalar_one() != 0:
            raise ValueError('Unexpected local user trigger')
        indexes = connection.execute(text("""SELECT i.indisprimary,i.indisunique,
            ARRAY(SELECT a.attname::text FROM unnest(i.indkey::smallint[]) WITH ORDINALITY k(num,pos)
              JOIN pg_catalog.pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=k.num ORDER BY k.pos) AS columns,
            m.amname,i.indisvalid,i.indisready,i.indexprs IS NULL AS simple,i.indpred IS NULL AS complete,
            i.indnkeyatts=i.indnatts AS no_include
            FROM pg_catalog.pg_index i JOIN pg_catalog.pg_class c ON c.oid=i.indexrelid
            JOIN pg_catalog.pg_am m ON m.oid=c.relam WHERE i.indrelid=to_regclass(:name)"""), params).all()
        expected_indexes = {(kind == 'p', True, cols, 'btree', True, True, True, True, True) for kind, cols in expected_keys}
        if table == 'local_login_buckets':
            expected_indexes.add((False, False, ('window_started',), 'btree', True, True, True, True, True))
        actual_indexes = {(a, b, tuple(cols), *rest) for a, b, cols, *rest in indexes}
        if len(indexes) != len(expected_indexes) or actual_indexes != expected_indexes:
            raise ValueError('Local indexes mismatch')
    return {'local_schema_exact': True, 'local_acl_exact': True}


def install_sql(*, commit=False):
    """Offline review rendering only. Both variants require operator approval."""
    source = Path(__file__).resolve().parents[2] / 'backend/local_auth/schema.sql'
    body = source.read_text(encoding='utf-8').split('BEGIN;', 1)[1].rsplit('COMMIT;', 1)[0]
    destination = b2b_policy.policy()['destination']
    import manage
    base_tables = ','.join("'" + name + "'" for name in sorted((*manage.TABLES, *manage.B2B_TABLES, 'alembic_version')))
    guard = f"""DO $target$ BEGIN
      IF current_user <> 'ui47_migrator' OR current_database() <> 'industrial_predict_dev'
        OR (SELECT oid FROM pg_database WHERE datname=current_database()) <> 16384
        OR current_setting('server_version_num') <> '170010'
        OR current_setting('cluster_name') <> 'industrial-predict-development'
        OR current_setting('app.development_instance_id',true) IS DISTINCT FROM '{destination['instance_id']}'
        OR (SELECT system_identifier::text FROM pg_control_system()) <> '{destination['cluster_identifier']}'
        OR (SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()) IS DISTINCT FROM true
        OR (SELECT version_num FROM public.alembic_version) IS DISTINCT FROM 'b2b_0002_analyze'
      THEN RAISE EXCEPTION 'LOCAL_AUTH_DESTINATION_REJECTED'; END IF;
      IF to_regclass('public.local_credentials') IS NOT NULL OR to_regclass('public.local_login_buckets') IS NOT NULL
      THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLES_ALREADY_PRESENT'; END IF;
      IF (SELECT array_agg(tablename::text ORDER BY tablename) FROM pg_tables WHERE schemaname='public')
          IS DISTINCT FROM ARRAY[{base_tables}]::text[]
        OR EXISTS (SELECT 1 FROM pg_tables WHERE schemaname='public' AND tableowner<>'ui47_migrator')
      THEN RAISE EXCEPTION 'LOCAL_AUTH_BASE_TABLES_REJECTED'; END IF;
    END; $target$;"""
    grants = []
    postconditions = []
    for table in TABLES:
        for privilege in TABLE_RIGHTS[table]:
            grants.append(f'GRANT {privilege} ON TABLE public.{table} TO ui47_app;')
        for privilege, columns in COLUMN_RIGHTS[table].items():
            grants.append(f'GRANT {privilege} ({", ".join(columns)}) ON TABLE public.{table} TO ui47_app;')
        postconditions.append(f"""IF EXISTS (SELECT 1 FROM (
            SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_class c
              CROSS JOIN LATERAL aclexplode(c.relacl) x WHERE c.oid='public.{table}'::regclass
            UNION ALL SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_attribute a
              CROSS JOIN LATERAL aclexplode(a.attacl) x WHERE a.attrelid='public.{table}'::regclass AND a.attnum>0
            ) grants WHERE grantee=0 OR (grantee='ui47_app'::regrole
              AND (is_grantable OR grantor<>'ui47_migrator'::regrole)))
          THEN RAISE EXCEPTION 'LOCAL_AUTH_UNSAFE_ACL'; END IF;""")
        for privilege in activation.TABLE_PRIVILEGES:
            expected = str(privilege in TABLE_RIGHTS[table]).lower()
            postconditions.append(f"IF has_table_privilege('ui47_app','public.{table}','{privilege}') IS DISTINCT FROM {expected} "
                                  "THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;")
        for column, _ in COLUMNS[table]:
            for privilege in activation.COLUMN_PRIVILEGES:
                expected = str(column in COLUMN_RIGHTS[table].get(privilege, ())).lower()
                postconditions.append(f"IF has_column_privilege('ui47_app','public.{table}','{column}','{privilege}') IS DISTINCT FROM {expected} "
                                      "THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;")
    return '\n'.join(['-- Offline AUTH-LOCAL-01B plan; no execution or approval implied.', 'BEGIN;',
        "SET LOCAL lock_timeout = '5s';", "SET LOCAL statement_timeout = '15s';", guard,
        activation.acl_assertion_sql(activation.CANDIDATE),
        activation.locks.assertion_sql(app_access=True, columns=activation.COLUMNS), body,
        *grants, 'DO $local_acl$ BEGIN', *postconditions, 'END; $local_acl$;',
        'COMMIT;' if commit else 'ROLLBACK;', ''])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Render local schema/ACL SQL offline; never connects')
    parser.add_argument('--output', required=True)
    parser.add_argument('--commit-plan', action='store_true', help='Render COMMIT instead of rehearsal ROLLBACK; does not execute SQL')
    args = parser.parse_args()
    Path(args.output).write_text(install_sql(commit=args.commit_plan), encoding='utf-8')
