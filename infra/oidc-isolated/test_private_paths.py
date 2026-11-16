"""PATH alignment only: mocked files, no directories, certificates or secrets."""
from pathlib import Path
import sys
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch
import provision

APPROVED_ROOT = Path('D:/IndustrialPredict-OIDC-Isolated')
OLD_ROOT = Path('D:/integration/industrial-predict/oidc-isolated')


@pytest.fixture(autouse=True)
def no_external_or_filesystem_writes(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('LIVE FILE/SQL/NETWORK/PROCESS/CERTIFICATE OPERATION FORBIDDEN')
    for name in ('sqlalchemy.create_engine', 'sqlalchemy.engine.Engine.connect',
                 'psycopg.connect', 'psycopg.Connection.connect', 'socket.socket.connect',
                 'socket.getaddrinfo', 'subprocess.run', 'subprocess.Popen',
                 'httpx.HTTPTransport', 'uvicorn.run'):
        monkeypatch.setattr(name, forbidden)
    for name in ('read_bytes', 'read_text', 'write_bytes', 'write_text', 'mkdir'):
        monkeypatch.setattr(Path, name, forbidden)


def mock_existing_file(monkeypatch, expected, content=b'path-only-fixture'):
    monkeypatch.setattr(Path, 'resolve', lambda path, strict=False: path)
    monkeypatch.setattr(Path, 'is_file', lambda path: path == expected)
    def read(path):
        assert path == expected
        return content
    monkeypatch.setattr(Path, 'read_bytes', read)


def test_new_fixed_root_is_accepted_without_reading_real_configuration(monkeypatch):
    assert launch.PRIVATE_ROOT == APPROVED_ROOT
    assert launch.LEGACY_PRIVATE_ROOT == OLD_ROOT
    expected = APPROVED_ROOT / 'config.json'
    mock_existing_file(monkeypatch, expected)
    checker = Mock(return_value=({}, None))
    monkeypatch.setattr(launch.Settings, 'check', checker)
    settings = launch.load_settings(str(expected))
    assert settings.raw == b'path-only-fixture'
    checker.assert_called_once_with()


@pytest.mark.parametrize('path', [
    OLD_ROOT / 'config.json', launch.DEV_ROOT / 'config.json',
    Path('D:/integration/industrial-predict/oidc-isolated/../development/config.json'),
    Path('D:/IndustrialPredict-OIDC-Isolated/../integration/industrial-predict/oidc-isolated/config.json'),
    Path('D:/IndustrialPredict-OIDC-Isolated-copy/config.json'),
    Path('C:/ProgramData/IndustrialPredict/OIDC-Isolated/config.json'),
    Path('D:/arbitrary/config.json'), APPROVED_ROOT / 'other.json',
    Path('config.json'), launch.REPO / 'config.json',
])
def test_old_dev_relative_and_arbitrary_config_paths_fail_before_file_lookup(monkeypatch, path):
    def forbidden_lookup(*args): pytest.fail('Rejected path must not reach filesystem lookup')
    monkeypatch.setattr(launch, 'private_file', forbidden_lookup)
    with pytest.raises(ValueError): launch.load_settings(str(path))


@pytest.mark.parametrize('name', sorted(launch.PRIVATE_FILES))
def test_only_fixed_private_basenames_resolve_inside_new_root(monkeypatch, name):
    expected = APPROVED_ROOT / name
    mock_existing_file(monkeypatch, expected)
    assert launch.private_file(name) == expected


@pytest.mark.parametrize('name', [
    str(OLD_ROOT / 'config.json'), str(launch.DEV_ROOT / 'config.json'),
    '../config.json', 'subdirectory/config.json', 'config.json:stream', '', 'other.json', None,
])
def test_absolute_names_traversal_and_unknown_private_files_are_rejected(name):
    with pytest.raises(ValueError): launch.private_file(name)


@pytest.mark.parametrize('root', [OLD_ROOT, launch.DEV_ROOT])
def test_private_file_guard_itself_refuses_old_or_dev_root(monkeypatch, root):
    monkeypatch.setattr(launch, 'PRIVATE_ROOT', root)
    with pytest.raises(ValueError): launch.private_file('config.json')


@pytest.mark.parametrize('redirect', [OLD_ROOT, launch.DEV_ROOT, Path('D:/elsewhere')])
def test_symlink_or_junction_resolution_to_another_root_is_rejected(monkeypatch, redirect):
    monkeypatch.setattr(Path, 'resolve', lambda path, strict=False: redirect / path.name)
    with pytest.raises(ValueError): launch.private_file('config.json')


def test_missing_or_non_file_private_entry_still_fails(monkeypatch):
    monkeypatch.setattr(Path, 'resolve', lambda path, strict=False: path)
    monkeypatch.setattr(Path, 'is_file', lambda path: False)
    with pytest.raises(ValueError): launch.private_file('config.json')


@pytest.mark.parametrize('root', [OLD_ROOT, launch.DEV_ROOT, Path('D:/arbitrary')])
def test_provisioner_rejects_old_and_other_config_roots_without_building_sql(monkeypatch, capsys, root):
    builder = Mock(side_effect=AssertionError('No SQL generation on rejected path'))
    monkeypatch.setattr(provision, 'build_plan', builder)
    assert provision.cli(['schema', '--config', str(root / 'config.json')]) == 2
    builder.assert_not_called()
    assert capsys.readouterr().out == ''


@pytest.mark.parametrize('identity_path', [
    OLD_ROOT / 'identity.json', launch.DEV_ROOT / 'identity.json',
    Path('D:/arbitrary/identity.json'), APPROVED_ROOT / 'other.json', Path('identity.json'),
])
def test_provisioner_rejects_wrong_identity_before_loading_any_config(monkeypatch, capsys, identity_path):
    def forbidden_loader(*args): pytest.fail('Bad identity path must fail before config read')
    monkeypatch.setattr(launch, 'load_settings', forbidden_loader)
    assert provision.cli(['identity', '--config', str(APPROVED_ROOT / 'config.json'),
                          '--identity', str(identity_path)]) == 2
    assert capsys.readouterr().out == ''


@pytest.mark.parametrize('operation', ['schema', 'identity'])
def test_both_provisioner_operations_use_shared_new_root_without_real_plan(monkeypatch, capsys, operation):
    config_path = APPROVED_ROOT / 'config.json'
    loader = Mock(return_value=launch.Settings(b'config-path-only-fixture'))
    monkeypatch.setattr(launch, 'load_settings', loader)
    mock_existing_file(monkeypatch, APPROVED_ROOT / 'identity.json', b'identity-path-only-fixture')
    plan = object()
    builder = Mock(return_value=plan)
    renderer = Mock(return_value='-- path-only unit double\n')
    monkeypatch.setattr(provision, 'build_plan', builder)
    monkeypatch.setattr(provision, 'render', renderer)
    args = [operation, '--config', str(config_path)]
    if operation == 'identity': args += ['--identity', str(APPROVED_ROOT / 'identity.json')]
    assert provision.cli(args) == 0
    loader.assert_called_once_with(str(config_path))
    builder.assert_called_once_with(b'config-path-only-fixture', raw_identity=(
        b'identity-path-only-fixture' if operation == 'identity' else None))
    renderer.assert_called_once_with(plan, commit=False, approved_sha256=None, confirmation=None)
    assert capsys.readouterr().out == '-- path-only unit double\n'
