"""Launcher/client compatibility only; no PostgreSQL or real client execution."""
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock
import sys

import pytest
from sqlalchemy.engine import URL

import manage
import b2b_deployment as deployment


@pytest.fixture(autouse=True)
def forbid_external_access(monkeypatch):
    for name in ('manage.subprocess.run', 'manage.create_engine',
                 'b2b_deployment.create_engine', 'psycopg.connect',
                 'sqlalchemy.engine.Engine.connect', 'socket.socket.connect',
                 'socket.getaddrinfo'):
        monkeypatch.setattr(name, Mock(side_effect=AssertionError('External access forbidden')))


@pytest.mark.parametrize('name', ['pg_dump', 'pg_restore'])
@pytest.mark.parametrize('version', ['17.10', '17.12', '17.11', '17.120', '17.12beta1', '18.4'])
def test_adapter_uses_existing_exact_version_and_tls_policy(monkeypatch, name, version):
    run = Mock(side_effect=[SimpleNamespace(stdout=f'{name} (PostgreSQL) {version}'),
                            SimpleNamespace(returncode=0, stdout=b'synthetic')])
    monkeypatch.setattr(manage.subprocess, 'run', run)
    monkeypatch.setattr(manage.shutil, 'which', lambda tool: 'synthetic-' + tool)
    transport = Mock(return_value={'sslmode': 'verify-full', 'sslrootcert': 'synthetic-ca'})
    credentials = Mock(return_value=URL.create('postgresql+psycopg', password='synthetic-secret'))
    monkeypatch.setattr(manage.b2b, 'transport', transport)
    monkeypatch.setattr(manage, 'db_url', credentials)
    manager = manage._BackupClient17_12Manager(manage)
    if version not in ('17.10', '17.12'):
        with pytest.raises(ValueError, match='version mismatch'):
            manager.b2b_pgtool({}, name, ['--synthetic-only'])
        assert run.call_count == 1
        transport.assert_not_called()
        credentials.assert_not_called()
        return
    assert manager.b2b_pgtool({}, name, ['--synthetic-only']) == b'synthetic'
    args, options = run.call_args
    assert '--host=127.0.0.1' in args[0] and '--port=5434' in args[0]
    assert '--username=ui47_migrator' in args[0] and '--no-password' in args[0]
    assert 'synthetic-secret' not in repr(args)
    assert options['env']['PGSSLMODE'] == 'verify-full'
    assert options['env']['PGSSLROOTCERT'] == 'synthetic-ca'
    assert 'PGPASSWORD' not in options['env']  # existing cleanup preserved
    assert manager.__file__ == manage.__file__  # existing executor hash
    assert manager.inspect_connection is manage.inspect_connection
    assert manager.runtime_connect_args is manage.runtime_connect_args
    assert manager.b2b_confirm is manage.b2b_confirm


@pytest.mark.parametrize('enabled', [False, True])
def test_cli_passes_adapter_only_on_explicit_backup_opt_in(monkeypatch, enabled):
    argv = ['manage', 'b2b-locks-backup', '--config', 'synthetic-profile', '--bundle', 'synthetic-bundle']
    if enabled:
        argv.append('--allow-backup-client-17-12')
    monkeypatch.setattr(sys, 'argv', argv)
    config = {'database': 'industrial_predict_dev'}
    monkeypatch.setattr(manage, 'load_config', Mock(return_value=config))
    factory = Mock()
    factory.return_value.backup.return_value = {'stage': 'backup'}
    monkeypatch.setattr(deployment, 'Deployment', factory)
    manage.main()
    manager = factory.call_args.args[0]
    assert isinstance(manager, manage._BackupClient17_12Manager) is enabled
    assert factory.call_args.args[1] is config
    factory.return_value.backup.assert_called_once_with('synthetic-bundle')


@pytest.mark.parametrize('options', [
    ['b2b-locks-rehearse'], ['b2b-locks-install'], ['b2b-backup'],
    ['b2b-locks-backup', '--qualification-campaign', 'synthetic-campaign'],
])
def test_opt_in_cannot_change_other_workflows(monkeypatch, options):
    monkeypatch.setattr(sys, 'argv', ['manage', *options, '--config', 'synthetic-profile',
                                    '--allow-backup-client-17-12'])
    load = Mock(side_effect=AssertionError('Profile must not be opened'))
    monkeypatch.setattr(manage, 'load_config', load)
    with pytest.raises(SystemExit) as error:
        manage.main()
    assert error.value.code == 2
    load.assert_not_called()


@pytest.mark.parametrize('failure', ['confirmation', 'identity', 'granted', 'closed', 'existing'])
def test_original_backup_guards_still_refuse_before_client_execution(tmp_path, monkeypatch, failure):
    op = object.__new__(deployment.Deployment)
    op.m = manage._BackupClient17_12Manager(manage)
    op.config = {'database': 'industrial_predict_dev'}
    path = tmp_path / 'synthetic-bundle'
    op.directory = Mock(return_value=path)
    op.confirm = Mock()
    op.engine = Mock(return_value=MagicMock())
    op.identity = Mock()
    op.state = Mock(return_value='absent')
    client = Mock(side_effect=AssertionError('Guard must refuse before client execution'))
    monkeypatch.setattr(manage, 'b2b_pgtool', client)
    if failure == 'existing':
        path.mkdir()
    elif failure == 'confirmation':
        op.confirm.side_effect = ValueError('Human confirmation denied')
    elif failure == 'identity':
        op.identity.side_effect = ValueError('Cluster/TLS mismatch')
    else:
        op.state.return_value = failure
    with pytest.raises(ValueError):
        op.backup(path)
    client.assert_not_called()
    if failure in ('existing', 'confirmation'):
        op.engine.assert_not_called()
    if failure == 'existing':
        op.confirm.assert_not_called()
        assert list(path.iterdir()) == []
