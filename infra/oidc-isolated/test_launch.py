"""GOOGLE-03: synthetic files/catalog, real guards and ASGI; no live services."""
import asyncio
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import Mock

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch
import isolated_catalog as catalog


@pytest.fixture(autouse=True)
def forbid_external(monkeypatch, request):
    # Windows asyncio needs its private wakeup socket pair. Construct ONLY this
    # stdlib loop before blocking connects; all application code runs afterward.
    loop = request.getfixturevalue('private_loop') if 'private_loop' in request.fixturenames else None
    if loop is not None:
        monkeypatch.setattr('asyncio.events.new_event_loop', lambda: loop)
    def forbidden(*args, **kwargs):
        pytest.fail('LIVE SQL/NETWORK/PROCESS FORBIDDEN')
    for target in ('sqlalchemy.engine.Engine.connect', 'psycopg.connect', 'psycopg.Connection.connect',
                   'socket.socket.connect', 'socket.getaddrinfo', 'subprocess.run', 'subprocess.Popen'):
        monkeypatch.setattr(target, forbidden)
    monkeypatch.setattr('uvicorn.run', forbidden)
    yield
    if loop is not None and not loop.is_closed():
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.run_until_complete(loop.shutdown_default_executor())
        loop.close()


@pytest.fixture
def private_loop():
    return asyncio.new_event_loop()


@pytest.fixture
def case(tmp_path, monkeypatch):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    monkeypatch.setattr(launch, 'PRIVATE_ROOT', tmp_path.resolve())
    for key in list(launch.os.environ):
        if key.upper().startswith('PG'):
            monkeypatch.delenv(key)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Synthetic isolated test CA')])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
        .serial_number(1).not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True).sign(key, hashes.SHA256()))
    ca = cert.public_bytes(serialization.Encoding.PEM)
    (tmp_path / 'postgres-ca.pem').write_bytes(ca)
    # Synthetic fixtures only, never deployment credentials.
    (tmp_path / 'postgres-app-password.txt').write_text('a' * 64, encoding='utf-8')
    (tmp_path / 'google-client-secret.txt').write_text('synthetic-not-a-google-credential\n', encoding='utf-8')
    config = {'format': 'oidc-isolated-auth-v1', 'profile': 'auth-only', 'origin': launch.ORIGIN,
        'backend': {'host': '127.0.0.1', 'port': 8002},
        'database': {**launch.DB_FIXED, 'oid': 42001, 'cluster_identifier': '8888888888888888888',
                     'instance_id': '10000000-0000-4000-8000-000000000001'},
        'tls': {'sslmode': 'verify-full', 'ca_sha256': hashlib.sha256(ca).hexdigest()},
        'oidc': {'issuer': 'https://accounts.google.com', 'client_id': 'synthetic-client',
            'callback_url': launch.ORIGIN + '/auth/oidc/google/callback', 'signature_algorithms': ['RS256'],
            'deployment_mode': 'development', 'allow_http_loopback_callback': False,
            'transaction_ttl_seconds': 300, 'clock_skew_seconds': 0, 'max_id_token_age_seconds': 300},
        'approved_domains': ['factory.example']}
    connection = Catalog(config)
    engine = Mock()
    engine.echo, engine.hide_parameters = False, True
    engine.logger.isEnabledFor.return_value = False
    engine.connect.return_value = connection
    factory = Mock(return_value=engine)
    monkeypatch.setattr(launch, 'create_engine', factory)
    transport = Mock(spec=httpx.BaseTransport)
    monkeypatch.setattr('httpx.HTTPTransport', Mock(return_value=transport))
    def write(value=None):
        path = tmp_path / 'config.json'
        path.write_text(json.dumps(config if value is None else value), encoding='utf-8')
        return path
    write()
    return config, write, factory, connection, transport


class Result:
    def __init__(self, value): self.value = value
    def scalar_one(self): return self.value
    def all(self): return self.value
    def scalars(self): return self
    def mappings(self): return self
    def one(self): return self.value


class Catalog:
    def __init__(self, config):
        d = config['database']
        self.identity = {'database': d['name'], 'role': catalog.APP, 'session_role': catalog.APP,
            'version': d['server_version_num'], 'cluster_name': d['cluster_name'],
            'instance_id': d['instance_id'], 'database_oid': d['oid'],
            'cluster_identifier': d['cluster_identifier'], 'ssl': True, 'development_instance': None}
        self.lock_sql = {sql: (label, expected) for label, sql, expected in catalog.lock_checks()}
        self.statements = []
        self.fault = None
        self.flip = None
        self.readonly = True
        self.rollbacks = 0
    def __enter__(self):
        self.readonly = False
        return self
    def __exit__(self, *args): pass
    def exec_driver_sql(self, sql):
        self.statements.append(sql)
        if sql == 'SET TRANSACTION READ ONLY': self.readonly = True
        elif sql == 'ROLLBACK':
            self.rollbacks += 1
            self.readonly = False
        else: assert sql in ("SET LOCAL statement_timeout = '15s'", "SET LOCAL lock_timeout = '5s'")
    def execute(self, statement, params=None):
        sql, p = str(statement), params or {}
        self.statements.append(sql)
        assert self.readonly and sql.lstrip().startswith('SELECT'), sql
        if sql == launch.IDENTITY_SQL: return Result(self.identity)
        if sql in self.lock_sql:
            label, expected = self.lock_sql[sql]
            return Result((not expected if type(expected) is bool else expected + 1) if self.fault == label else expected)
        if sql == 'SELECT current_user': return Result(self.identity['role'])
        if 'left(rolname,5)' in sql: return Result(int(self.fault == 'dev roles'))
        if 'FROM pg_catalog.pg_roles' in sql: return Result(int(self.fault != 'privileged app'))
        if 'pg_auth_members' in sql: return Result(int(self.fault == 'inherited role'))
        if 'SELECT tablename,tableowner' in sql:
            return Result([(name, catalog.MIGRATOR) for name in catalog.TABLES] + ([('unexpected', catalog.MIGRATOR)] if self.fault == 'extra table' else []))
        if 'SELECT sequencename,sequenceowner' in sql:
            return Result([(name, catalog.MIGRATOR) for name in catalog.SEQUENCES if self.fault != 'missing sequence' or name != catalog.SEQUENCES[0]])
        if 'SELECT nspowner' in sql: return Result('wrong' if self.fault == 'schema owner' else catalog.MIGRATOR)
        if 'SELECT version_num' in sql: return Result('wrong' if self.fault == 'revision' else catalog.REVISION)
        if 'relowner=' in sql: return Result(int(self.fault != 'table owner'))
        if 'SELECT a.attname' in sql:
            columns = catalog.acl.COLUMNS[p['name'].split('.')[1]]
            return Result(columns + (('unexpected',) if self.fault == 'shape' else ()))
        if 'aclexplode' in sql: return Result(int(self.fault == 'public/delegated acl'))
        if 'to_regnamespace' in sql: return Result(None if self.fault == 'missing locks' else 'b2b_lock')
        if 'has_database_privilege' in sql: value = False
        elif 'has_schema_privilege' in sql: value = "'USAGE'" in sql
        elif 'has_sequence_privilege' in sql: value = False
        elif any(fn in sql for fn in ('has_table_privilege', 'has_column_privilege', 'has_any_column_privilege')):
            table = p['name'].split('.')[1]
            if table in catalog.acl.COLUMNS:
                rights = catalog.acl.matrix(catalog.acl.CANDIDATE)[table]
                value = (p['privilege'] in rights['table'] if 'has_table_privilege' in sql
                         else p.get('column') in rights['columns'].get(p['privilege'], ()))
            else: value = table == 'alembic_version' and p['privilege'] == 'SELECT'
        else: raise AssertionError('Unexpected catalog query: ' + sql)
        selector = (p.get('name'), p.get('column'), p.get('privilege'))
        return Result(not value if self.flip == selector else value)


def load(case): return launch.load_settings(str(case[1]()))


def test_closed_configuration_and_exact_loopback_engine(case):
    settings = load(case)
    assert 'Settings' in repr(settings) and 'synthetic-client' not in repr(settings)
    assert str(launch.PRIVATE_ROOT) not in repr(settings)
    app = launch.prepare_app(settings)
    url = case[2].call_args.args[0]
    assert (url.host, url.port, url.database, url.username) == ('127.0.0.1', 55444, 'industrial_predict_oidc_isolated', catalog.APP)
    options = case[2].call_args.kwargs
    assert options['echo'] is False and options['hide_parameters'] is True
    assert options['poolclass'] is launch.NullPool
    assert options['connect_args']['sslmode'] == 'verify-full'
    assert options['connect_args']['gssencmode'] == 'disable'
    assert case[3].rollbacks == 1
    assert app.state.b2b_auth_runtime.sql is app.state.sql_runtime
    assert not hasattr(app.state, 'b2b_runtime')
    case[4].handle_request.assert_not_called()
    app.state.sql_runtime.dispose()


@pytest.mark.parametrize('section,key,value', [
    (None, 'format', 'dev-b2b-policy-v1'), (None, 'profile', 'b2b-preparation'),
    (None, 'origin', 'http://localhost:4443'), (None, 'origin', 'https://other.test'),
    ('backend', 'host', '0.0.0.0'), ('backend', 'port', 8001), ('backend', 'port', 8000),
    ('database', 'host', 'localhost'), ('database', 'host', '127.0.0.2'),
    ('database', 'port', 5434), ('database', 'port', 5433), ('database', 'port', 55432), ('database', 'port', 55443),
    ('database', 'port', '55444'), ('database', 'name', 'industrial_predict_dev'),
    ('database', 'cluster_name', 'industrial-predict-development'), ('database', 'oid', 16384),
    ('database', 'oid', True), ('database', 'cluster_identifier', '7697614558579179559'),
    ('database', 'cluster_identifier', '7673083456081215526'), ('database', 'cluster_identifier', '0'),
    ('database', 'instance_id', launch.DEV_INSTANCE), ('database', 'role', 'ui47_app'),
    ('database', 'owner', 'ui47_migrator'), ('database', 'lock_owner', 'ui47_b2b_lock_owner'),
    ('database', 'server_version_num', 170009), ('tls', 'sslmode', 'require'),
    ('tls', 'ca_sha256', '0' * 64), ('oidc', 'issuer', 'https://other.test'),
    ('oidc', 'callback_url', 'https://other.test/auth/oidc/google/callback'),
    ('oidc', 'signature_algorithms', ['HS256']), ('oidc', 'allow_http_loopback_callback', True),
    (None, 'approved_domains', ['gmail.com']), (None, 'approved_domains', []),
    (None, 'database_url', 'forbidden'), ('tls', 'sslrootcert', 'forbidden'),
])
def test_rejects_dev_incoherence_and_unknown_fields_before_engine(case, section, key, value):
    config = copy.deepcopy(case[0])
    (config if section is None else config[section])[key] = value
    path = case[1](config)
    with pytest.raises((ValueError, TypeError)):
        launch.load_settings(str(path))
    case[2].assert_not_called()


@pytest.mark.parametrize('path', [str(launch.DEV_ROOT / 'config.json'), str(launch.REPO / 'config.json'), 'config.json',
                                  'D:/integration/industrial-predict/oidc-isolated/../development/config.json'])
def test_refuses_wrong_configuration_path_before_read(case, monkeypatch, path):
    def no_read(*args, **kwargs): raise AssertionError('Must reject before reading')
    monkeypatch.setattr(Path, 'read_bytes', no_read)
    with pytest.raises(ValueError): launch.load_settings(path)
    case[2].assert_not_called()


def test_duplicates_ambient_pg_invalid_ca_secrets_and_config_drift(case, monkeypatch):
    path = case[1]()
    path.write_text('{"format":1,"format":2}', encoding='utf-8')
    with pytest.raises(ValueError): launch.load_settings(str(path))
    settings = load(case)
    monkeypatch.setenv('PGSERVICE', 'dev')
    with pytest.raises(ValueError): settings.check()
    monkeypatch.delenv('PGSERVICE')
    path.write_bytes(path.read_bytes() + b' ')
    with pytest.raises(ValueError): settings.check()
    settings = load(case)
    secret_file = path.parent / 'postgres-app-password.txt'
    secret_file.write_text('malformed', encoding='utf-8')
    with pytest.raises(ValueError): launch.prepare_app(settings)
    case[2].assert_not_called()


@pytest.mark.parametrize('key,value', [
    ('database', 'industrial_predict_dev'), ('role', 'ui47_app'), ('session_role', 'ui47_app'),
    ('version', 170009), ('cluster_name', 'industrial-predict-development'),
    ('database_oid', 16384), ('cluster_identifier', '7697614558579179559'),
    ('cluster_identifier', '7673083456081215526'), ('instance_id', launch.DEV_INSTANCE),
    ('development_instance', launch.DEV_INSTANCE), ('ssl', False), ('ssl', 1),
])
def test_live_identity_or_tls_mismatch_is_rejected_readonly_without_serving(case, key, value):
    case[3].identity[key] = value
    with pytest.raises(Exception): launch.prepare_app(load(case))
    assert case[3].rollbacks == 1
    case[2].return_value.dispose.assert_called_once()
    case[4].handle_request.assert_not_called()


@pytest.mark.parametrize('fault', ['dev roles', 'privileged app', 'inherited role', 'extra table',
    'missing sequence', 'schema owner', 'revision', 'table owner', 'shape', 'public/delegated acl', 'missing locks',
    'lock owner', 'lock function count', 'lock schema usage', 'owner database CREATE'])
def test_schema_functions_and_acl_faults_block_mount_and_roll_back(case, fault):
    case[3].fault = fault
    with pytest.raises(Exception): launch.prepare_app(load(case))
    assert case[3].rollbacks == 1
    case[2].return_value.dispose.assert_called_once()
    case[4].handle_request.assert_not_called()


@pytest.mark.parametrize('flip', [
    ('public.local_users', 'id', 'UPDATE'), ('public.local_users', 'id', 'SELECT'),
    ('public.application_sessions', 'revoked_at', 'UPDATE'), ('public.application_sessions', 'user_id', 'INSERT'),
    ('public.oidc_transactions', None, 'DELETE'), ('public.oidc_transactions', 'nonce', 'INSERT'),
    ('public.companies', None, 'SELECT'), ('public.companies', None, 'INSERT'),
    ('public.alembic_version', None, 'UPDATE'), ('public.companies_id_seq', None, 'USAGE'),
])
def test_missing_or_excessive_privilege_blocks_launch(case, flip):
    case[3].flip = flip
    with pytest.raises(Exception): launch.prepare_app(load(case))
    assert case[3].rollbacks == 1


def test_all_existing_lock_guards_are_retained_and_only_fixed_role_identity_changes():
    old = list(catalog.locks.checks(app_access=True, columns=catalog.acl.COLUMNS))
    new = list(catalog.lock_checks())
    assert len(old) == len(new) > 200
    reverse = {catalog.APP: 'ui47_app', catalog.MIGRATOR: 'ui47_migrator', catalog.LOCK_OWNER: catalog.locks.OWNER}
    for source, isolated in zip(catalog.locks.FUNCTIONS, catalog.lock_functions(), strict=True):
        assert isolated['body'].replace(catalog.APP, 'ui47_app') == source['body']
        assert isolated['sha256'] == hashlib.sha256(isolated['body'].encode()).hexdigest()
        assert isolated['signature'] == source['signature']
        reverse[isolated['sha256']] = source['sha256']
    for (label, query, wanted), (new_label, new_query, new_wanted) in zip(old, new, strict=True):
        for isolated, source in reverse.items(): new_query = new_query.replace(isolated, source)
        assert (new_label, new_query, new_wanted) == (label, query, wanted)


def test_every_lock_check_failure_is_observed_by_the_real_guard(case):
    for label, _, _ in catalog.lock_checks():
        case[3].fault, case[3].readonly = label, True
        with pytest.raises(ValueError): catalog.inspect_acl(case[3])


def test_asgi_routes_closed_origin_checked_readiness_fresh_and_lifespan_disposed(case, private_loop):
    app = launch.prepare_app(load(case))
    assert set(app.openapi()['paths']) == {'/auth/oidc/google/start', '/auth/oidc/google/callback',
        '/api/v1/auth/readiness', '/api/v1/auth/me', '/api/v1/auth/logout'}
    async def check():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=launch.ORIGIN) as client:
                ready = await client.get('/api/v1/auth/readiness')
                assert ready.status_code == 200 and ready.json()['profile'] == 'auth-only'
                assert ready.headers['cache-control'] == 'no-store'
                assert (await client.get('/api/v1/auth/me')).status_code == 401
                assert (await client.post('/api/v1/auth/logout', headers={'Origin': launch.ORIGIN})).status_code == 401
                assert (await client.get('/auth/oidc/google/callback')).status_code == 401
                assert (await client.get('/api/v1/auth/readiness', headers={'Origin': 'https://other.test'})).status_code == 403
                for path in ('/api/v1/companies/', '/api/v1/equipments/1/predictions', '/health', '/__dev/identity', '/docs', '/openapi.json'):
                    assert (await client.get(path)).status_code == 404
                assert (await client.get('http://localhost:4443/api/v1/auth/readiness')).status_code == 503
                case[3].identity['ssl'] = False
                assert (await client.get('/api/v1/auth/readiness')).status_code == 503
    asyncio.run(check())
    assert app.state.sql_runtime._closed
    case[2].return_value.dispose.assert_called_once()
    case[4].close.assert_called_once()
    case[4].handle_request.assert_not_called()


def test_run_pins_uvicorn_and_cleans_up_without_real_start(case, monkeypatch, private_loop):
    run = Mock()
    monkeypatch.setattr('uvicorn.run', run)
    launch.run(load(case))
    assert run.call_args.kwargs == {'host': '127.0.0.1', 'port': 8002, 'access_log': False,
        'log_level': 'warning', 'proxy_headers': True, 'forwarded_allow_ips': '127.0.0.1'}
    case[2].return_value.dispose.assert_called_once()
    case[4].close.assert_called_once()


def test_bind_failure_closes_both_resources_and_does_not_retry(case, monkeypatch, private_loop):
    run = Mock(side_effect=OSError('synthetic bind failure'))
    monkeypatch.setattr('uvicorn.run', run)
    with pytest.raises(OSError): launch.run(load(case))
    run.assert_called_once()
    case[2].return_value.dispose.assert_called_once()
    case[4].close.assert_called_once()
    case[4].handle_request.assert_not_called()


@pytest.mark.parametrize('args', [[], ['run'], ['run', '--config', 'ignored'],
    ['migrate', '--profile', 'oidc-isolated', '--config', 'ignored'],
    ['run', '--profile', 'auth-only', '--config', 'ignored'],
    ['run', '--profile', 'oidc-isolated', '--config', 'ignored', '--port', '8001']])
def test_cli_requires_explicit_isolated_selection_before_config_read(case, args, monkeypatch):
    loader = Mock(side_effect=AssertionError('No private config read'))
    monkeypatch.setattr(launch, 'load_settings', loader)
    with pytest.raises(SystemExit): launch.cli(args)
    loader.assert_not_called()


def test_cli_redacts_errors_and_does_not_read_dev_or_legacy_modules(case, monkeypatch, capsys):
    import builtins
    original = builtins.__import__
    def guarded(name, *args, **kwargs):
        assert name not in ('manage', 'b2b_policy', 'b2b_qualification', 'b2b_deployment', 'app.main', 'app.core.database')
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', guarded)
    app = launch.prepare_app(load(case))
    app.state.sql_runtime.dispose()
    monkeypatch.setattr(launch, 'run', Mock(side_effect=RuntimeError('private-sensitive-value')))
    assert launch.cli(['run', '--profile', 'oidc-isolated', '--config', str(case[1]())]) == 2
    assert capsys.readouterr().err == 'ISOLATED_AUTH_START_FAILED; no fallback\n'


def test_import_has_no_config_engine_transport_or_server_side_effect(monkeypatch):
    import importlib.util
    forbidden = Mock(side_effect=AssertionError('Import must be inert'))
    monkeypatch.setattr('sqlalchemy.create_engine', forbidden)
    monkeypatch.setattr('httpx.HTTPTransport', forbidden)
    monkeypatch.setattr(Path, 'read_bytes', forbidden)
    spec = importlib.util.spec_from_file_location('_isolated_import_probe', Path(launch.__file__))
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    forbidden.assert_not_called()


@pytest.mark.parametrize('filename,value', [
    ('postgres-app-password.txt', None), ('google-client-secret.txt', None),
    ('google-client-secret.txt', ''), ('google-client-secret.txt', 'not valid'),
    ('google-client-secret.txt', 'a\nb'), ('google-client-secret.txt', 'x' * 4097),
])
def test_missing_or_invalid_secret_fails_before_engine(case, filename, value):
    settings = load(case)
    path = launch.PRIVATE_ROOT / filename
    if value is None: path.unlink()
    else: path.write_text(value, encoding='utf-8')
    with pytest.raises((ValueError, FileNotFoundError)): launch.prepare_app(settings)
    case[2].assert_not_called()


def test_coordinates_match_google02_and_example_is_intentionally_not_runnable(case):
    root = Path(launch.__file__).parent
    assert 'proxy_pass http://127.0.0.1:8002;' in (root / 'auth-only-upstream.inc').read_text()
    assert 'proxy_set_header Host "localhost:4443";' in (root / 'auth-only-upstream.inc').read_text()
    with pytest.raises(ValueError): launch.validate((root / 'config.json.example').read_bytes())
    assert launch.PRIVATE_ROOT != launch.DEV_ROOT
