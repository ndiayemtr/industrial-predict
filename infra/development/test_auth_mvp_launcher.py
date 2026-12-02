"""MVP Alembic/launcher checks, no real PostgreSQL connection or provisioning."""
from types import SimpleNamespace
from unittest.mock import Mock, MagicMock
import builtins
import sys

import pytest

import auth_mvp as launcher
from app import auth_mvp as policy


@pytest.fixture(autouse=True)
def no_external_execution(monkeypatch):
    for name in ('manage.create_engine', 'auth_mvp.create_engine', 'psycopg.connect',
                 'sqlalchemy.engine.Engine.connect', 'socket.socket.connect',
                 'socket.getaddrinfo', 'manage.subprocess.run'):
        monkeypatch.setattr(name, Mock(side_effect=AssertionError('External execution forbidden')))


def test_real_alembic_offline_plan_reuses_history_adds_only_two_tables():
    sql = launcher.migration_sql()
    assert sql.startswith('BEGIN;') and sql.rstrip().endswith('COMMIT;')
    assert sql.count('CREATE TABLE') == 2
    assert 'b2b_0002_analyze -> mvp_0001_local_auth' in sql
    assert 'CREATE TABLE local_credentials' in sql and 'CREATE TABLE local_login_buckets' in sql
    assert sql.count('CREATE INDEX ix_local_login_buckets_window_started') == 1
    assert ';;' not in sql
    assert "password_hash LIKE '$argon2id$%'" in sql
    assert "UPDATE public.alembic_version SET version_num='mvp_0001_local_auth'" in sql
    assert all(word not in sql for word in ('b2b_lock', 'DROP ', 'CREATE ROLE', 'INSERT INTO local_users'))
    for table in ('local_users', 'external_identities', 'company_memberships'):
        assert f'GRANT UPDATE (id) ON TABLE public.{table} TO ui47_app' in sql
    assert 'GRANT UPDATE (membership_id) ON TABLE public.membership_permissions' in sql
    assert 'GRANT UPDATE (password_hash)' not in sql
    assert 'WITH GRANT OPTION' not in sql


def test_repeated_offline_generation_has_no_duplicate_indexes_or_terminators():
    from app.models.local_credential import LocalLoginBucket
    assert len(LocalLoginBucket.__table__.indexes) == 1
    for _ in range(2):
        sql = launcher.migration_sql()
        indexes = [line for line in sql.splitlines() if line.startswith('CREATE INDEX ')]
        assert len(indexes) == len(set(indexes)) == 1
        grants = [line for line in sql.splitlines() if line.startswith('GRANT ')]
        assert len(grants) == len(list(policy.grant_statements()))
        assert all(line.endswith(';') and not line.endswith(';;') for line in grants)
        assert all(not line.endswith(';') for line in policy.grant_statements())


def test_native_identifier_grants_are_paired_with_non_elevated_always_guards():
    sql = launcher.migration_sql()
    assert sql.count('CREATE FUNCTION public.auth_mvp_identifier_immutable()') == 1
    assert 'SECURITY INVOKER' in sql and 'SECURITY DEFINER' not in sql
    assert 'REVOKE ALL ON FUNCTION public.auth_mvp_identifier_immutable() FROM PUBLIC;' in sql
    assert 'CREATE OR REPLACE' not in sql
    for table, column in policy.IDENTIFIERS.items():
        assert sql.count(f'CREATE TRIGGER auth_mvp_immutable_{table} ') == 1
        assert f'BEFORE UPDATE OF {column} ON public.{table}' in sql
        assert f"EXECUTE FUNCTION {policy.IDENTIFIER_FUNCTION}('{column}');" in sql
        assert f'ALTER TABLE public.{table} ENABLE ALWAYS TRIGGER auth_mvp_immutable_{table};' in sql
        assert f'GRANT UPDATE ({column}) ON TABLE public.{table} TO ui47_app;' in sql
    assert 'IS DISTINCT FROM' in policy.IDENTIFIER_BODY
    assert 'pg_catalog.to_jsonb(NEW)->TG_ARGV[0]' in policy.IDENTIFIER_BODY
    assert 'pg_catalog.to_jsonb(OLD)->TG_ARGV[0]' in policy.IDENTIFIER_BODY
    assert "ERRCODE='42501'" in policy.IDENTIFIER_BODY
    assert "MESSAGE='MVP_IDENTIFIER_IMMUTABLE'" in policy.IDENTIFIER_BODY


@pytest.mark.parametrize('typed', ['', 'wrong', None])
def test_administrative_confirmation_exact_and_no_eof_approval(monkeypatch, typed):
    monkeypatch.setattr(sys.stdin, 'isatty', lambda: True)
    monkeypatch.setattr(sys.stdout, 'isatty', lambda: True)
    def answer(_):
        if typed is None: raise EOFError()
        return typed
    monkeypatch.setattr(builtins, 'input', answer)
    with pytest.raises((ValueError, EOFError)): launcher.confirm('MIGRATE-AUTH-MVP', {'synthetic': True})


def test_exact_confirmation_supported(monkeypatch):
    monkeypatch.setattr(sys.stdin, 'isatty', lambda: True)
    monkeypatch.setattr(sys.stdout, 'isatty', lambda: True)
    plan = {'synthetic': True}
    token = 'MIGRATE-AUTH-MVP ' + launcher.manage.b2b.digest(launcher.manage.b2b.canonical(plan))
    monkeypatch.setattr(builtins, 'input', lambda _: token)
    launcher.confirm('MIGRATE-AUTH-MVP', plan)


def test_migration_requires_approval_before_engine_access(monkeypatch):
    monkeypatch.setattr(launcher, 'confirm', Mock(side_effect=ValueError('Denied')))
    new_engine = Mock(side_effect=AssertionError('Must not connect'))
    monkeypatch.setattr(launcher, 'engine', new_engine)
    with pytest.raises(ValueError): launcher.migrate({})
    new_engine.assert_not_called()


@pytest.mark.parametrize('failure', [False, True])
def test_alembic_ddl_revision_and_postchecks_share_one_transaction(monkeypatch, failure):
    engine = MagicMock()
    connection = engine.begin.return_value.__enter__.return_value
    monkeypatch.setattr(launcher, 'engine', Mock(return_value=engine))
    monkeypatch.setattr(launcher, 'confirm', Mock())
    monkeypatch.setattr(launcher, 'migration_sql', lambda: 'reviewed offline SQL')
    monkeypatch.setattr(launcher, 'identity', Mock())
    monkeypatch.setattr(launcher, 'inspect', lambda _: SimpleNamespace(get_table_names=lambda **k: []))
    monkeypatch.setattr(policy, 'check_schema', Mock())
    monkeypatch.setattr(policy, 'check_rights', Mock(side_effect=ValueError('Bad ACL') if failure else None))
    upgrade = Mock()
    monkeypatch.setattr(launcher.command, 'upgrade', upgrade)
    if failure:
        with pytest.raises(ValueError): launcher.migrate({})
        assert engine.begin.return_value.__exit__.call_args.args[0] is ValueError
    else:
        assert launcher.migrate({}) == {'revision': policy.REVISION, 'committed': True}
        assert engine.begin.return_value.__exit__.call_args.args[0] is None
    assert upgrade.call_args.args[0].attributes['connection'] is connection
    assert upgrade.call_args.args[1] == policy.REVISION
    engine.begin.assert_called_once()


def test_bootstrap_approval_precedes_password_and_database(monkeypatch):
    monkeypatch.setattr(launcher, 'confirm', Mock(side_effect=EOFError()))
    prompt = Mock(side_effect=AssertionError('Must not ask password'))
    monkeypatch.setattr(launcher.getpass, 'getpass', prompt)
    args = SimpleNamespace(email='admin@example.invalid', company_id=1, company_name=None,
                           company_code=None, role='company_admin', permission=['companies:read'])
    with pytest.raises(EOFError): launcher.bootstrap({}, args)
    prompt.assert_not_called()


def test_existing_professional_surface_gets_native_mode_explicitly(monkeypatch):
    from app import local_auth_runtime
    config = {}
    engine = MagicMock()
    settings = {'origin': 'https://127.0.0.1:4443'}
    monkeypatch.setattr(launcher.manage, 'load_local_auth_settings', lambda _: settings)
    monkeypatch.setattr(launcher, 'engine', lambda *a: engine)
    sql = SimpleNamespace(_closed=False, engine=engine)
    app = SimpleNamespace(state=SimpleNamespace(sql_runtime=sql, development_identity=Mock()))
    monkeypatch.setattr(launcher.manage, '_runtime_app', Mock(return_value=app))
    install = Mock()
    monkeypatch.setattr(local_auth_runtime, 'install_local_professional', install)
    result, _ = launcher.prepare_app(config)
    assert result is app
    assert install.call_args.kwargs['locking'] == 'postgresql'
    assert install.call_args.kwargs['build'] == launcher.manage.REPO/'frontend/dist/industrial-predict-ui-local-auth/browser'


@pytest.mark.parametrize('enabled', [False, True])
def test_company_update_profile_qualifies_exact_revision_and_acl(monkeypatch, enabled):
    from app import local_auth_runtime
    from app import company_permission_plan as companies
    engine, connection = MagicMock(), MagicMock()
    monkeypatch.setattr(launcher.manage, 'load_local_auth_settings', lambda _: {'origin': 'https://127.0.0.1:4443'})
    monkeypatch.setattr(launcher, 'engine', lambda *a: engine)
    identity = Mock(return_value={})
    monkeypatch.setattr(launcher, 'identity', identity)
    monkeypatch.setattr(policy, 'check_schema', Mock())
    monkeypatch.setattr(policy, 'check_rights', Mock())
    app = SimpleNamespace(state=SimpleNamespace(sql_runtime=SimpleNamespace(_closed=False, engine=engine)))
    def runtime(*args, **kwargs):
        proof = kwargs['inspector'](connection)
        assert proof['business_routes_enabled'] is True
        return app
    monkeypatch.setattr(launcher.manage, '_runtime_app', runtime)
    monkeypatch.setattr(local_auth_runtime, 'install_local_professional', Mock())
    launcher.prepare_app({}, companies_update=enabled)
    assert identity.call_args.kwargs['revision'] == (companies.REVISION if enabled else policy.REVISION)
    if enabled:
        assert str(connection.execute.call_args.args[0]) == companies.postcondition_sql()
    else:
        connection.execute.assert_not_called()


def test_company_update_profile_refuses_invalid_acl_before_mount(monkeypatch):
    from app import local_auth_runtime
    engine, connection = MagicMock(), MagicMock()
    monkeypatch.setattr(launcher.manage, 'load_local_auth_settings', lambda _: {})
    monkeypatch.setattr(launcher, 'engine', lambda *a: engine)
    monkeypatch.setattr(launcher, 'identity', Mock(return_value={}))
    monkeypatch.setattr(policy, 'check_schema', Mock())
    monkeypatch.setattr(policy, 'check_rights', Mock())
    connection.execute.side_effect = ValueError('ACL too wide')
    monkeypatch.setattr(launcher.manage, '_runtime_app', lambda *a, **kw: kw['inspector'](connection))
    install = Mock()
    monkeypatch.setattr(local_auth_runtime, 'install_local_professional', install)
    with pytest.raises(ValueError):
        launcher.prepare_app({}, companies_update=True)
    install.assert_not_called()
    engine.dispose.assert_called_once()


@pytest.mark.parametrize('failure', [None, 'revision', 'schema', 'acl'])
def test_rbac03_revision_requires_full_contract_before_mount_without_default_activation(monkeypatch, failure):
    from app import local_auth_runtime, invitation_activation
    engine, connection = MagicMock(), MagicMock()
    monkeypatch.setattr(launcher.manage,'load_local_auth_settings',lambda _: {'origin':'https://127.0.0.1:4443'})
    monkeypatch.setattr(launcher,'engine',lambda *args:engine)
    identity = Mock(return_value={})
    if failure == 'revision':identity.side_effect=ValueError('Unknown or wrong revision')
    monkeypatch.setattr(launcher,'identity',identity)
    schema = Mock(side_effect=ValueError('Incomplete schema') if failure=='schema' else None)
    rights = Mock(side_effect=ValueError('Incomplete ACL') if failure=='acl' else None)
    monkeypatch.setattr(policy,'check_schema',schema);monkeypatch.setattr(policy,'check_rights',rights)
    post = Mock();monkeypatch.setattr(invitation_activation,'after',post)
    app = SimpleNamespace(state=SimpleNamespace(sql_runtime=SimpleNamespace(_closed=False,engine=engine)))
    def runtime(*args,**kwargs):
        kwargs['inspector'](connection)
        return app
    monkeypatch.setattr(launcher.manage,'_runtime_app',runtime)
    mount = Mock();monkeypatch.setattr(local_auth_runtime,'install_local_professional',mount)
    if failure:
        with pytest.raises(ValueError):launcher.prepare_app({},companies_update=True,invitations_storage=True)
        mount.assert_not_called();engine.dispose.assert_called_once()
    else:
        launcher.prepare_app({},companies_update=True,invitations_storage=True)
        schema.assert_called_once_with(connection,invitation_support=True)
        rights.assert_called_once_with(connection,invitation_support=True)
        post.assert_called_once_with(connection)
        assert mount.call_args.kwargs['invitations'] is None
    assert identity.call_args.kwargs['revision'] == invitation_activation.REVISION


@pytest.mark.parametrize('arguments', [
    ['serve','--permissions-management'],
    ['plan','--permissions-management'],
    ['serve','--companies-update','--invitations-storage','--permissions-management'],
    ['serve','--permissions-storage'],
])
def test_permissions_cli_requires_all_existing_rbac03_options_before_config_access(monkeypatch, arguments):
    load=Mock(side_effect=AssertionError('No configuration access expected'))
    monkeypatch.setattr(launcher.manage,'load_config',load)
    monkeypatch.setattr(sys,'argv',['auth_mvp.py',*arguments,'--config','not-read.json'])
    with pytest.raises(SystemExit):launcher.main()
    load.assert_not_called()


def test_permissions_profile_requires_explicit_binding_before_engine_creation(monkeypatch):
    engine=Mock(side_effect=AssertionError('No engine expected'))
    monkeypatch.setattr(launcher,'engine',engine)
    with pytest.raises(ValueError):launcher.prepare_app({},permissions_management=True)
    engine.assert_not_called()


@pytest.mark.parametrize('extra', [
    ['--p101-recipe-manifest','missing.json'],
    ['--p101-recipe-sha256','0'*64],
    ['--p101-recipe-manifest','missing.json','--p101-recipe-sha256','0'*64],
])
def test_recipe_cli_requires_both_pins_and_permission_storage_before_config(monkeypatch,extra):
    load=Mock(side_effect=AssertionError('No private config access'))
    monkeypatch.setattr(launcher.manage,'load_config',load)
    monkeypatch.setattr(sys,'argv',['auth_mvp.py','serve','--config','not-read.json',*extra])
    with pytest.raises(SystemExit):launcher.main()
    load.assert_not_called()


@pytest.mark.parametrize('failure',[False,True])
@pytest.mark.parametrize('routes',[False,True])
@pytest.mark.parametrize('recipe_enabled',[False,True])
def test_permissions_composite_guard_precedes_opt_in_mount(monkeypatch,failure,routes,recipe_enabled,tmp_path):
    from app import local_auth_runtime,permissions_management_activation as permissions
    engine,connection=MagicMock(),MagicMock()
    monkeypatch.setattr(launcher.manage,'load_local_auth_settings',lambda _: {'origin':'https://127.0.0.1:4443'})
    monkeypatch.setattr(launcher,'engine',lambda *args:engine)
    identity=Mock(return_value={});monkeypatch.setattr(launcher,'identity',identity)
    monkeypatch.setattr(policy,'check_schema',Mock());monkeypatch.setattr(policy,'check_rights',Mock())
    qualified=Mock(return_value=None,side_effect=ValueError('Unqualified') if failure else None)
    monkeypatch.setattr(permissions,'qualify',qualified)
    app=SimpleNamespace(state=SimpleNamespace(sql_runtime=SimpleNamespace(_closed=False,engine=engine)))
    def runtime(*args,**kwargs):kwargs['inspector'](connection);return app
    monkeypatch.setattr(launcher.manage,'_runtime_app',runtime)
    mount=Mock();monkeypatch.setattr(local_auth_runtime,'install_local_professional',mount)
    args=dict(companies_update=True,invitations_storage=True,invitation_factory=lambda *args:None,
        permissions_storage=True,permissions_management=routes)
    if recipe_enabled:
        from p101_recipe_plan import render
        proof=render(tmp_path)
        args.update(p101_recipe=str(tmp_path/'recipe-manifest.json'),p101_recipe_sha256=proof['recipe-manifest.json'])
    if failure:
        with pytest.raises(ValueError):launcher.prepare_app({},**args)
        mount.assert_not_called();engine.dispose.assert_called_once()
    else:
        launcher.prepare_app({},**args)
        assert mount.call_args.kwargs.get('permissions_management',False) is routes
        from app.services.p101_recipe_provenance import ThermalRecipeVerifier
        assert (type(mount.call_args.kwargs.get('provenance_verifier')) is ThermalRecipeVerifier) is recipe_enabled
    qualified.assert_called_once_with(connection)
    assert identity.call_args.kwargs['revision']==permissions.REVISION
