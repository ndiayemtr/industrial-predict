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


def invitation_sql():
    from alembic import op
    from app.invitation_activation import SOURCE_REVISION, REVISION, grants
    cfg = alembic_config()
    cfg.attributes['rbac03_schema_explicit'] = True
    def render_only(connection):
        policy.require(op.get_context().as_sql is True)
    cfg.attributes['rbac03_schema_identity_guard'] = render_only
    output = io.StringIO()
    cfg.output_buffer = output
    with redirect_stdout(output):
        command.upgrade(cfg, SOURCE_REVISION + ':' + REVISION, sql=True)
    # Rendering only. The persistent path below uses Alembic + the same grants
    # in a controlled transaction; no review ROLLBACK file is rewritten.
    rendered = output.getvalue().replace('\r\n', '\n').rstrip()
    policy.require(rendered.startswith('BEGIN;') and rendered.endswith('COMMIT;'))
    return (rendered[:-len('COMMIT;')] + '\n-- Separately approved column/sequence ACL delta:\n'
            + ';\n'.join(grants()) + ';\n\nROLLBACK;\n')


def migrate_invitations(config):
    from app import invitation_activation as invitation
    sql = invitation_sql()
    reviewed_paths = ('backend/auth_mvp_migrations/versions/inv_0001_company_invitations.py',
        'backend/auth_mvp_migrations/env.py', 'backend/app/models/company_invitation.py',
        'backend/app/models/invitation_identity.py', 'backend/app/invitation_activation.py',
        'backend/app/auth_mvp.py', 'backend/app/company_permission_plan.py', 'infra/development/auth_mvp.py')
    def sources():
        return {path: manage.b2b.digest((manage.REPO / path).read_bytes()) for path in reviewed_paths}
    reviewed_sources = sources()
    plan = {'operation': 'rbac03-invitations', 'destination': manage.b2b.policy()['destination'],
            'from': invitation.SOURCE_REVISION, 'to': invitation.REVISION,
            'sql_sha256': manage.b2b.digest(sql.encode()), 'source_sha256': reviewed_sources}
    print(sql)
    print(json.dumps(plan))
    confirm('MIGRATE-RBAC03', plan)
    policy.require(sources() == reviewed_sources)
    owner = engine(config, 'migrator')
    try:
        with owner.begin() as c:
            def guard(connection):
                identity(connection, config, 'migrator', revision=invitation.SOURCE_REVISION)
                invitation.before(connection)
            guard(c)
            cfg = alembic_config()
            cfg.attributes.update(connection=c, auth_mvp_dev_config=config,
                rbac03_schema_explicit=True, rbac03_schema_identity_guard=guard)
            policy.require(sources() == reviewed_sources)
            command.upgrade(cfg, invitation.REVISION)
            for statement in invitation.grants():
                c.execute(text(statement))
            identity(c, config, 'migrator', revision=invitation.REVISION)
            invitation.after(c)
            for table in invitation.NEW_TABLES:
                policy.require(c.exec_driver_sql('SELECT count(*) FROM public.' + table).scalar_one() == 0)
        # Independent read-only inspection. Failure never triggers an apply retry.
        with owner.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY')
            identity(c, config, 'migrator', revision=invitation.REVISION)
            invitation.after(c)
        return {'revision': invitation.REVISION, 'committed': True, 'independently_verified': True}
    finally:
        owner.dispose()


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


def prepare_app(config, *, companies_update=False, invitations_storage=False, invitation_factory=None,
                permissions_storage=False, permissions_management=False, p101_recipe=None, p101_recipe_sha256=None, platform_admin=False,
                ingestion=False, ingestion_management=False, sensors_write=False):
    policy.require(type(sensors_write) is bool and (not sensors_write or permissions_storage))
    policy.require(type(ingestion) is bool)
    policy.require(type(ingestion_management) is bool and (not ingestion_management or ingestion))
    policy.require((p101_recipe is None) == (p101_recipe_sha256 is None))
    provenance = None
    if p101_recipe is not None:
        policy.require(permissions_storage)
        from app.services.p101_recipe_provenance import ThermalRecipeVerifier
        provenance = ThermalRecipeVerifier(p101_recipe, p101_recipe_sha256)
    policy.require(type(companies_update) is bool)
    policy.require(type(invitations_storage) is bool and (not invitations_storage or companies_update))
    policy.require(invitation_factory is None or (invitations_storage and callable(invitation_factory)))
    policy.require(type(permissions_storage) is bool and (not permissions_storage
        or invitations_storage and callable(invitation_factory)))
    policy.require(type(permissions_management) is bool and (not permissions_management or permissions_storage))
    from app import invitation_activation as invitation
    from app.company_permission_plan import REVISION as companies_revision, postcondition_sql
    expected_revision = invitation.REVISION if invitations_storage else companies_revision if companies_update else policy.REVISION
    if permissions_storage:
        from app import permissions_management_activation as permission_contract
        expected_revision = permission_contract.REVISION
    settings = manage.load_local_auth_settings(config)  # same professional-local HTTPS settings
    sql_engine = engine(config, 'app')
    try:
        def qualify(c):
            proof = identity(c, config, 'app', revision=expected_revision)
            policy.check_schema(c, invitation_support=invitations_storage)
            policy.check_rights(c, invitation_support=invitations_storage)
            if permissions_storage:
                permission_contract.qualify(c)
            elif invitations_storage:
                invitation.after(c)
            elif companies_update:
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
            **({'sensors_write': True} if sensors_write else {}),
            **({'ingestion': True} if ingestion else {}),
            **({'ingestion_management': True} if ingestion_management else {}),
            **({'platform_admin': True} if platform_admin else {}),
            build=manage.REPO/'frontend/dist/industrial-predict-ui-local-auth/browser', locking='postgresql', invitations=invitation_factory,
            **({'permissions_management': True} if permissions_management else {}),
            **({'provenance_verifier': provenance} if provenance is not None else {}))
        return app, settings
    except Exception:
        sql_engine.dispose()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'migrate', 'bootstrap', 'serve', 'plan-invitations', 'migrate-invitations'))
    parser.add_argument('--config', required=True)
    parser.add_argument('--companies-update', action='store_true',
                        help='Serve only the separately migrated AUTH-PERM-02 revision and exact company ACL')
    parser.add_argument('--invitations-storage', action='store_true',
                        help='Qualify the approved invitation schema/ACL only; no issuer, delivery or delegation activation')
    parser.add_argument('--invitations-enabled', action='store_true',
                        help='Explicit approved reader invitation/registration binding with private SMTP')
    parser.add_argument('--permissions-management', action='store_true',
                        help='Explicit separately qualified RBAC-04.2 administration; never applies SQL or grants')
    parser.add_argument('--permissions-storage', action='store_true',
                        help='Qualify the RBAC-04.2 SQL contract without activating administration routes')
    parser.add_argument('--p101-recipe-manifest', help='Reviewed synthetic recipe manifest; never a physical-data attestation')
    parser.add_argument('--p101-recipe-sha256', help='Explicit approved SHA-256 of the exact recipe manifest')
    parser.add_argument('--company-id', type=int)
    parser.add_argument('--company-name')
    parser.add_argument('--company-code')
    parser.add_argument('--email')
    parser.add_argument('--platform-admin', action='store_true', help='Explicit qualified platform extension; never provisions an account or grant')
    parser.add_argument('--ingestion', action='store_true', help='Explicit qualified ING-01.2 channel; never migrates or provisions')
    parser.add_argument('--ingestion-management', action='store_true', help='Explicit qualified professional ING-01.2-B source management')
    parser.add_argument('--role', choices=('reader', 'technician', 'company_admin'))
    parser.add_argument('--permission', action='append', choices=('companies:read', 'assets:read',
                        'measurements:read', 'predictions:read', 'memberships:manage'))
    args = parser.parse_args()
    if args.ingestion and args.action != 'serve':
        parser.error('--ingestion requires serve')
    if args.ingestion_management and (args.action!='serve' or not args.ingestion):
        parser.error('--ingestion-management requires serve --ingestion')
    if args.companies_update and args.action != 'serve':
        parser.error('--companies-update is available only for serve; it never applies a migration or grant')
    if args.invitations_storage and (args.action != 'serve' or not args.companies_update):
        parser.error('--invitations-storage requires serve --companies-update; it never applies SQL or enables invitations')
    if args.invitations_enabled and (args.action != 'serve' or not args.invitations_storage or not args.companies_update):
        parser.error('--invitations-enabled requires serve --companies-update --invitations-storage')
    if args.permissions_storage and (args.action != 'serve' or not args.invitations_enabled):
        parser.error('--permissions-storage requires serve and all three existing RBAC-03 options')
    if args.permissions_management and (args.action != 'serve' or not args.permissions_storage):
        parser.error('--permissions-management requires serve --permissions-storage')
    if ((args.p101_recipe_manifest is None) != (args.p101_recipe_sha256 is None)
            or args.p101_recipe_manifest is not None and (args.action != 'serve' or not args.permissions_storage)):
        parser.error('P101 recipe requires both manifest and SHA-256, serve and --permissions-storage')
    if args.platform_admin and (args.action != 'serve' or not args.permissions_management):
        parser.error('--platform-admin requires serve and the qualified permissions-management storage')
    if args.action != 'bootstrap' and any((args.company_id is not None, args.company_name,
                                        args.company_code, args.email, args.role, args.permission)):
        parser.error('Bootstrap arguments are available only for bootstrap')
    config = manage.load_config(args.config)
    if args.action == 'plan':
        print(migration_sql())
    elif args.action == 'plan-invitations':
        print(invitation_sql())
    elif args.action == 'migrate-invitations':
        print(json.dumps(migrate_invitations(config)))
    elif args.action == 'migrate':
        print(json.dumps(migrate(config)))
    elif args.action == 'bootstrap':
        print(json.dumps(bootstrap(config, args)))
    else:
        import uvicorn
        invitation_factory = None
        if args.permissions_storage:
            from app import permissions_management_activation as permission_contract
            confirm('SERVE-RBAC042', {'operation': 'professional-permission-administration',
                'revision': permission_contract.REVISION, 'permission_routes_enabled': args.permissions_management,
                'sql_sha256': manage.b2b.digest(permission_contract.review_sql().encode())})
        if args.invitations_enabled:
            from app.invitation_activation import REVISION, after
            bound_revision = permission_contract.REVISION if args.permissions_storage else REVISION
            bound_guard = permission_contract.qualify if args.permissions_storage else after
            confirm('SERVE-RBAC03', {'operation': 'reader-invitations-registration', 'revision': bound_revision,
                'sql_sha256': manage.b2b.digest(invitation_sql().encode())})
            def invitation_factory(runtime, login):
                from app.api.routes.company_invitations import bind_smtp_invitations
                from app.smtp_private import load_smtp_config
                def storage_guard(db):
                    connection = db.connection()
                    identity(connection, config, 'app', revision=bound_revision)
                    bound_guard(connection)
                return bind_smtp_invitations(runtime, login, storage_guard=storage_guard,
                    smtp_config=load_smtp_config(), expected_origin='https://127.0.0.1:4443', enabled=True)
        if args.platform_admin:
            confirm('SERVE-ADMIN01', {'operation':'platform-administration','revision':'admin_0001'})
        manage.free_port(4443)
        app, settings = prepare_app(config, companies_update=args.companies_update,
            **({'ingestion': True} if args.ingestion else {}),
            **({'ingestion_management': True} if args.ingestion_management else {}),
            **({'platform_admin': True} if args.platform_admin else {}),
            invitations_storage=args.invitations_storage, invitation_factory=invitation_factory,
            **({'permissions_storage': True, 'permissions_management': args.permissions_management} if args.permissions_storage else {}),
            **({'p101_recipe': args.p101_recipe_manifest, 'p101_recipe_sha256': args.p101_recipe_sha256}
               if args.p101_recipe_manifest is not None else {}))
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
