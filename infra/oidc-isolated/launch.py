"""Explicit future isolated auth-only launcher; inert on import. No provisioning."""
import argparse
from contextlib import asynccontextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import uuid

REPO = Path(__file__).resolve().parents[2]
for directory in (REPO / 'backend', REPO / 'infra' / 'development'):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from starlette.concurrency import run_in_threadpool

from app.b2b_runtime import install_google_b2b
from app.core.b2b_browser import BrowserAuthProfile
from app.core.database_runtime import SqlRuntime
from app.core.oidc_client import PERSONAL_DOMAINS, _domain
from app.core.oidc_config import OidcConfig
import isolated_catalog as catalog

PRIVATE_ROOT = Path('D:/IndustrialPredict-OIDC-Isolated')
LEGACY_PRIVATE_ROOT = Path('D:/integration/industrial-predict/oidc-isolated')
DEV_ROOT = Path('D:/integration/industrial-predict/development')
PRIVATE_FILES = frozenset(('config.json', 'postgres-ca.pem', 'postgres-app-password.txt',
                          'google-client-secret.txt', 'identity.json'))
ORIGIN = 'https://localhost:4443'
DB_FIXED = {'host': '127.0.0.1', 'port': 55444, 'name': 'industrial_predict_oidc_isolated',
            'cluster_name': 'industrial-predict-oidc-isolated', 'server_version_num': 170010,
            'role': catalog.APP, 'owner': catalog.MIGRATOR, 'lock_owner': catalog.LOCK_OWNER}
DEV_CLUSTERS = frozenset(('7697614558579179559', '7673083456081215526'))
DEV_INSTANCE = 'fb3284bd-fb7b-4c22-b620-96a1564b1d0c'


def require(value):
    if not value:
        raise ValueError('ISOLATED_AUTH_CONFIGURATION_REJECTED')


def private_file(name):
    require(type(name) is str and name in PRIVATE_FILES)
    path = PRIVATE_ROOT / name
    require(PRIVATE_ROOT.is_absolute() and not PRIVATE_ROOT.is_relative_to(REPO)
            and not PRIVATE_ROOT.is_relative_to(DEV_ROOT)
            and not PRIVATE_ROOT.is_relative_to(LEGACY_PRIVATE_ROOT))
    require(path.resolve(strict=True) == path and path.is_file())
    return path


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def validate(raw):
    require(type(raw) is bytes and 0 < len(raw) <= 65536)
    c = json.loads(raw, object_pairs_hook=unique)
    require(type(c) is dict and set(c) == {'format', 'profile', 'origin', 'backend', 'database', 'tls', 'oidc', 'approved_domains'})
    require(c['format'] == 'oidc-isolated-auth-v1' and c['profile'] == 'auth-only' and c['origin'] == ORIGIN)
    require(type(c['backend']) is dict and c['backend'] == {'host': '127.0.0.1', 'port': 8002}
            and type(c['backend']['port']) is int)
    d = c['database']
    require(type(d) is dict and set(d) == set(DB_FIXED) | {'oid', 'cluster_identifier', 'instance_id'})
    require(all(type(d[k]) is type(v) and d[k] == v for k, v in DB_FIXED.items()))
    require(type(d['oid']) is int and 0 < d['oid'] <= 4294967295 and d['oid'] != 16384)
    cluster = d['cluster_identifier']
    require(type(cluster) is str and re.fullmatch(r'[1-9][0-9]{0,19}', cluster)
            and int(cluster) <= 18446744073709551615 and cluster not in DEV_CLUSTERS)
    instance = d['instance_id']
    require(type(instance) is str and str(uuid.UUID(instance)) == instance and instance != DEV_INSTANCE
            and uuid.UUID(instance).int != 0)
    tls = c['tls']
    require(type(tls) is dict and set(tls) == {'sslmode', 'ca_sha256'} and tls['sslmode'] == 'verify-full'
            and type(tls['ca_sha256']) is str and re.fullmatch('[0-9a-f]{64}', tls['ca_sha256']))
    require(type(c['oidc']) is dict and type(c['oidc'].get('signature_algorithms')) is list)
    oidc = OidcConfig.model_validate({**c['oidc'], 'signature_algorithms': tuple(c['oidc']['signature_algorithms'])})
    require(oidc.issuer == 'https://accounts.google.com' and oidc.signature_algorithms == ('RS256',)
            and oidc.callback_url == ORIGIN + '/auth/oidc/google/callback'
            and oidc.deployment_mode == 'development' and not oidc.allow_http_loopback_callback)
    domains = c['approved_domains']
    require(type(domains) is list and 0 < len(domains) <= 64 and all(_domain(v) and v not in PERSONAL_DOMAINS for v in domains)
            and len(set(domains)) == len(domains))
    require(not any(key.upper().startswith('PG') for key in os.environ))
    return c, oidc


@dataclass(frozen=True, repr=False)
class Settings:
    raw: bytes

    def check(self):
        c, oidc = validate(self.raw)
        require(private_file('config.json').read_bytes() == self.raw)
        ca = private_file('postgres-ca.pem')
        require(hashlib.sha256(ca.read_bytes()).hexdigest() == c['tls']['ca_sha256'])
        # Also reject an invalid/expired/non-CA certificate before engine creation.
        from cryptography import x509
        from datetime import datetime, timezone
        cert = x509.load_pem_x509_certificate(ca.read_bytes())
        require(cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
                and cert.not_valid_before_utc <= datetime.now(timezone.utc) < cert.not_valid_after_utc)
        return c, oidc


def load_settings(filename):
    # Reject DEV/repository/aliases BEFORE opening the supplied path.
    supplied = Path(filename)
    require(supplied.is_absolute() and not supplied.is_relative_to(LEGACY_PRIVATE_ROOT)
            and not supplied.is_relative_to(DEV_ROOT) and supplied == PRIVATE_ROOT / 'config.json')
    raw = private_file('config.json').read_bytes()
    settings = Settings(raw)
    settings.check()
    return settings


def secret(name, *, sql=False):
    value = private_file(name).read_text(encoding='utf-8').removesuffix('\n')
    require(re.fullmatch(r'[0-9a-f]{64}' if sql else r'[!-~]{1,4096}', value) is not None)
    return value


IDENTITY_SQL = """SELECT current_database() AS database, current_user AS role,
    session_user AS session_role, current_setting('server_version_num')::integer AS version,
    current_setting('cluster_name') AS cluster_name,
    current_setting('app.oidc_isolated_instance_id',true) AS instance_id,
    current_setting('app.development_instance_id',true) AS development_instance,
    (SELECT oid FROM pg_database WHERE datname=current_database()) AS database_oid,
    (SELECT system_identifier::text FROM pg_control_system()) AS cluster_identifier,
    (SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()) AS ssl"""


def qualify(connection, c):
    observed = dict(connection.execute(text(IDENTITY_SQL)).mappings().one())
    d = c['database']
    expected = {'database': d['name'], 'role': catalog.APP, 'session_role': catalog.APP,
                'version': d['server_version_num'], 'cluster_name': d['cluster_name'],
                'instance_id': d['instance_id'], 'database_oid': d['oid'],
                'cluster_identifier': d['cluster_identifier'], 'ssl': True}
    require(all(type(observed[k]) is type(v) and observed[k] == v for k, v in expected.items())
            and observed['development_instance'] in (None, '')
            and observed['cluster_identifier'] not in DEV_CLUSTERS)
    catalog.inspect_schema(connection)


def prepare_app(settings):
    require(type(settings) is Settings)
    c, oidc = settings.check()
    password = secret('postgres-app-password.txt', sql=True)
    secret('google-client-secret.txt')
    url = URL.create('postgresql+psycopg', username=catalog.APP, password=password,
                     host=c['database']['host'], port=c['database']['port'], database=c['database']['name'])
    engine = create_engine(url, echo=False, hide_parameters=True, poolclass=NullPool,
        connect_args={'sslmode': 'verify-full', 'sslrootcert': str(private_file('postgres-ca.pem')),
                      'connect_timeout': 3, 'gssencmode': 'disable',
                      'options': '-c search_path=public -c timezone=UTC'})
    password = None
    sql = None
    try:
        sql = SqlRuntime(engine, sessionmaker(bind=engine, autoflush=False, autocommit=False))
        @asynccontextmanager
        async def lifespan(app):
            try:
                yield
            finally:
                sql.dispose()
        app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
        app.state.sql_runtime = sql

        def guard(candidate):
            require(candidate is sql and app.state.sql_runtime is sql and not sql._closed
                    and not engine.echo and engine.hide_parameters and not engine.logger.isEnabledFor(10))
            current, _ = settings.check()  # Config/CA/ambient drift fails closed.
            with engine.connect() as connection:
                try:
                    connection.exec_driver_sql('SET TRANSACTION READ ONLY')
                    connection.exec_driver_sql("SET LOCAL statement_timeout = '15s'")
                    connection.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
                    qualify(connection, current)
                finally:
                    connection.exec_driver_sql('ROLLBACK')
            secret('google-client-secret.txt')

        @app.middleware('http')
        async def qualify_every_request(request, call_next):
            try:
                await run_in_threadpool(guard, sql)
            except Exception:
                return JSONResponse({'detail': 'B2B_RUNTIME_UNAVAILABLE'}, status_code=503,
                                    headers={'Cache-Control': 'no-store'})
            return await call_next(request)

        install_google_b2b(app, sql=sql, config=oidc, approved_domains=tuple(c['approved_domains']),
            client_secret_loader=lambda: secret('google-client-secret.txt'), browser_profile=BrowserAuthProfile(ORIGIN, guard))
        return app
    except BaseException:
        if sql is not None:
            sql.dispose()
        else:
            engine.dispose()
        raise


def run(settings):
    app = prepare_app(settings)  # Full read-only qualification before uvicorn.
    try:
        import uvicorn
        uvicorn.run(app, host='127.0.0.1', port=8002, access_log=False, log_level='warning',
                    proxy_headers=True, forwarded_allow_ips='127.0.0.1')
    finally:
        if not app.state.sql_runtime._closed:
            # Uvicorn may fail before entering lifespan (e.g. bind failure).
            # Use the installed lifespan so BOTH SQL and Google transport close.
            import asyncio
            async def close_unstarted():
                async with app.router.lifespan_context(app):
                    pass
            asyncio.run(close_unstarted())


def cli(argv=None):
    parser = argparse.ArgumentParser(description='Explicit isolated auth-only runtime; no provisioning')
    parser.add_argument('action', choices=('run',))
    parser.add_argument('--profile', choices=('oidc-isolated',), required=True)
    parser.add_argument('--config', required=True)
    args = parser.parse_args(argv)
    try:
        run(load_settings(args.config))
        return 0
    except Exception:
        print('ISOLATED_AUTH_START_FAILED; no fallback', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(cli())
