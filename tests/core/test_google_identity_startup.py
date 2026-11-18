"""Startup diagnostics only: no private inputs, SQLite, socket or live Uvicorn."""
import socket
import traceback
from unittest.mock import Mock

import pytest
import uvicorn

from app import google_identity_test as m


MARKER = 'SYNTHETIC-SENSITIVE-EXCEPTION-MARKER'
PROGRESS = 'IDENTITY_TEST_PREPARATION_COMPLETE\nIDENTITY_TEST_HTTPS_START_ATTEMPT\n'


@pytest.fixture
def startup(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('Private input, SQLite or network access is forbidden')
    monkeypatch.setattr(m, '_load_private_runtime', forbidden)
    monkeypatch.setattr(m, 'IntegrationTransactionStore', forbidden)
    monkeypatch.setattr(socket.socket, 'bind', forbidden)
    monkeypatch.setattr('sys.argv', ['identity-test', '--integration-test', '--local-https',
        '--client-id', m.APPROVED_CLIENT_ID, '--test-account', m.IDENTITY_TEST_ACCOUNT])
    app = object()
    options = {'host': '127.0.0.1', 'port': 4443, 'log_level': 'critical',
               'access_log': False, 'ssl_keyfile': MARKER}
    prepare = Mock(return_value=(app, options))
    run = Mock()
    monkeypatch.setattr(m, 'prepare_local_https', prepare)
    monkeypatch.setattr(uvicorn, 'run', run)
    return app, options, prepare, run


@pytest.mark.parametrize('exit_code,expected', [(3, 3), (MARKER, 1), (None, None), (0, 0)])
def test_startup_systemexit_preserves_failure_without_sensitive_payload(startup, capsys, exit_code, expected):
    app, options, prepare, run = startup
    run.side_effect = SystemExit(exit_code)
    with pytest.raises(SystemExit) as caught:
        m.main()
    assert caught.value.code == expected
    prepare.assert_called_once_with()
    run.assert_called_once_with(app, **options)
    captured = capsys.readouterr()
    assert captured.out == ''
    assert captured.err == PROGRESS + (f'IDENTITY_TEST_HTTPS_START_FAILED exit_code={expected}\n'
                                     if expected not in (None, 0) else '')
    assert MARKER not in captured.err
    assert MARKER not in ''.join(traceback.format_exception(caught.value))


@pytest.mark.parametrize('exception', [OSError(MARKER), RuntimeError(MARKER)])
def test_startup_exception_has_only_fixed_failure_diagnostics(startup, capsys, exception):
    _, _, prepare, run = startup
    run.side_effect = exception
    with pytest.raises(SystemExit) as caught:
        m.main()
    assert caught.value.code == 1
    assert prepare.call_count == run.call_count == 1
    captured = capsys.readouterr()
    assert captured.out == ''
    assert captured.err == PROGRESS + 'IDENTITY_TEST_HTTPS_START_FAILED exit_code=1\n'
    assert MARKER not in ''.join(traceback.format_exception(caught.value))


def test_normal_uvicorn_return_does_not_claim_listening_or_log_options(startup, capsys):
    app, options, prepare, run = startup
    m.main()
    prepare.assert_called_once_with()
    run.assert_called_once_with(app, **options)
    captured = capsys.readouterr()
    assert captured.out == '' and captured.err == PROGRESS
    assert MARKER not in captured.err


def test_preparation_failure_does_not_claim_https_attempt(startup, capsys):
    _, _, prepare, run = startup
    prepare.side_effect = RuntimeError(MARKER)
    with pytest.raises(SystemExit) as caught:
        m.main()
    assert caught.value.code == 'IDENTITY_TEST_CONFIGURATION_REJECTED'
    run.assert_not_called()
    captured = capsys.readouterr()
    assert captured.out == captured.err == ''
    assert MARKER not in ''.join(traceback.format_exception(caught.value))


def test_real_google_web_client_id_is_accepted(startup, monkeypatch, capsys):
    app, options, prepare, run = startup
    real_id = '518062606827-f0qridk261ppj5cadj651b96u98oqnuf.apps.googleusercontent.com'
    assert m.APPROVED_CLIENT_ID == real_id
    monkeypatch.setattr('sys.argv', ['identity-test', '--integration-test', '--local-https',
        '--client-id', real_id, '--test-account', m.IDENTITY_TEST_ACCOUNT])
    m.main()
    prepare.assert_called_once_with()
    run.assert_called_once_with(app, **options)
    assert capsys.readouterr().err == PROGRESS


def test_misspelled_google_web_client_id_is_rejected_before_preparation(startup, monkeypatch, capsys):
    _, _, prepare, run = startup
    old_id = '518062606827-f0qridk261ppj5cadi651b96u98oqnuf.apps.googleusercontent.com'
    monkeypatch.setattr('sys.argv', ['identity-test', '--integration-test', '--local-https',
        '--client-id', old_id, '--test-account', m.IDENTITY_TEST_ACCOUNT])
    with pytest.raises(SystemExit) as caught:
        m.main()
    assert caught.value.code == 2
    prepare.assert_not_called()
    run.assert_not_called()
    assert 'invalid choice' in capsys.readouterr().err
