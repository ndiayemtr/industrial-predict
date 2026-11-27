"""Installed-backup orchestration ONLY: fake connections/tools, temporary bytes."""
from pathlib import Path
from unittest.mock import MagicMock, Mock
from types import SimpleNamespace
import io
import sys
import secrets
import pytest

import local_auth_backup as module


@pytest.fixture
def operation(tmp_path, monkeypatch):
    # Deliberate test double; never instantiate the operational authority.
    op = object.__new__(module.InstalledDevBackup)
    op.config = {'database': 'industrial_predict_dev'}
    op.plan = {'operation': 'synthetic-plan'}
    op.directory = Mock(side_effect=lambda path, **kwargs: Path(path))
    op.confirm = Mock()
    op.engine = Mock(return_value=MagicMock())
    op.engine.return_value.connect.return_value.execution_options.return_value.__enter__.return_value.exec_driver_sql.return_value.scalar_one.return_value = 'synthetic-exported-snapshot'
    op.identity = Mock()
    op.state = Mock(return_value='granted')
    op.snapshot = Mock(return_value={'synthetic': 'fingerprint-only'})
    op.acl = Mock(return_value=[])
    op.restore_inventory = Mock(return_value={'database': 'industrial_predict_b2b_locks_restore',
        'database_oid': 99, 'instance_id': 'synthetic-restore', 'cluster_identifier': 'synthetic-cluster'})
    calls = []
    def tool(config, name, arguments, **kwargs):
        calls.append((config, name, arguments, kwargs))
        for argument in arguments:
            if argument.startswith('--file='):
                Path(argument[len('--file='):]).write_bytes(b'synthetic-archive-only')
        return b'synthetic-toc'
    monkeypatch.setattr(module.manage, 'b2b_pgtool', tool)
    return op, calls, tmp_path/'bundle'


def test_backup_requires_confirmation_before_any_connection_or_bundle(operation):
    op, calls, path = operation
    op.confirm.side_effect = ValueError('Denied')
    with pytest.raises(ValueError): op.backup(path)
    assert not path.exists() and not calls
    op.engine.assert_not_called()


@pytest.fixture
def mvp_operation(operation, monkeypatch):
    op, calls, path = operation
    op.__class__ = module.AuthMvpBackup
    op.config.update(database_oid=42,cluster_identifier='synthetic-cluster',instance_id='synthetic-instance')
    op.plan['revision'] = 'perm_0001_companies_update'
    op.tables = ('companies','local_users','local_credentials','local_login_buckets','alembic_version')
    op.m = SimpleNamespace(BUSINESS_SEQUENCES={'companies_id_seq'},B2B_SEQUENCES={'local_users_id_seq'})
    op.clients = Mock(return_value={'pg_dump':'pg_dump (PostgreSQL) 17.12','pg_restore':'pg_restore (PostgreSQL) 17.12'})
    op.protect_directory = Mock()
    connection = op.engine.return_value.connect.return_value.execution_options.return_value.__enter__.return_value
    connection.exec_driver_sql.side_effect = lambda sql: SimpleNamespace(scalar_one=lambda: 1024 if 'pg_database_size' in sql else 'synthetic-snapshot')
    toc = ''.join(f'1; 0 0 TABLE public {name} ui47_migrator\n2; 0 0 TABLE DATA public {name} ui47_migrator\n' for name in op.tables)
    toc += ''.join(f'3; 0 0 SEQUENCE SET public {name} ui47_migrator\n' for name in op.m.BUSINESS_SEQUENCES | op.m.B2B_SEQUENCES)
    def tool(config,name,arguments,**kwargs):
        calls.append((config,name,arguments,kwargs))
        if name == 'pg_dump':
            archive = next(a[7:] for a in arguments if a.startswith('--file='))
            Path(archive).write_bytes(b'synthetic-complete-archive')
        return toc.encode() if '--list' in arguments else b''
    monkeypatch.setattr(module,'backup_pgtool',tool)
    return op,calls,path


def test_mvp_complete_backup_includes_local_tables_and_reads_all_blocks_privately(mvp_operation):
    op,calls,path = mvp_operation
    receipt = op.backup(path)
    assert set(receipt['coverage']['tables']) == set(op.tables)
    assert 'local_credentials' in receipt['coverage']['table_data']
    assert 'local_login_buckets' in receipt['coverage']['table_data']
    assert receipt['full_archive_readback'] is True and receipt['restoration_verified'] is False
    assert any('--file='+module.os.devnull in call[2] for call in calls)
    assert not (path/'archive-readback.sql').exists()
    op.protect_directory.assert_called_once_with(path)


@pytest.mark.parametrize('fault',['confirmation','identity','space','toc','snapshot'])
def test_mvp_backup_failure_never_marks_complete_or_retries(mvp_operation,monkeypatch,fault):
    op,calls,path=mvp_operation
    if fault=='confirmation':op.confirm.side_effect=ValueError('denied')
    if fault=='identity':op.identity.side_effect=ValueError('wrong source')
    if fault=='space':monkeypatch.setattr(module.shutil,'disk_usage',lambda path:SimpleNamespace(free=0))
    if fault=='toc':op.validate_toc=Mock(side_effect=ValueError('missing local credentials'))
    if fault=='snapshot':op.snapshot.side_effect=[{'before':True},{'after':True}]
    with pytest.raises(ValueError):op.backup(path)
    assert not (path/'backup.json').exists()
    assert sum(call[1]=='pg_dump' for call in calls)<=1
    if fault in ('confirmation','identity','space'):assert not path.exists()


def test_mvp_archive_manifest_refuses_a_missing_local_table(mvp_operation):
    op,_,_=mvp_operation
    with pytest.raises(ValueError):op.validate_toc('1; 0 0 TABLE public companies ui47_migrator\n')
    with pytest.raises(ValueError):op.rehearse('never-used')


def test_backup_of_granted_state_preserves_existing_snapshot_and_integrity(operation):
    op, calls, path = operation
    receipt = op.backup(path)
    assert receipt['stage'] == 'backup' and receipt['snapshot'] == {'synthetic': 'fingerprint-only'}
    assert receipt['archive_sha256'] == module.policy.file_digest(path/module.ARCHIVE)
    assert (path/'backup.json').exists() and (path/'archive-toc.txt').exists()
    assert calls[0][1] == 'pg_dump'
    assert '--dbname=industrial_predict_dev' in calls[0][2]
    assert any(a.startswith('--snapshot=') for a in calls[0][2])
    op.engine.assert_called_once_with('migrator')


def test_preinstall_state_or_changed_sequence_blocks_evidence(operation):
    op, calls, path = operation
    op.state.return_value = 'absent'
    with pytest.raises(ValueError): op.backup(path)
    assert not calls and not (path/'backup.json').exists()


def prepare_recovery(op, path):
    path.mkdir()
    op.backup_evidence = Mock(return_value=({'archive_sha256': 'synthetic-archive-hash',
        'snapshot': {'synthetic': 'fingerprint-only'}, 'acl': []}, 'synthetic-receipt-hash'))


def test_recovery_requires_separate_confirmation_before_writes(operation):
    op, calls, path = operation
    prepare_recovery(op, path)
    op.confirm.side_effect = ValueError('Denied')
    with pytest.raises(ValueError): op.rehearse(path)
    assert not calls and not (path/'restore-intent.json').exists()
    op.engine.assert_not_called()


def test_recovery_uses_admin_only_for_existing_isolated_target_and_compares_contracts(operation):
    op, calls, path = operation
    prepare_recovery(op, path)
    result = op.rehearse(path)
    assert result['verified'] is True
    assert len(calls) == 1
    cfg, name, args, options = calls[0]
    assert cfg['database'] != op.config['database']
    assert options == {'role': 'admin', 'allow_client_17_12': True} and name == 'pg_restore'
    assert '--single-transaction' in args and '--exit-on-error' in args
    assert not any(a in ('--clean','--create','--no-owner','--no-privileges') for a in args)
    assert op.identity.call_args_list[0].kwargs == {'empty': True}
    assert (path/'restore-intent.json').exists() and (path/'restore.json').exists()


def test_failed_recovery_never_marks_verified_and_cannot_repeat_automatically(operation):
    op, calls, path = operation
    prepare_recovery(op, path)
    op.snapshot.return_value = {'different': True}
    with pytest.raises(ValueError): op.rehearse(path)
    assert (path/'restore-intent.json').exists() and not (path/'restore.json').exists()
    with pytest.raises(ValueError): op.rehearse(path)
    assert len(calls) == 1


def test_explicit_admin_tool_role_keeps_password_out_of_arguments_and_cleans_child_environment(monkeypatch):
    from sqlalchemy.engine import URL
    secret = secrets.token_urlsafe(32)
    calls = []
    def run(args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(returncode=0, stdout='pg_restore (PostgreSQL) 17.10' if '--version' in args else b'')
    monkeypatch.setattr(module.manage.shutil, 'which', lambda name: 'synthetic-pg-restore')
    monkeypatch.setattr(module.manage.subprocess, 'run', run)
    monkeypatch.setattr(module.manage.b2b, 'transport', lambda config: {'sslmode': 'verify-full', 'sslrootcert': 'synthetic-ca'})
    monkeypatch.setattr(module.manage, 'db_url', lambda config, role: URL.create('postgresql+psycopg', password=secret))
    module.manage.b2b_pgtool({}, 'pg_restore', ['--dbname=isolated-test'], role='admin')
    assert '--username=ui47_admin' in calls[-1][0]
    assert secret not in repr(calls[-1][0])
    assert 'PGPASSWORD' not in calls[-1][1]['env']
    with pytest.raises(ValueError):
        module.manage.b2b_pgtool({}, 'pg_restore', [], role='app')


@pytest.fixture
def client_version_probe(monkeypatch):
    from sqlalchemy.engine import URL
    probe = SimpleNamespace(output='', calls=[])
    def run(args, **kwargs):
        probe.calls.append((args, kwargs))
        return SimpleNamespace(returncode=0, stdout=probe.output if '--version' in args else b'synthetic-result')
    monkeypatch.setattr(module.manage.shutil, 'which', lambda name: 'C:/Program Files/PostgreSQL/17/bin/' + name + '.exe')
    monkeypatch.setattr(module.manage.subprocess, 'run', run)
    probe.transport = Mock(return_value={'sslmode': 'verify-full', 'sslrootcert': 'synthetic-approved-ca'})
    probe.credentials = Mock(return_value=URL.create('postgresql+psycopg', password=secrets.token_urlsafe(32)))
    monkeypatch.setattr(module.manage.b2b, 'transport', probe.transport)
    monkeypatch.setattr(module.manage, 'db_url', probe.credentials)
    return probe


@pytest.mark.parametrize('name', ['pg_dump', 'pg_restore'])
@pytest.mark.parametrize('version', ['17.10', '17.12'])
def test_client_version_local_accepts_explicit_17_versions_without_changing_tls_or_role(client_version_probe, name, version):
    p = client_version_probe
    p.output = f'{name} (PostgreSQL) {version}\n'
    result = module.backup_pgtool({}, name, ['--synthetic-test-only'], role='migrator')
    assert result == b'synthetic-result' and len(p.calls) == 2
    args, options = p.calls[-1]
    assert args[0] == 'C:/Program Files/PostgreSQL/17/bin/' + name + '.exe'
    assert '--host=127.0.0.1' in args and '--port=5434' in args and '--username=ui47_migrator' in args
    assert options['env']['PGSSLMODE'] == 'verify-full'
    assert options['env']['PGSSLROOTCERT'] == 'synthetic-approved-ca'
    assert 'PGPASSWORD' not in options['env']
    p.credentials.assert_called_once_with({}, 'migrator')


@pytest.mark.parametrize('name', ['pg_dump', 'pg_restore'])
@pytest.mark.parametrize('version', ['18.4', '17.11', '17.120', '16.12', '17.12beta1', '18.4 (built with 17.12)'])
def test_client_version_local_refuses_other_or_ambiguous_versions_before_credentials(client_version_probe, name, version):
    p = client_version_probe
    p.output = f'{name} (PostgreSQL) {version}\n'
    with pytest.raises(ValueError, match='version mismatch'):
        module.backup_pgtool({}, name, ['--synthetic-test-only'])
    assert len(p.calls) == 1
    p.credentials.assert_not_called()
    p.transport.assert_not_called()


@pytest.mark.parametrize('version,allowed', [('17.10', True), ('17.12', False), ('18.4', False)])
def test_client_version_default_workflows_keep_17_10_policy(client_version_probe, version, allowed):
    p = client_version_probe
    p.output = f'pg_dump (PostgreSQL) {version}'
    if allowed:
        module.manage.b2b_pgtool({}, 'pg_dump', ['--synthetic-test-only'])
    else:
        with pytest.raises(ValueError, match='version mismatch'):
            module.manage.b2b_pgtool({}, 'pg_dump', ['--synthetic-test-only'])
        p.credentials.assert_not_called()


def test_client_version_local_rejects_wrong_executable_identity(client_version_probe):
    p = client_version_probe
    p.output = 'pg_restore (PostgreSQL) 17.12'
    with pytest.raises(ValueError, match='version mismatch'):
        module.backup_pgtool({}, 'pg_dump', [])
    p.credentials.assert_not_called()


def diagnostic_cli(monkeypatch, op, path):
    monkeypatch.setattr(sys, 'argv', ['backup-tool', 'backup', '--config',
        'synthetic-private-config', '--bundle', str(path)])
    monkeypatch.setattr(module.manage, 'load_config', lambda _: {})
    monkeypatch.setattr(module, 'InstalledDevBackup', lambda _: op)
    return module.main()


@pytest.mark.parametrize('failure,expected', [
    ('mkdir', 'PREPARE'), ('engine', 'PREPARE'), ('connect', 'CONNECT'),
    ('identity', 'IDENTITY'), ('readonly', 'SQL_CHECK'), ('state', 'SQL_CHECK'),
    ('snapshot', 'SQL_CHECK'), ('export', 'SQL_CHECK'), ('dump', 'PG_DUMP'),
    ('archive', 'ARCHIVE_VERIFY'), ('receipt', 'RECEIPT'), ('digest', 'RECEIPT'),
    ('transaction_close', 'CLOSE'), ('dispose', 'CLOSE'),
])
def test_diagnostic_stage_reports_only_constant_code(operation, monkeypatch, capsys, failure, expected):
    op, calls, path = operation
    private = secrets.token_urlsafe(32) + ' ' + str(path) + ' postgresql://private-credentials'
    error = RuntimeError(private)
    engine = op.engine.return_value
    connection = engine.connect.return_value.execution_options.return_value.__enter__.return_value
    if failure == 'mkdir':
        monkeypatch.setattr(Path, 'mkdir', Mock(side_effect=error))
    elif failure == 'engine': op.engine.side_effect = error
    elif failure == 'connect': engine.connect.side_effect = error
    elif failure == 'identity': op.identity.side_effect = error
    elif failure == 'readonly': connection.exec_driver_sql.side_effect = error
    elif failure == 'state': op.state.return_value = 'not-granted'
    elif failure == 'snapshot': op.snapshot.side_effect = error
    elif failure == 'export':
        def execute(sql):
            if 'pg_export_snapshot' in sql: raise error
            return MagicMock()
        connection.exec_driver_sql.side_effect = execute
    elif failure == 'dump': monkeypatch.setattr(module, 'backup_pgtool', Mock(side_effect=error))
    elif failure == 'archive':
        def tool(config, name, arguments, **kwargs):
            if name == 'pg_restore': raise error
            (path/module.ARCHIVE).write_bytes(b'synthetic-archive')
        monkeypatch.setattr(module, 'backup_pgtool', tool)
    elif failure == 'receipt': monkeypatch.setattr(module, 'write_receipt', Mock(side_effect=error))
    elif failure == 'digest': monkeypatch.setattr(module.policy, 'file_digest', Mock(side_effect=error))
    elif failure == 'transaction_close': connection.begin.return_value.__exit__.side_effect = error
    elif failure == 'dispose': engine.dispose.side_effect = error
    assert diagnostic_cli(monkeypatch, op, path) == 2
    output = capsys.readouterr()
    assert output.out == ''
    assert output.err == f'INSTALLED_DEV_BACKUP_REFUSED stage={expected}\n'
    assert private not in output.err and str(path) not in output.err
    assert 'Traceback' not in output.err


def test_diagnostic_keeps_first_failure_when_dispose_also_fails(operation, monkeypatch, capsys):
    op, calls, path = operation
    op.identity.side_effect = RuntimeError(secrets.token_urlsafe(32))
    op.engine.return_value.dispose.side_effect = RuntimeError(secrets.token_urlsafe(32))
    assert diagnostic_cli(monkeypatch, op, path) == 2
    assert capsys.readouterr().err == 'INSTALLED_DEV_BACKUP_REFUSED stage=IDENTITY\n'


@pytest.mark.parametrize('with_archive', [False, True])
def test_diagnostic_existing_directory_is_refused_without_overwrite(operation, monkeypatch, capsys, with_archive):
    op, calls, path = operation
    path.mkdir()
    archive = path/module.ARCHIVE
    original = b'synthetic-existing-archive'
    if with_archive: archive.write_bytes(original)
    assert diagnostic_cli(monkeypatch, op, path) == 2
    assert capsys.readouterr().err == 'INSTALLED_DEV_BACKUP_REFUSED stage=PREPARE\n'
    op.confirm.assert_not_called()
    op.engine.assert_not_called()
    assert not calls
    assert archive.read_bytes() == original if with_archive else not archive.exists()


def test_diagnostic_configuration_failure_is_redacted(monkeypatch, capsys):
    private = secrets.token_urlsafe(32)
    monkeypatch.setattr(module.sys, 'argv', ['backup-tool', 'backup', '--config', private, '--bundle', private])
    monkeypatch.setattr(module.manage, 'load_config', Mock(side_effect=RuntimeError(private)))
    assert module.main() == 2
    output = capsys.readouterr()
    assert output.out == '' and output.err == 'INSTALLED_DEV_BACKUP_REFUSED stage=PREPARE\n'


def test_diagnostic_unrecognized_stage_cannot_be_printed(operation, monkeypatch, capsys):
    _, _, path = operation
    private = secrets.token_urlsafe(32)
    op = SimpleNamespace(stage=private, backup=Mock(side_effect=RuntimeError(private)))
    assert diagnostic_cli(monkeypatch, op, path) == 2
    assert capsys.readouterr().err == 'INSTALLED_DEV_BACKUP_REFUSED stage=PREPARE\n'


class InteractiveStream(io.StringIO):
    def isatty(self):
        return True


@pytest.fixture
def windows_confirmation(monkeypatch):
    monkeypatch.setattr(module, 'WINDOWS_CONSOLE', True)
    stdin, stdout = InteractiveStream(''), InteractiveStream()
    class ConsoleSystem:
        def __getattr__(self, name):
            return getattr(sys, name)
    console_system = ConsoleSystem()
    console_system.stdin, console_system.stdout = stdin, stdout
    monkeypatch.setattr(module, 'sys', console_system)
    console = MagicMock()
    console.__enter__.return_value = console
    console.isatty.return_value = True
    opener = Mock(return_value=console)
    monkeypatch.setattr('builtins.open', opener)
    standard_input = Mock(side_effect=AssertionError('Standard input must not approve the Windows console request'))
    monkeypatch.setattr('builtins.input', standard_input)
    plan = {'synthetic': 'console-confirmation-only'}
    token = 'BACKUP-INSTALLED-DEV ' + module.policy.digest(module.policy.canonical(plan)) + ' none'
    return SimpleNamespace(stdin=stdin, stdout=stdout, console=console, opener=opener,
                           input=standard_input, plan=plan, token=token)


@pytest.mark.parametrize('ending', ['\n', '\r\n'])
def test_windows_confirmation_reads_exact_line_from_console_with_empty_stdin(windows_confirmation, ending, capsys):
    p = windows_confirmation
    p.console.readline.return_value = p.token + ending
    module.confirm_interactive('BACKUP-INSTALLED-DEV', p.plan)
    p.opener.assert_called_once_with('CONIN$', 'r', encoding='utf-8', newline=None)
    p.console.readline.assert_called_once_with()
    p.input.assert_not_called()
    assert p.token in capsys.readouterr().out
    assert p.stdin.tell() == 0  # EOF on sys.stdin is never used as approval.


@pytest.mark.parametrize('answer', ['', '\n', '\r\n', 'none\n', ' ', 'wrong\n'])
def test_windows_confirmation_refuses_empty_eof_or_wrong_input(windows_confirmation, answer):
    p = windows_confirmation
    p.console.readline.return_value = answer
    with pytest.raises((EOFError, ValueError)):
        module.confirm_interactive('BACKUP-INSTALLED-DEV', p.plan)
    p.console.readline.assert_called_once_with()
    p.input.assert_not_called()


@pytest.mark.parametrize('variation', ['leading', 'trailing', 'old_hash', 'no_enter'])
def test_windows_confirmation_keeps_exact_comparison_and_requires_enter(windows_confirmation, variation):
    p = windows_confirmation
    p.console.readline.return_value = {
        'leading': ' ' + p.token + '\n',
        'trailing': p.token + ' \n',
        'old_hash': p.token.replace(module.policy.digest(module.policy.canonical(p.plan)), '0' * 64) + '\n',
        'no_enter': p.token,
    }[variation]
    with pytest.raises((EOFError, ValueError)):
        module.confirm_interactive('BACKUP-INSTALLED-DEV', p.plan)


@pytest.mark.parametrize('stream', ['stdin', 'stdout', 'console'])
def test_windows_confirmation_refuses_redirection_or_non_console(windows_confirmation, stream, monkeypatch):
    p = windows_confirmation
    if stream == 'console':
        p.console.isatty.return_value = False
    else:
        monkeypatch.setattr(module.sys, stream, io.StringIO())
    with pytest.raises(ValueError):
        module.confirm_interactive('BACKUP-INSTALLED-DEV', p.plan)
    p.console.readline.assert_not_called()
    p.input.assert_not_called()


def test_windows_confirmation_unavailable_console_does_not_fall_back(windows_confirmation):
    p = windows_confirmation
    p.opener.side_effect = OSError(secrets.token_urlsafe(32))
    with pytest.raises(OSError):
        module.confirm_interactive('BACKUP-INSTALLED-DEV', p.plan)
    p.input.assert_not_called()
    p.console.readline.assert_not_called()


def test_windows_confirmation_failure_prevents_directory_and_engine(operation, windows_confirmation, monkeypatch):
    op, calls, path = operation
    p = windows_confirmation
    p.console.readline.side_effect = EOFError(secrets.token_urlsafe(32))
    op.confirm = lambda *args: module.confirm_interactive('BACKUP-INSTALLED-DEV', p.plan)
    assert diagnostic_cli(monkeypatch, op, path) == 2
    assert not path.exists() and not calls
    op.engine.assert_not_called()


def test_confirmation_binds_same_plan_and_archive_as_existing_protocol(monkeypatch):
    op = object.__new__(module.InstalledDevBackup)
    op.plan = {'synthetic': 'binding'}
    confirm = Mock()
    monkeypatch.setattr(module, 'confirm_interactive', confirm)
    op.confirm('BACKUP-INSTALLED-DEV', 'synthetic-private-bundle')
    confirm.assert_called_once_with('BACKUP-INSTALLED-DEV',
        {'plan': op.plan, 'bundle': 'synthetic-private-bundle'}, archive_hash='none')
    confirm.reset_mock()
    op.confirm('RESTORE-ISOLATED-INSTALLED-DEV', 'synthetic-private-bundle', archive_sha256='synthetic-hash')
    assert confirm.call_args.kwargs == {'archive_hash': 'synthetic-hash'}


def test_non_windows_confirmation_uses_unchanged_existing_reader(monkeypatch):
    monkeypatch.setattr(module, 'WINDOWS_CONSOLE', False)
    confirm = Mock()
    monkeypatch.setattr(module.manage, 'b2b_confirm', confirm)
    module.confirm_interactive('SYNTHETIC', {'synthetic': True}, archive_hash='none')
    confirm.assert_called_once_with('SYNTHETIC', {'synthetic': True}, archive_hash='none')
