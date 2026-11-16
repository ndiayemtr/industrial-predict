"""One-shot OFFLINE SQL preparation. No connection, migration runner or Docker.

Alembic compiles captured, hash-checked upgrade functions to PostgreSQL SQL.
Generic migration execution stays disabled. Human execution of reviewed SQL is
a separate operation; default artifacts end in ROLLBACK, never COMMIT.
"""
import argparse
import ast
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import sys

import launch
import isolated_catalog as catalog
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext
from app import general_migrations as sources
from app.core.authorization import (AccountState, AuthorizationEffect, CompanyMembership,
    MembershipState, Permission, Role, VerifiedIdentity, decide_authorization)

ADMIN = 'oidc_isolated_admin'
PG = postgresql.dialect()
CHAIN = (*sources.HISTORICAL_CHAIN, '12e2fc65f372', sources.ACCOUNT_REVISION,
         sources.SESSION_REVISION, sources.ANALYSIS_REVISION)


def require(value):
    if not value:
        raise ValueError('ISOLATED_PROVISION_PLAN_REJECTED')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def quote(value):
    return str(sa.literal(value).compile(dialect=PG, compile_kwargs={'literal_binds': True}))


def assertion(condition, code):
    require(re.fullmatch('[A-Z0-9_]+', code) is not None)
    return f"DO $check$ BEGIN IF ({condition}) IS DISTINCT FROM true THEN RAISE EXCEPTION '{code}'; END IF; END; $check$;"


def capture():
    """All approved source guards run before any captured function is compiled."""
    snapshot = sources.inspect_sources()
    fingerprints = {item.path: item.sha256 for item in snapshot.sources}
    captured = []
    for revision in CHAIN:
        matches = [item for item in snapshot.revisions if item.revision == revision]
        require(len(matches) == 1)
        description = matches[0]
        source = (sources.BACKEND / description.path).read_text(encoding='utf-8').replace('\r\n', '\n')
        require(digest(source.encode()) == fingerprints[description.path])
        captured.append((revision, description.path, source))
    for module in (catalog, catalog.acl, catalog.locks, launch, sys.modules[__name__]):
        path = Path(module.__file__).resolve()
        fingerprints[path.relative_to(launch.REPO).as_posix()] = digest(path.read_bytes())
    return tuple(captured), fingerprints


def compile_schema(captured):
    """Use Alembic's offline compiler, not env.py/INI/revision imports or ORM DDL."""
    require(tuple(item[0] for item in captured) == CHAIN)
    # Even a direct caller cannot inject a different upgrade under an approved
    # revision label. Recheck the entire immutable capture before evaluation.
    require(captured == capture()[0])
    buffer = io.StringIO()
    context = MigrationContext.configure(dialect=PG, opts={'as_sql': True, 'output_buffer': buffer,
        'literal_binds': True, 'version_table_schema': 'public'})
    operations = Operations(context)
    for revision, path, source in captured:
        tree = ast.parse(source)
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'upgrade']
        require(len(functions) == 1 and not functions[0].decorator_list)
        namespace = {'op': operations, 'sa': sa, '__builtins__': {}}
        # Only the approved upgrade function is evaluated, against OFFLINE op.
        exec(compile(ast.Module(body=functions, type_ignores=[]), '<offline:' + path + '>', 'exec'), namespace)
        buffer.write('-- Approved revision: ' + revision + '\n')
        namespace['upgrade']()
    buffer.write(str(sa.schema.CreateTable(context._version).compile(dialect=PG)) + ';\n')
    buffer.write('INSERT INTO public.alembic_version(version_num) VALUES (' + quote(catalog.REVISION) + ');\n')
    return buffer.getvalue()


def destination_guard(c):
    d = c['database']
    checks = [
        f'current_database()={quote(d["name"])}',
        f"(SELECT oid FROM pg_catalog.pg_database WHERE datname=current_database())={d['oid']}",
        f"current_setting('server_version_num')={quote(str(d['server_version_num']))}",
        f"current_setting('cluster_name')={quote(d['cluster_name'])}",
        f"(SELECT system_identifier::text FROM pg_catalog.pg_control_system())={quote(d['cluster_identifier'])}",
        f"current_setting('app.oidc_isolated_instance_id',true)={quote(d['instance_id'])}",
        "COALESCE(current_setting('app.development_instance_id',true),'')=''",
        '(SELECT ssl FROM pg_catalog.pg_stat_ssl WHERE pid=pg_backend_pid()) IS TRUE',
        f'current_user={quote(ADMIN)} AND session_user={quote(ADMIN)}',
        f"(SELECT rolsuper FROM pg_catalog.pg_roles WHERE rolname={quote(ADMIN)}) IS TRUE",
        f"(SELECT datdba::regrole::text FROM pg_catalog.pg_database WHERE datname=current_database())={quote(ADMIN)}",
        "NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE left(rolname,5)='ui47_')",
        "NOT EXISTS (SELECT 1 FROM pg_catalog.pg_stat_activity WHERE datname=current_database() AND backend_type='client backend' AND pid<>pg_backend_pid())",
        'pg_catalog.pg_try_advisory_xact_lock(474703,4)',
    ]
    return assertion(' AND '.join('(' + item + ')' for item in checks), 'ISOLATED_DESTINATION_REQUIRED')


def empty_guard():
    return assertion(f"""NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname IN
        ({quote(catalog.APP)},{quote(catalog.MIGRATOR)},{quote(catalog.LOCK_OWNER)}))
        AND to_regnamespace('b2b_lock') IS NULL
        AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_class WHERE relnamespace='public'::regnamespace)
        AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_proc WHERE pronamespace='public'::regnamespace)
        AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_type WHERE typnamespace='public'::regnamespace)
        AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_default_acl)
        AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_namespace WHERE nspname NOT IN
            ('pg_catalog','information_schema','public') AND nspname NOT LIKE 'pg_toast%' AND nspname NOT LIKE 'pg_temp%')""",
        'EMPTY_NEW_ISOLATED_DATABASE_REQUIRED')


def named_postchecks():
    """Real catalog predicates run before commit, as admin, against named roles."""
    aliases = {"'ui47_app'": quote(catalog.APP), "'ui47_migrator'": quote(catalog.MIGRATOR)}
    original = catalog.acl.acl_assertion_sql(catalog.acl.CANDIDATE)
    header, separator, sql = original.partition('\n')
    require(separator and header.startswith('-- Named-role ACL assertion:'))
    for original, isolated in aliases.items(): sql = sql.replace(original, isolated)
    require('ui47_' not in sql)
    # This existing assertion requires the actual table owner as current_user.
    # Retain that guard; the dedicated bootstrap administrator switches locally.
    lines = [f'SET LOCAL ROLE {catalog.MIGRATOR};', sql, 'RESET ROLE;']
    for _, query, expected in catalog.lock_checks():
        literal = ('true' if expected else 'false') if type(expected) is bool else str(expected)
        lines.append(assertion(f'({query}) IS NOT DISTINCT FROM {literal}', 'ISOLATED_LOCK_CONTRACT_REQUIRED'))
    lines.append(assertion(f"""(SELECT count(*) FROM pg_catalog.pg_roles WHERE rolname={quote(catalog.APP)}
        AND rolcanlogin AND NOT (rolinherit OR rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))=1""", 'MINIMAL_APP_ROLE_REQUIRED'))
    for kind, names, table, name_column, owner_column in (
        ('TABLE', catalog.TABLES, 'pg_catalog.pg_tables', 'tablename', 'tableowner'),
        ('SEQUENCE', catalog.SEQUENCES, 'pg_catalog.pg_sequences', 'sequencename', 'sequenceowner')):
        allowed = ','.join(quote(name) for name in names)
        lines.append(assertion(f"(SELECT count(*) FROM {table} WHERE schemaname='public')={len(names)} AND "
            f"NOT EXISTS (SELECT 1 FROM {table} WHERE schemaname='public' AND ({name_column} NOT IN ({allowed}) OR {owner_column}<>{quote(catalog.MIGRATOR)}))",
            'EXACT_' + kind + '_SET_REQUIRED'))
    lines.append(assertion(f"(SELECT nspowner::regrole::text FROM pg_catalog.pg_namespace WHERE nspname='public')={quote(catalog.MIGRATOR)}", 'PUBLIC_OWNER_REQUIRED'))
    lines.append(assertion(f"(SELECT version_num FROM public.alembic_version)={quote(catalog.REVISION)}", 'EXACT_REVISION_REQUIRED'))
    for role in (catalog.APP, catalog.LOCK_OWNER):
        for privilege in ('CREATE', 'TEMP'):
            lines.append(assertion(f'NOT has_database_privilege({quote(role)},current_database(),{quote(privilege)})', 'NO_DATABASE_DDL_REQUIRED'))
    lines.append(assertion(f"has_schema_privilege({quote(catalog.APP)},'public','USAGE') AND NOT has_schema_privilege({quote(catalog.APP)},'public','CREATE')", 'APP_SCHEMA_USAGE_ONLY'))
    for sequence in catalog.SEQUENCES:
        lines.append(assertion(f"NOT has_sequence_privilege({quote(catalog.APP)},{quote('public.' + sequence)},'USAGE,SELECT,UPDATE')", 'NO_APP_SEQUENCE_PRIVILEGES'))
    for table in (*catalog.BUSINESS, 'alembic_version'):
        for privilege in catalog.acl.TABLE_PRIVILEGES:
            wanted = table == 'alembic_version' and privilege == 'SELECT'
            check = f'has_table_privilege({quote(catalog.APP)},{quote("public." + table)},{quote(privilege)})'
            lines.append(assertion(check if wanted else 'NOT ' + check, 'NO_INDUSTRIAL_TABLE_PRIVILEGES'))
        for privilege in catalog.acl.COLUMN_PRIVILEGES:
            wanted = table == 'alembic_version' and privilege == 'SELECT'
            check = f'has_any_column_privilege({quote(catalog.APP)},{quote("public." + table)},{quote(privilege)})'
            lines.append(assertion(check if wanted else 'NOT ' + check, 'NO_INDUSTRIAL_COLUMN_PRIVILEGES'))
    return '\n'.join(lines)


def schema_body(c, captured):
    app, owner, lock = catalog.APP, catalog.MIGRATOR, catalog.LOCK_OWNER
    lines = [destination_guard(c), empty_guard(),
        f'CREATE ROLE {owner} NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;',
        f'CREATE ROLE {lock} NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;',
        f'CREATE ROLE {app} LOGIN PASSWORD NULL NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;',
        f'REVOKE ALL ON DATABASE {c["database"]["name"]} FROM PUBLIC;',
        f'GRANT CONNECT ON DATABASE {c["database"]["name"]} TO {app};',
        f'ALTER SCHEMA public OWNER TO {owner};', 'REVOKE ALL ON SCHEMA public FROM PUBLIC;',
        f'CREATE SCHEMA b2b_lock AUTHORIZATION {owner};',
        f'GRANT USAGE ON SCHEMA public,b2b_lock TO {lock};',
        f'SET LOCAL ROLE {owner};', 'SET LOCAL search_path=public,pg_catalog;', compile_schema(captured),
        f'GRANT USAGE ON SCHEMA public,b2b_lock TO {app};',
        f'GRANT SELECT ON TABLE public.alembic_version TO {app};']
    for table, rights in catalog.acl.matrix(catalog.acl.CANDIDATE).items():
        for privilege in rights['table']:
            lines.append(f'GRANT {privilege} ON TABLE public.{table} TO {app};')
        for privilege, columns in rights['columns'].items():
            lines.append(f'GRANT {privilege} ({",".join(columns)}) ON TABLE public.{table} TO {app};')
    for table, (columns, key) in catalog.locks.OWNER_RIGHTS.items():
        lines.extend([f'GRANT SELECT ({",".join(columns)}) ON TABLE public.{table} TO {lock};',
                      f'GRANT UPDATE ({key}) ON TABLE public.{table} TO {lock};'])
    lines.append('RESET ROLE;')
    for f in catalog.lock_functions():
        args = ','.join(name + ' ' + typ for name, typ in f['arguments'])
        lines.extend([f"CREATE FUNCTION b2b_lock.{f['name']}({args}) RETURNS {f['result']}\n"
            "LANGUAGE plpgsql SECURITY DEFINER VOLATILE PARALLEL UNSAFE SET search_path TO pg_catalog, pg_temp\n"
            + 'AS $body$' + f['body'] + '$body$;',
            f"ALTER FUNCTION {f['signature']} OWNER TO {lock};",
            f"REVOKE ALL ON FUNCTION {f['signature']} FROM PUBLIC;",
            f'SET LOCAL ROLE {lock};', f"GRANT EXECUTE ON FUNCTION {f['signature']} TO {owner} WITH GRANT OPTION;",
            'RESET ROLE;', f'SET LOCAL ROLE {owner};',
            f"GRANT EXECUTE ON FUNCTION {f['signature']} TO {app};", 'RESET ROLE;'])
    lines.extend([f'GRANT EXECUTE ON FUNCTION pg_catalog.pg_control_system() TO {app};', named_postchecks()])
    return '\n'.join(lines)


def identity_value(raw):
    require(type(raw) is bytes and 0 < len(raw) <= 16384)
    value = json.loads(raw, object_pairs_hook=launch.unique)
    require(type(value) is dict and set(value) == {'issuer', 'subject', 'verified_subject_evidence_sha256',
        'user_id', 'external_identity_id', 'company_id', 'membership_id', 'company_name', 'company_code', 'role', 'permissions'})
    require(value['issuer'] == 'https://accounts.google.com' and type(value['subject']) is str
            and re.fullmatch(r'[A-Za-z0-9_-]{1,255}', value['subject']))
    require(type(value['verified_subject_evidence_sha256']) is str
            and re.fullmatch('[0-9a-f]{64}', value['verified_subject_evidence_sha256'])
            and value['verified_subject_evidence_sha256'] != '0' * 64)
    for key in ('user_id', 'external_identity_id', 'company_id', 'membership_id'):
        require(type(value[key]) is int and 0 < value[key] < 2147483647)
    for key, maximum in (('company_name', 150), ('company_code', 50)):
        require(type(value[key]) is str and 0 < len(value[key]) <= maximum and value[key] == value[key].strip()
                and not any(ord(ch) < 32 or ord(ch) == 127 for ch in value[key]))
    role = Role(value['role'])
    require(type(value['permissions']) is list and 0 < len(value['permissions']) <= len(Permission)
            and all(type(p) is str for p in value['permissions']) and len(set(value['permissions'])) == len(value['permissions']))
    permissions = frozenset(Permission(p) for p in value['permissions'])
    identity = VerifiedIdentity(value['user_id'], value['issuer'], value['subject'], AccountState.ACTIVE)
    member = CompanyMembership(value['user_id'], value['company_id'], MembershipState.ACTIVE, role, permissions)
    require(all(decide_authorization(identity=identity, memberships=(member,), company_id=value['company_id'],
        permission=p).effect is AuthorizationEffect.ALLOW for p in permissions))
    return value


def identity_body(c, identity):
    v = identity
    lines = [destination_guard(c), named_postchecks(), assertion(
        '(SELECT count(*) FROM public.application_sessions)=0 AND (SELECT count(*) FROM public.oidc_transactions)=0',
        'CLOSED_RUNTIME_REQUIRED'), assertion(' AND '.join(
            f'(SELECT count(*) FROM public.{table})=0' for table in
            ('companies', 'local_users', 'external_identities', 'company_memberships', 'membership_permissions')),
        'FIRST_EXPLICIT_IDENTITY_ONLY'), f'SET LOCAL ROLE {catalog.MIGRATOR};', 'SET LOCAL search_path=public,pg_catalog;',
        f"INSERT INTO public.companies(id,name,code,created_at,updated_at) VALUES ({v['company_id']},{quote(v['company_name'])},{quote(v['company_code'])},CURRENT_TIMESTAMP,CURRENT_TIMESTAMP);",
        f"INSERT INTO public.local_users(id,state) VALUES ({v['user_id']},'active');",
        f"INSERT INTO public.external_identities(id,user_id,issuer,subject) VALUES ({v['external_identity_id']},{v['user_id']},{quote(v['issuer'])},{quote(v['subject'])});",
        f"INSERT INTO public.company_memberships(id,user_id,company_id,state,role) VALUES ({v['membership_id']},{v['user_id']},{v['company_id']},'active',{quote(v['role'])});"]
    for permission in sorted(v['permissions']):
        lines.append(f"INSERT INTO public.membership_permissions(membership_id,permission,role) VALUES ({v['membership_id']},{quote(permission)},{quote(v['role'])});")
    # RESTART is transactional; never use non-transactional setval()/nextval().
    for table, key in (('companies', 'company_id'), ('local_users', 'user_id'),
                       ('external_identities', 'external_identity_id'), ('company_memberships', 'membership_id')):
        lines.append(assertion(f"(SELECT max(id) FROM public.{table})={v[key]}", 'EXPLICIT_MAXIMUM_ID_REQUIRED'))
        lines.append(f"ALTER SEQUENCE public.{table}_id_seq RESTART WITH {v[key] + 1};")
    lines.extend(['RESET ROLE;', named_postchecks()])
    return '\n'.join(lines)


@dataclass(frozen=True, repr=False)
class Plan:
    operation: str
    sha256: str
    body: str
    manifest: bytes


def build_plan(raw_config, *, raw_identity=None):
    c, _ = launch.validate(raw_config)  # Same closed destination/DEV/TLS policy.
    captured, fingerprints = capture()
    if raw_identity is None:
        operation, body = 'schema', schema_body(c, captured)
    else:
        operation, body = 'identity', identity_body(c, identity_value(raw_identity))
    manifest = canonical({'operation': operation, 'config_sha256': digest(raw_config),
        'identity_sha256': digest(raw_identity) if raw_identity is not None else None,
        'sources': fingerprints, 'body_sha256': digest(body.encode())})
    return Plan(operation, digest(manifest), body, manifest)


def render(plan, *, commit=False, approved_sha256=None, confirmation=None):
    require(type(plan) is Plan and type(commit) is bool)
    require(plan.operation in ('schema', 'identity'))
    require(digest(plan.manifest) == plan.sha256)
    manifest = json.loads(plan.manifest)
    require(manifest['operation'] == plan.operation and manifest['body_sha256'] == digest(plan.body.encode()))
    expected_confirmation = ('COMMIT-' if commit else 'REVIEW-') + plan.operation.upper() + '-OIDC-ISOLATED'
    if commit:
        require(approved_sha256 == plan.sha256 and confirmation == expected_confirmation)
    else:
        require(approved_sha256 is None and confirmation is None)
    end = 'COMMIT;' if commit else 'ROLLBACK;'
    approval = assertion(f"current_setting('oidc.provision_plan',true)={quote(plan.sha256)} AND "
        f"current_setting('oidc.provision_confirmation',true)={quote(expected_confirmation)}", 'EXACT_PLAN_APPROVAL_REQUIRED')
    return ('-- OFFLINE PREPARATION ONLY; independent operator approval required.\n'
        '-- Plan SHA256: ' + plan.sha256 + '\n\\set ON_ERROR_STOP on\nBEGIN;\n'
        "SET LOCAL lock_timeout='5s';\nSET LOCAL statement_timeout='60s';\n"
        "SET LOCAL search_path=pg_catalog;\nSET LOCAL timezone='UTC';\nSET LOCAL standard_conforming_strings=on;\n"
        "SELECT set_config('oidc.provision_plan', :'approved_plan_sha256', true),\n"
        "       set_config('oidc.provision_confirmation', :'approved_confirmation', true);\n" + approval + '\n'
        + plan.body + '\n' + end + '\n'
        + '-- No operational success until independent app-role postqualification.\n')


def cli(argv=None):
    parser = argparse.ArgumentParser(description='Offline one-shot isolated SQL preparation; NEVER connects')
    parser.add_argument('operation', choices=('schema', 'identity'))
    parser.add_argument('--config', required=True)
    parser.add_argument('--identity')
    parser.add_argument('--commit', action='store_true')
    parser.add_argument('--approved-sha256')
    parser.add_argument('--confirm')
    args = parser.parse_args(argv)
    try:
        require((args.operation == 'identity') == (args.identity is not None))
        if args.identity is not None:
            require(Path(args.identity) == launch.PRIVATE_ROOT / 'identity.json')
        settings = launch.load_settings(args.config)
        raw_identity = None
        if args.identity is not None:
            raw_identity = launch.private_file('identity.json').read_bytes()
        plan = build_plan(settings.raw, raw_identity=raw_identity)
        sql = render(plan, commit=args.commit, approved_sha256=args.approved_sha256, confirmation=args.confirm)
        print(sql, end='')
        return 0
    except Exception:
        print('ISOLATED_PROVISION_PREPARATION_FAILED; no SQL emitted', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(cli())
