"""Offline activation plan and authority refusals; no migration is executed."""
import importlib.util
from pathlib import Path
from unittest.mock import Mock

import pytest
import psycopg
from sqlalchemy.engine import Engine
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.schema import CreateTable

from app import auth_mvp
from app.invitation_activation import grants
from app.models.invitation_identity import InvitationIdentityRecord


@pytest.fixture
def launcher(monkeypatch):
    def forbidden(*args, **kwargs): raise AssertionError('Live database forbidden')
    monkeypatch.setattr(Engine, 'connect', forbidden)
    monkeypatch.setattr(Engine, 'raw_connection', forbidden)
    monkeypatch.setattr(psycopg, 'connect', forbidden)
    root = Path(__file__).resolve().parents[2]
    monkeypatch.syspath_prepend(str(root / 'infra/development'))
    spec = importlib.util.spec_from_file_location('rbac03_test_launcher', root / 'infra/development/auth_mvp.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_one_review_transaction_renders_two_tables_and_only_column_insert(launcher):
    sql = launcher.invitation_sql()
    assert sql.startswith('BEGIN;') and sql.endswith('ROLLBACK;\n')
    assert 'COMMIT;' not in sql
    assert sql.count('CREATE TABLE ') == 2
    assert 'CREATE TABLE application_sessions' not in sql and 'CREATE TABLE local_users' not in sql
    assert 'GRANT INSERT (user_id, company_id, state, role) ON TABLE public.company_memberships' in sql
    assert 'GRANT INSERT ON TABLE public.company_memberships' not in sql
    assert 'GRANT USAGE ON SEQUENCE %I.%I' in sql
    assert 'GRANT ALL' not in sql
    assert sql.count('DO $invitation_sequence$') == 3
    for table in ('local_users','external_identities','local_credentials'):
        assert f'GRANT INSERT ON TABLE public.{table}' not in sql
    assert 'INSERT INTO public.membership_permissions' not in sql


def test_opt_in_acl_contract_never_mutates_the_historical_contract():
    original = {name: dict(value) for name, value in auth_mvp.RIGHTS.items()}
    tables, rights = auth_mvp.invitation_contract()
    assert auth_mvp.RIGHTS == original and 'INSERT' not in auth_mvp.RIGHTS['company_memberships']
    assert rights['company_memberships']['INSERT'] == ('user_id', 'company_id', 'state', 'role')
    assert rights['invitation_identity_proofs']['UPDATE'] == ('used_at',)
    assert len(tables) == len(auth_mvp.TABLES) + 2
    assert rights['local_credentials']['SELECT'] == original['local_credentials']['SELECT']
    assert rights['local_credentials']['INSERT'] == ('user_id', 'credential_id', 'external_identity_id', 'email', 'password_hash')
    assert rights['local_users']['INSERT'] == ('state',)
    assert rights['external_identities']['INSERT'] == ('user_id', 'issuer', 'subject')
    assert rights['application_sessions'] == original['application_sessions']


def test_purpose_binding_uses_existing_sessions_not_a_second_identity_store():
    table = InvitationIdentityRecord.__table__
    sql = str(CreateTable(table).compile(dialect=dialect()))
    assert 'application_sessions' in sql and 'local_credentials' in sql
    assert "interval '5 minutes'" in sql
    assert not {'token', 'password', 'password_hash'} & set(table.columns.keys())


def test_migration_confirmation_precedes_any_engine_or_database_use(launcher, monkeypatch, capsys):
    confirm = Mock(side_effect=ValueError('fixture confirmation refused'))
    engine = Mock(side_effect=AssertionError('No engine before confirmation'))
    monkeypatch.setattr(launcher, 'confirm', confirm)
    monkeypatch.setattr(launcher, 'engine', engine)
    with pytest.raises(ValueError): launcher.migrate_invitations({})
    confirm.assert_called_once()
    engine.assert_not_called()
    assert 'MIGRATE-RBAC03' in str(confirm.call_args.args[0])
    capsys.readouterr()


def test_storage_flag_does_not_bypass_required_company_profile(launcher, monkeypatch):
    monkeypatch.setattr(launcher.sys, 'argv', ['auth_mvp.py', 'serve', '--config', 'not-read', '--invitations-storage'])
    load = Mock(side_effect=AssertionError('Do not read config for an invalid invocation'))
    monkeypatch.setattr(launcher.manage, 'load_config', load)
    with pytest.raises(SystemExit): launcher.main()
    load.assert_not_called()


def test_enabled_flag_requires_storage_and_confirmation_before_private_smtp_load(launcher, monkeypatch):
    from app import smtp_private
    monkeypatch.setattr(launcher.sys,'argv',['auth_mvp.py','serve','--config','unused','--invitations-enabled'])
    load = Mock();monkeypatch.setattr(launcher.manage,'load_config',load)
    with pytest.raises(SystemExit): launcher.main()
    load.assert_not_called()
    monkeypatch.setattr(launcher.sys,'argv',['auth_mvp.py','serve','--config','unused',
        '--companies-update','--invitations-storage','--invitations-enabled'])
    load.return_value = {}
    private = Mock(side_effect=AssertionError('No secret before approval'))
    monkeypatch.setattr(smtp_private,'load_smtp_config',private)
    monkeypatch.setattr(launcher,'confirm',Mock(side_effect=ValueError('Approval absent')))
    with pytest.raises(ValueError): launcher.main()
    private.assert_not_called()


@pytest.mark.parametrize('failure', [None, 'identity', 'acl'])
def test_enabled_storage_guard_checks_the_sessions_own_connection(launcher, monkeypatch, failure):
    """Exercise the actual CLI factory, not an independently assembled binding."""
    from sqlalchemy.orm import Session
    from app import invitation_activation, smtp_private
    from app.api.routes import company_invitations
    import uvicorn

    identity = Mock(side_effect=ValueError('identity refused') if failure == 'identity' else None)
    after = Mock(side_effect=ValueError('acl refused') if failure == 'acl' else None)
    monkeypatch.setattr(launcher, 'identity', identity)
    monkeypatch.setattr(invitation_activation, 'after', after)
    monkeypatch.setattr(launcher.sys, 'argv', ['auth_mvp.py', 'serve', '--config', 'unused',
        '--companies-update', '--invitations-storage', '--invitations-enabled'])
    config = {}
    monkeypatch.setattr(launcher.manage, 'load_config', lambda _: config)
    monkeypatch.setattr(launcher, 'confirm', Mock())
    monkeypatch.setattr(launcher.manage, 'free_port', Mock())
    monkeypatch.setattr(smtp_private, 'load_smtp_config', Mock(return_value=object()))
    captured = {}
    monkeypatch.setattr(company_invitations, 'bind_smtp_invitations',
        lambda runtime, login, **kwargs: captured.update(kwargs))
    def prepare(*args, **kwargs):
        kwargs['invitation_factory'](object(), object())
        raise RuntimeError('stop before serving')
    monkeypatch.setattr(launcher, 'prepare_app', prepare)
    serve = Mock(side_effect=AssertionError('No server may start'))
    monkeypatch.setattr(uvicorn, 'run', serve)
    with pytest.raises(RuntimeError, match='stop before serving'):
        launcher.main()
    serve.assert_not_called()

    connection = Mock()
    with Session() as db:
        obtain = Mock(return_value=connection)
        monkeypatch.setattr(db, 'connection', obtain)
        commit = Mock(side_effect=AssertionError('The guard must not commit'))
        monkeypatch.setattr(db, 'commit', commit)
        if failure:
            with pytest.raises(ValueError, match=failure + ' refused'):
                captured['storage_guard'](db)
        else:
            assert captured['storage_guard'](db) is None
        obtain.assert_called_once_with()
        identity.assert_called_once_with(connection, config, 'app', revision=invitation_activation.REVISION)
        if failure == 'identity':
            after.assert_not_called()
        else:
            after.assert_called_once_with(connection)
        commit.assert_not_called()
