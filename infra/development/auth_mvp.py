"""Explicit professional-local MVP: plan, approved Alembic migration, bootstrap, serve.

Same DEV, Angular build, API routes and professional session store. No historical
B2B evidence/intention is read, rewritten or accepted as activation authority.
"""
import argparse
from contextlib import redirect_stdout
import getpass
import io
import json
import logging
from pathlib import Path
import sys
import warnings

import manage

sys.path.insert(0, str(manage.REPO / 'backend'))
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool
from app import auth_mvp as policy


def confirm(action, plan):
    policy.require(sys.stdin.isatty() and sys.stdout.isatty())
    token = action + ' ' + manage.b2b.digest(manage.b2b.canonical(plan))
    print('Approbation administrative limitée à cette opération. Saisir exactement : ' + token)
    policy.require(input('Confirmation : ') == token)


def alembic_config():
    cfg = Config()
    backend = manage.REPO / 'backend'
    cfg.set_main_option('script_location', str(backend / 'auth_mvp_migrations'))
    cfg.set_main_option('path_separator', 'newline')
    cfg.set_main_option('version_locations', '\n'.join(str(backend / p) for p in
        ('migrations/versions', 'general_migrations/versions', 'auth_mvp_migrations/versions')))
    cfg.attributes['auth_mvp_explicit'] = True
    return cfg


def migration_sql():
    output = io.StringIO()
    cfg = alembic_config()
    cfg.output_buffer = output
    with redirect_stdout(output):
        command.upgrade(cfg, policy.BASE_REVISION + ':' + policy.REVISION, sql=True)
    return output.getvalue()


def identity(connection, config, role, *, revision):
    proof = manage.inspect_connection(connection, config, role, expected_revision=revision)
    cluster = connection.exec_driver_sql('SELECT system_identifier::text FROM pg_catalog.pg_control_system()').scalar_one()
    ssl = connection.exec_driver_sql('SELECT ssl FROM pg_catalog.pg_stat_ssl WHERE pid=pg_backend_pid()').scalar_one()
    policy.require(cluster == config['cluster_identifier'] and ssl is True)
    policy.require(connection.exec_driver_sql("SELECT nspowner::regrole::text FROM pg_catalog.pg_namespace WHERE nspname='public'").scalar_one() == 'ui47_migrator')
    return proof


def engine(config, role):
    args = manage.runtime_connect_args(config)  # existing pinned DEV inventory + verify-full CA
    result = create_engine(manage.db_url(config, role), connect_args=args, echo=False,
                           hide_parameters=True, poolclass=NullPool)
    if result.echo or not result.hide_parameters or result.logger.isEnabledFor(logging.DEBUG):
        result.dispose()
        raise ValueError('MVP_UNSAFE_LOGGING')
    return result


def migrate(config):
    sql = migration_sql()
    plan = {'operation': 'auth-mvp-alembic', 'destination': manage.b2b.policy()['destination'],
            'from': policy.BASE_REVISION, 'to': policy.REVISION,
            'sql_sha256': manage.b2b.digest(sql.encode())}
    print(sql)
    print(json.dumps(plan))
    confirm('MIGRATE-AUTH-MVP', plan)
    owner = engine(config, 'migrator')
    try:
        with owner.begin() as c:
            identity(c, config, 'migrator', revision=policy.BASE_REVISION)
            c.exec_driver_sql("SET LOCAL lock_timeout='5s'")
            c.exec_driver_sql("SET LOCAL statement_timeout='30s'")
            c.exec_driver_sql('SET LOCAL search_path TO public,pg_catalog')
            policy.require(not {'local_credentials', 'local_login_buckets'} & set(inspect(c).get_table_names(schema='public')))
            policy.check_schema(c, include_local=False)
            cfg = alembic_config()
            cfg.attributes['connection'] = c
            cfg.attributes['auth_mvp_dev_config'] = config
            command.upgrade(cfg, policy.REVISION)
            identity(c, config, 'migrator', revision=policy.REVISION)
            policy.check_schema(c)
            policy.check_rights(c)
        return {'revision': policy.REVISION, 'committed': True}
    finally:
        owner.dispose()


def bootstrap(config, args):
    from app.local_auth import hash_password, normalize_email
    email = normalize_email(args.email)
    plan = {'operation': 'auth-mvp-bootstrap', 'destination': manage.b2b.policy()['destination'],
            'email': email, 'company_id': args.company_id, 'company_name': args.company_name,
            'company_code': args.company_code, 'role': args.role, 'permissions': sorted(set(args.permission or []))}
    policy.require(args.role is not None and args.permission)
    print(json.dumps(plan))
    confirm('BOOTSTRAP-AUTH-MVP', plan)
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        password = getpass.getpass('Mot de passe (15 à 128 caractères) : ')
        confirmation = getpass.getpass('Confirmer le mot de passe : ')
    policy.require(password == confirmation)
    password_hash = hash_password(password)
    password = confirmation = None
    owner = engine(config, 'migrator')
    try:
        with Session(owner, autoflush=False) as db, db.begin():
            c = db.connection()
            identity(c, config, 'migrator', revision=policy.REVISION)
            c.exec_driver_sql("SET LOCAL lock_timeout='5s'")
            c.exec_driver_sql("SET LOCAL statement_timeout='15s'")
            c.exec_driver_sql('SET LOCAL search_path TO public,pg_catalog')
            policy.check_schema(c)
            policy.check_rights(c)
            result = policy.provision(db, email=email, password_hash=password_hash,
                company_id=args.company_id, company_name=args.company_name, company_code=args.company_code,
                role=args.role, permissions=args.permission)
        return result
    finally:
        owner.dispose()


def prepare_app(config, *, companies_update=False):
    policy.require(type(companies_update) is bool)
    from app.company_permission_plan import REVISION as companies_revision, postcondition_sql
    expected_revision = companies_revision if companies_update else policy.REVISION
    settings = manage.load_local_auth_settings(config)  # same professional-local HTTPS settings
    sql_engine = engine(config, 'app')
    try:
        def qualify(c):
            proof = identity(c, config, 'app', revision=expected_revision)
            policy.check_schema(c)
            policy.check_rights(c)
            if companies_update:
                c.execute(text(postcondition_sql()))
            return {**proof, 'runtime_mode': manage.PROFESSIONAL_LOCAL, 'business_routes_enabled': True}
        app = manage._runtime_app(config, sql_engine, mode=manage.PROFESSIONAL_LOCAL, inspector=qualify)
        sql = app.state.sql_runtime
        def guard(candidate):
            policy.require(candidate is sql and not sql._closed and sql.engine is sql_engine
                           and manage.load_local_auth_settings(config) == settings)
            app.state.development_identity()
        from app.core.b2b_browser import BrowserAuthProfile
        from app.local_auth_runtime import install_local_professional
        install_local_professional(app, sql=sql, profile=BrowserAuthProfile(settings['origin'], guard),
            build=manage.REPO/'frontend/dist/industrial-predict-ui-local-auth/browser', locking='postgresql')
        return app, settings
    except Exception:
        sql_engine.dispose()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'migrate', 'bootstrap', 'serve'))
    parser.add_argument('--config', required=True)
    parser.add_argument('--companies-update', action='store_true',
                        help='Serve only the separately migrated AUTH-PERM-02 revision and exact company ACL')
    parser.add_argument('--company-id', type=int)
    parser.add_argument('--company-name')
    parser.add_argument('--company-code')
    parser.add_argument('--email')
    parser.add_argument('--role', choices=('reader', 'technician', 'company_admin'))
    parser.add_argument('--permission', action='append', choices=('companies:read', 'assets:read',
                        'measurements:read', 'predictions:read', 'memberships:manage'))
    args = parser.parse_args()
    if args.companies_update and args.action != 'serve':
        parser.error('--companies-update is available only for serve; it never applies a migration or grant')
    if args.action != 'bootstrap' and any((args.company_id is not None, args.company_name,
                                        args.company_code, args.email, args.role, args.permission)):
        parser.error('Bootstrap arguments are available only for bootstrap')
    config = manage.load_config(args.config)
    if args.action == 'plan':
        print(migration_sql())
    elif args.action == 'migrate':
        print(json.dumps(migrate(config)))
    elif args.action == 'bootstrap':
        print(json.dumps(bootstrap(config, args)))
    else:
        import uvicorn
        manage.free_port(4443)
        app, settings = prepare_app(config, companies_update=args.companies_update)
        try:
            uvicorn.run(app, host='127.0.0.1', port=4443, log_level='warning', access_log=False,
                        ssl_certfile=settings['certificate_file'], ssl_keyfile=settings['private_key_file'])
        finally:
            app.state.sql_runtime.dispose()


if __name__ == '__main__':
    try:
        main()
    except (Exception, KeyboardInterrupt):
        print('AUTH_MVP_REFUSED; no automatic retry')
        raise SystemExit(1) from None
