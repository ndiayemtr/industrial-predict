"""Only offline SQL compilation and synthetic inputs. Never a live qualification."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import re
import sys
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import provision as p


@pytest.fixture(autouse=True)
def no_external_operations(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('SQL/NETWORK/DOCKER/PROCESS/SERVER FORBIDDEN')
    for name in ('sqlalchemy.create_engine', 'sqlalchemy.engine.Engine.connect', 'psycopg.connect',
        'psycopg.Connection.connect', 'socket.socket.connect', 'socket.getaddrinfo', 'subprocess.run',
        'subprocess.Popen', 'httpx.HTTPTransport', 'uvicorn.run'):
        monkeypatch.setattr(name, forbidden)
    for key in list(p.launch.os.environ):
        if key.upper().startswith('PG'): monkeypatch.delenv(key)


@pytest.fixture
def config():
    value = json.loads(Path(p.__file__).with_name('config.json.example').read_bytes())
    value['database'].update(oid=42001, cluster_identifier='8888888888888888888',
                             instance_id='10000000-0000-4000-8000-000000000001')
    value['tls']['ca_sha256'] = 'a' * 64
    value['oidc']['client_id'] = 'synthetic-client'
    value['approved_domains'] = ['factory.example']
    return value


@pytest.fixture
def identity():
    # Synthetic declaration only. Evidence is NOT authenticated by this fixture.
    return {'issuer': 'https://accounts.google.com', 'subject': 'synthetic-sub-1',
        'verified_subject_evidence_sha256': 'b' * 64, 'user_id': 1, 'external_identity_id': 1,
        'company_id': 1, 'membership_id': 1, 'company_name': "Test O'Brien", 'company_code': 'TEST-ONLY',
        'role': 'reader', 'permissions': ['companies:read']}


def raw(value): return json.dumps(value).encode()


def test_schema_is_native_alembic_compilation_of_exact_approved_chain(config):
    captured, fingerprints = p.capture()
    assert len(captured) == 13 and tuple(r for r, _, _ in captured) == p.CHAIN
    assert 'general_migrations/versions/b2b_0002_analyze.py' in fingerprints
    assert p.sources.OPERATION_REVISION not in p.CHAIN
    sql = p.compile_schema(captured)
    tables = re.findall(r'CREATE TABLE (?:public\.)?([a-z_]+)', sql)
    assert set(tables) == set(p.catalog.TABLES) and len(tables) == 15
    assert len(re.findall(r'\bSERIAL\b', sql)) == len(p.catalog.SEQUENCES) == 11
    for text in ('fk_application_sessions_external_identity_user', 'ck_application_sessions_contract',
                 'uq_oidc_transactions_state_digest', 'uq_external_identities_id_user', 'predictions:analyze'):
        assert text in sql
    assert "INSERT INTO public.alembic_version(version_num) VALUES ('b2b_0002_analyze')" in sql
    assert 'p101_prediction_operations' not in sql
    plan = p.build_plan(raw(config))
    assert p.render(plan).endswith('-- No operational success until independent app-role postqualification.\n')
    assert '\nROLLBACK;\n' in p.render(plan) and '\nCOMMIT;\n' not in p.render(plan)


@pytest.mark.parametrize('section,key,value', [
    ('database', 'host', 'localhost'), ('database', 'port', 5434), ('database', 'port', 5433),
    ('database', 'port', 55443), ('database', 'name', 'industrial_predict_dev'),
    ('database', 'oid', 16384), ('database', 'role', 'ui47_app'), ('database', 'owner', 'ui47_migrator'),
    ('database', 'lock_owner', 'ui47_b2b_lock_owner'), ('database', 'instance_id', p.launch.DEV_INSTANCE),
    ('database', 'cluster_identifier', '7697614558579179559'),
    ('database', 'cluster_identifier', '7673083456081215526'), ('tls', 'sslmode', 'require'),
    ('backend', 'port', 8001), ('oidc', 'callback_url', 'http://localhost:4443/auth/oidc/google/callback'),
])
def test_dev_destination_and_incoherence_refused_before_source_compilation(config, monkeypatch, section, key, value):
    config[section][key] = value
    capture = Mock(side_effect=AssertionError('No source compilation on bad destination'))
    monkeypatch.setattr(p, 'capture', capture)
    with pytest.raises(ValueError): p.build_plan(raw(config))
    capture.assert_not_called()


@pytest.mark.parametrize('key', ['format', 'database', 'tls', 'backend', 'oidc', 'approved_domains'])
def test_incomplete_config_is_refused(config, key):
    del config[key]
    with pytest.raises(ValueError): p.build_plan(raw(config))


def test_live_preflight_predicates_precede_all_ddl_and_refuse_reuse(config):
    plan = p.build_plan(raw(config))
    sql = p.render(plan)
    assert sql.index('EXACT_PLAN_APPROVAL_REQUIRED') < sql.index('ISOLATED_DESTINATION_REQUIRED') < sql.index('CREATE ROLE ')
    assert sql.index('EMPTY_NEW_ISOLATED_DATABASE_REQUIRED') < sql.index('CREATE ROLE ')
    guard = p.destination_guard(config)
    for expected in ('current_database()', 'session_user=', 'current_user=', 'server_version_num',
        'cluster_name', 'pg_control_system()', 'app.oidc_isolated_instance_id', 'app.development_instance_id',
        'pg_stat_ssl', 'datdba', 'pg_stat_activity', 'pg_try_advisory_xact_lock', 'ui47_'):
        assert expected in guard
    assert "'industrial_predict_oidc_isolated'" in guard
    assert 'pg_default_acl' in p.empty_guard()
    assert not re.search(r'CREATE [^;]*IF NOT EXISTS', sql) and 'CREATE DATABASE' not in sql
    assert 'SET SESSION AUTHORIZATION' not in sql


def test_functions_have_exact_isolated_bodies_owner_acl_grantor_and_all_checks(config):
    plan = p.build_plan(raw(config))
    sql = plan.body
    assert len(re.findall(r'CREATE FUNCTION b2b_lock\.', sql)) == 5
    for f in p.catalog.lock_functions():
        assert '$body$' + f['body'] + '$body$' in sql
        assert f"ALTER FUNCTION {f['signature']} OWNER TO {p.catalog.LOCK_OWNER}" in sql
        assert f"REVOKE ALL ON FUNCTION {f['signature']} FROM PUBLIC" in sql
        assert f"GRANT EXECUTE ON FUNCTION {f['signature']} TO {p.catalog.MIGRATOR} WITH GRANT OPTION" in sql
        assert f"GRANT EXECUTE ON FUNCTION {f['signature']} TO {p.catalog.APP};" in sql
    for _, query, expected in p.catalog.lock_checks():
        assert query in sql
    assert "session_user <> 'ui47_app'" not in sql
    assert 'SECURITY DEFINER VOLATILE PARALLEL UNSAFE SET search_path TO pg_catalog, pg_temp' in sql


def test_role_separation_and_minimal_runtime_grants(config):
    sql = p.build_plan(raw(config)).body
    for role in (p.catalog.APP, p.catalog.MIGRATOR, p.catalog.LOCK_OWNER):
        assert re.search(r'CREATE ROLE ' + role + r' [^;]*NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;', sql)
    assert f'CREATE ROLE {p.catalog.APP} LOGIN PASSWORD NULL' in sql
    assert f'CREATE ROLE {p.catalog.MIGRATOR} NOLOGIN' in sql
    assert f'CREATE ROLE {p.catalog.LOCK_OWNER} NOLOGIN' in sql
    for table, rights in p.catalog.acl.matrix(p.catalog.acl.CANDIDATE).items():
        for privilege in rights['table']:
            assert f'GRANT {privilege} ON TABLE public.{table} TO {p.catalog.APP};' in sql
        for privilege, columns in rights['columns'].items():
            assert f'GRANT {privilege} ({",".join(columns)}) ON TABLE public.{table} TO {p.catalog.APP};' in sql
    grants = [line for line in sql.splitlines() if line.startswith('GRANT ') and line.endswith('TO ' + p.catalog.APP + ';')]
    assert not any('ON SEQUENCE' in line for line in grants)
    assert not any('ON TABLE public.' + table + ' ' in line for line in grants for table in p.catalog.BUSINESS)
    assert not any('UPDATE' in line and ('local_users' in line or 'external_identities' in line) for line in grants)
    assert not any(line.startswith('GRANT oidc_') for line in sql.splitlines())
    assert 'NO_APP_SEQUENCE_PRIVILEGES' in sql and 'NO_INDUSTRIAL_COLUMN_PRIVILEGES' in sql


def test_no_commit_artifact_without_matching_digest_and_operation_confirmation(config):
    plan = p.build_plan(raw(config))
    for kwargs in ({}, {'approved_sha256': plan.sha256}, {'approved_sha256': '0' * 64,
        'confirmation': 'COMMIT-SCHEMA-OIDC-ISOLATED'}, {'approved_sha256': plan.sha256,
        'confirmation': 'COMMIT-IDENTITY-OIDC-ISOLATED'}):
        with pytest.raises(ValueError): p.render(plan, commit=True, **kwargs)
    sql = p.render(plan, commit=True, approved_sha256=plan.sha256, confirmation='COMMIT-SCHEMA-OIDC-ISOLATED')
    assert '\nCOMMIT;\n' in sql and '\nROLLBACK;\n' not in sql
    assert ":'approved_plan_sha256'" in sql and plan.sha256 in sql
    assert '\\set ON_ERROR_STOP on' in sql and sql.count('\nBEGIN;\n') == 1
    with pytest.raises(ValueError): p.render(replace(plan, body=plan.body + '\nSELECT 1;'))
    changed = copy.deepcopy(config)
    changed['database']['oid'] += 1
    assert p.build_plan(raw(changed)).sha256 != plan.sha256


@pytest.mark.parametrize('operation', ['schema', 'identity'])
@pytest.mark.parametrize('commit', [False, True])
def test_execution_requires_both_exact_hash_and_mode_confirmation_before_writes(config, identity, operation, commit):
    plan = p.build_plan(raw(config), raw_identity=raw(identity) if operation == 'identity' else None)
    expected = ('COMMIT-' if commit else 'REVIEW-') + operation.upper() + '-OIDC-ISOLATED'
    kwargs = {'approved_sha256': plan.sha256, 'confirmation': expected} if commit else {}
    sql = p.render(plan, commit=commit, **kwargs)
    gate = sql[sql.index('DO $check$'):sql.index('END; $check$;')]
    assert f"current_setting('oidc.provision_plan',true)='{plan.sha256}' AND " in gate
    assert f"current_setting('oidc.provision_confirmation',true)='{expected}'" in gate
    assert ":'approved_plan_sha256'" in sql and ":'approved_confirmation'" in sql
    assert 'IS DISTINCT FROM true THEN RAISE EXCEPTION' in gate
    first_write = sql.index('CREATE ROLE ' if operation == 'schema' else 'INSERT INTO public.companies')
    assert sql.index('EXACT_PLAN_APPROVAL_REQUIRED') < first_write
    # Only psql setup is permitted; no connection switch, gexec, retry or
    # autocommit command can split the one explicit transaction.
    assert [line for line in sql.splitlines() if line.startswith('\\')] == ['\\set ON_ERROR_STOP on']
    assert sql.count('\nBEGIN;\n') == 1
    assert sql.count('\nCOMMIT;\n') == int(commit)
    assert sql.count('\nROLLBACK;\n') == int(not commit)


@pytest.mark.parametrize('changes', [
    {'subject': ''}, {'issuer': 'accounts.google.com'}, {'verified_subject_evidence_sha256': '0' * 64},
    {'email': 'person@factory.example'}, {'domain': 'factory.example'}, {'permissions': []},
    {'role': 'company_admin', 'permissions': []}, {'permissions': ['maintenance:write']},
    {'permissions': ['companies:read', 'companies:read']}, {'user_id': True},
])
def test_identity_requires_verified_sub_evidence_and_explicit_capped_permissions(identity, changes):
    identity.update(changes)
    with pytest.raises(ValueError): p.identity_value(raw(identity))


def test_identity_is_separate_explicit_and_atomic_without_implicit_domain_grant(config, identity):
    schema = p.build_plan(raw(config))
    assert 'INSERT INTO public.local_users' not in schema.body
    assert 'INSERT INTO public.membership_permissions' not in schema.body
    plan = p.build_plan(raw(config), raw_identity=raw(identity))
    assert plan.operation == 'identity' and plan.sha256 != schema.sha256
    for table in ('companies', 'local_users', 'external_identities', 'company_memberships', 'membership_permissions'):
        assert 'INSERT INTO public.' + table in plan.body
    assert "'Test O''Brien'" in plan.body
    grants = [line for line in plan.body.splitlines() if line.startswith('INSERT INTO public.membership_permissions')]
    assert len(grants) == 1 and "'companies:read'" in grants[0]
    assert 'factory.example' not in plan.body and 'email' not in plan.body
    assert 'CLOSED_RUNTIME_REQUIRED' in plan.body
    assert 'ON CONFLICT' not in plan.body and 'DO UPDATE' not in plan.body
    assert 'setval(' not in plan.body and 'nextval(' not in plan.body
    assert plan.body.count(' RESTART WITH 2;') == 4
    assert 'COMMIT;' not in p.render(plan)


def test_approved_sources_cannot_be_silently_changed(config, monkeypatch):
    original = Path.read_text
    def changed(path, *args, **kwargs):
        text = original(path, *args, **kwargs)
        if path.name == 'b2b_0002_analyze.py': return text + '\n# changed\n'
        return text
    monkeypatch.setattr(Path, 'read_text', changed)
    with pytest.raises(ValueError): p.build_plan(raw(config))


def test_direct_compiler_cannot_replace_approved_upgrade_source():
    captured, _ = p.capture()
    first = captured[0]
    malicious = ((first[0], first[1], first[2] + '\n# unapproved change\n'), *captured[1:])
    with pytest.raises(ValueError): p.compile_schema(malicious)


@pytest.mark.parametrize('key,value', [('role', 'ui47_app'), ('session_role', 'ui47_app'),
    ('database', 'industrial_predict_dev'), ('database_oid', 16384),
    ('cluster_identifier', '7697614558579179559'), ('development_instance', p.launch.DEV_INSTANCE), ('ssl', False)])
def test_real_launcher_rejects_dev_observations_on_synthetic_catalog(config, key, value):
    from test_launch import Catalog
    connection = Catalog(config)
    p.launch.qualify(connection, config)  # Existing full real guard, simulated SELECTs.
    connection.identity[key] = value
    with pytest.raises(ValueError): p.launch.qualify(connection, config)


def test_cli_cannot_launch_execute_or_emit_partial_sql_on_failed_approval(config, monkeypatch, capsys):
    settings = p.launch.Settings(raw(config))
    monkeypatch.setattr(p.launch, 'load_settings', Mock(return_value=settings))
    assert p.cli(['schema', '--config', 'synthetic', '--commit']) == 2
    output = capsys.readouterr()
    assert output.out == '' and output.err == 'ISOLATED_PROVISION_PREPARATION_FAILED; no SQL emitted\n'
    with pytest.raises(SystemExit): p.cli(['execute', '--config', 'synthetic'])
    assert p.cli(['schema', '--config', 'synthetic']) == 0
    output = capsys.readouterr()
    assert '\nROLLBACK;\n' in output.out and '\nCOMMIT;\n' not in output.out
