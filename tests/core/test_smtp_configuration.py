"""No SMTP server: simulated connections, synthetic credentials, local DPAPI only."""
from dataclasses import replace
import importlib.util
import json
import os
import base64
import subprocess
from pathlib import Path
import ssl
from unittest.mock import Mock
from types import SimpleNamespace

import pytest

from app import invitation_smtp as smtp
from app import smtp_private as private


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Real SMTP forbidden')
    monkeypatch.setattr(smtp.smtplib, 'SMTP', forbidden)
    monkeypatch.setattr(smtp.smtplib, 'SMTP_SSL', forbidden)


@pytest.fixture
def config():
    return smtp.SmtpInvitationConfig('smtp.gmail.com', 587, 'fixture@gmail.com',
        'fixture@gmail.com', 'synthetic-not-a-google-secret', 'https://127.0.0.1:4443')


class Connection:
    def __init__(self, *, advertised=True, tls_failure=False):
        self.events, self.messages = [], []
        self.advertised, self.tls_failure, self.secure = advertised, tls_failure, False

    def __call__(self, host, port, **options):
        self.events.append('connect')
        self.secure = port == 465
        if self.secure:
            assert options['context'].check_hostname
        else:
            assert 'context' not in options
        return self

    def __enter__(self): return self
    def __exit__(self, *args): self.events.append('close')
    def set_debuglevel(self, level): assert level == 0
    def ehlo(self): self.events.append('ehlo'); return 250, b'ok'
    def has_extn(self, name): assert name == 'starttls'; return self.advertised
    def starttls(self, *, context):
        self.events.append('starttls')
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        if self.tls_failure: raise ssl.SSLCertVerificationError('synthetic TLS refusal')
        self.secure = True
        return 220, b'ok'
    def login(self, *args):
        assert self.secure, 'Never authenticate before TLS'
        self.events.append('login')
    def send_message(self, message, **envelope):
        self.events.append('send')
        self.messages.append((message, envelope))
        return {}


@pytest.mark.parametrize('port', [465, 587])
def test_one_diagnostic_reuses_transport_with_tls_before_authentication(config, port):
    connection = Connection()
    transport = smtp.SmtpInvitationDelivery(replace(config, port=port), enabled=True, connector=connection)
    assert transport.send_diagnostic('recipient@example.invalid') == {'transport_accepted': True, 'receipt_verified': False}
    assert connection.events == (['connect','ehlo','starttls','ehlo','login','send','close'] if port == 587
                                  else ['connect','login','send','close'])
    message, envelope = connection.messages[0]
    assert envelope['to_addrs'] == ['recipient@example.invalid']
    assert message['Cc'] is None and message['Bcc'] is None
    assert '/invitation' not in message.get_content() and 'Code confidentiel' not in message.get_content()


@pytest.mark.parametrize('fault', ['missing_starttls', 'certificate_failure'])
def test_tls_refusal_never_authenticates_or_sends(config, fault, caplog, capsys):
    connection = Connection(advertised=fault != 'missing_starttls', tls_failure=fault == 'certificate_failure')
    transport = smtp.SmtpInvitationDelivery(config, enabled=True, connector=connection)
    with pytest.raises(smtp.InvitationMailUnavailable) as caught:
        transport.send_diagnostic('recipient@example.invalid')
    assert str(caught.value) == 'INVITATION_MAIL_UNAVAILABLE' and caught.value.__context__ is None
    assert 'login' not in connection.events and 'send' not in connection.events
    assert not caplog.records and not capsys.readouterr().out


@pytest.mark.parametrize('change', [{'port':25}, {'password':''}, {'host':''},
                                  {'sender':'other@gmail.com'}, {'application_origin':'http://localhost'}])
def test_incomplete_or_invalid_configuration_is_refused(config, change):
    with pytest.raises(smtp.InvitationMailUnavailable):
        smtp.SmtpInvitationDelivery(replace(config, **change), enabled=True).validate_config()


def test_disabled_transport_and_unverified_context_never_connect(config):
    connection = Connection()
    transport = smtp.SmtpInvitationDelivery(config, connector=connection)
    transport.validate_config()  # An offline check does not enable sending.
    with pytest.raises(smtp.InvitationMailUnavailable): transport.send_diagnostic('recipient@example.invalid')
    assert connection.events == []
    transport.enabled = True
    transport.context.check_hostname = False
    with pytest.raises(smtp.InvitationMailUnavailable): transport.send_diagnostic('recipient@example.invalid')
    assert connection.events == []


@pytest.fixture
def private_file(tmp_path, monkeypatch):
    path = tmp_path / 'smtp.json'
    monkeypatch.setattr(private, 'PRIVATE_PATH', path)
    monkeypatch.setattr(private, '_check_private_file', lambda path: None)
    decrypt = Mock(return_value='synthetic-not-a-google-secret')
    monkeypatch.setattr(private, '_decrypt_password', decrypt)
    return path, decrypt


def serialized(config):
    return dict(host=config.host, port=config.port, sender=config.sender, username=config.username,
                password='synthetic-protected-blob', application_origin=config.application_origin)


def test_private_loader_validates_without_connecting_or_enabling(config, private_file):
    path, decrypt = private_file
    path.write_text(json.dumps(serialized(config)), encoding='utf-8')
    loaded = private.load_smtp_config()
    assert loaded == config
    assert smtp.SmtpInvitationDelivery(loaded).enabled is False
    decrypt.assert_called_once()


@pytest.mark.skipif(os.name != 'nt', reason='Windows reparse contract')
def test_private_loader_rejects_reparse_path_before_acl_subprocess(tmp_path, monkeypatch):
    path = tmp_path / 'smtp.json'
    monkeypatch.setattr(private, 'PRIVATE_PATH', path)
    monkeypatch.setattr(Path, 'lstat', lambda path: SimpleNamespace(st_file_attributes=0x400))
    probe = Mock(); monkeypatch.setattr(private.subprocess, 'run', probe)
    with pytest.raises(ValueError): private._check_private_file(path)
    probe.assert_not_called()


@pytest.mark.parametrize('fault', ['missing', 'missing_field', 'extra_field', 'duplicate_field', 'invalid_json', 'unsafe_acl', 'bad_dpapi'])
def test_private_loader_refuses_missing_invalid_or_unprotected_files(config, private_file, monkeypatch, fault, caplog, capsys):
    path, decrypt = private_file
    data = serialized(config)
    if fault == 'missing_field': data.pop('username')
    if fault == 'extra_field': data['enabled'] = True
    if fault != 'missing': path.write_text(json.dumps(data), encoding='utf-8')
    if fault == 'duplicate_field': path.write_text('{"host":"one","host":"two"}', encoding='utf-8')
    if fault == 'invalid_json': path.write_text('{', encoding='utf-8')
    if fault == 'unsafe_acl': monkeypatch.setattr(private, '_check_private_file', Mock(side_effect=ValueError('synthetic private detail')))
    if fault == 'bad_dpapi': decrypt.side_effect = ValueError('synthetic private detail')
    with pytest.raises(smtp.InvitationMailUnavailable) as caught: private.load_smtp_config()
    assert caught.value.__context__ is None and not caplog.records
    captured = capsys.readouterr()
    assert not captured.out and not captured.err


@pytest.fixture
def diagnostic():
    path = Path(__file__).resolve().parents[2] / 'infra/development/smtp_diagnostic.py'
    spec = importlib.util.spec_from_file_location('smtp_diagnostic_test', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def test_diagnostic_default_is_offline(config, diagnostic, monkeypatch, capsys):
    monkeypatch.setattr('sys.argv', ['smtp_diagnostic.py'])
    monkeypatch.setattr(diagnostic, 'load_smtp_config', lambda: config)
    assert diagnostic.main() == 0
    assert 'TRANSPORT_DISABLED' in capsys.readouterr().out


def test_diagnostic_requires_tty_before_loading_credentials(diagnostic, monkeypatch):
    monkeypatch.setattr('sys.argv', ['smtp_diagnostic.py','--send-one'])
    monkeypatch.setattr('sys.stdin.isatty', lambda: False)
    loader = Mock(); monkeypatch.setattr(diagnostic, 'load_smtp_config', loader)
    assert diagnostic.main() == 1
    loader.assert_not_called()


def test_diagnostic_wrong_confirmation_never_loads_credentials(diagnostic, monkeypatch):
    monkeypatch.setattr('sys.argv', ['smtp_diagnostic.py','--send-one'])
    monkeypatch.setattr('sys.stdin.isatty', lambda: True)
    monkeypatch.setattr('sys.stdout.isatty', lambda: True)
    answers = iter(['recipient@example.invalid','NO'])
    monkeypatch.setattr('builtins.input', lambda prompt: next(answers))
    loader = Mock(); monkeypatch.setattr(diagnostic, 'load_smtp_config', loader)
    assert diagnostic.main() == 1
    loader.assert_not_called()


@pytest.mark.parametrize('failure', [False, True])
def test_diagnostic_confirmed_send_is_single_and_never_retried(config, diagnostic, monkeypatch, capsys, failure):
    monkeypatch.setattr('sys.argv', ['smtp_diagnostic.py','--send-one'])
    monkeypatch.setattr('sys.stdin.isatty', lambda: True)
    monkeypatch.setattr('sys.stdout.isatty', lambda: True)
    answers = iter(['recipient@example.invalid','SEND-ONE-SMTP-TEST'])
    monkeypatch.setattr('builtins.input', lambda prompt: next(answers))
    monkeypatch.setattr(diagnostic, 'load_smtp_config', lambda: config)
    connection = Connection()
    if failure:
        def fail_send(*args, **kwargs):
            connection.events.append('send')
            raise RuntimeError('synthetic private detail')
        connection.send_message = fail_send
    monkeypatch.setattr(diagnostic, 'SmtpInvitationDelivery', lambda config, enabled: smtp.SmtpInvitationDelivery(config, enabled=enabled, connector=connection))
    assert diagnostic.main() == (1 if failure else 0)
    assert connection.events.count('send') == 1
    output = capsys.readouterr().out
    assert ('NO_AUTOMATIC_RETRY' if failure else 'RECEPTION_NON_VERIFIEE') in output
    assert 'synthetic private detail' not in output and config.password not in output


@pytest.mark.skipif(os.name != 'nt', reason='Windows DPAPI/ACL contract')
def test_windows_dpapi_roundtrip_and_real_acl_guard(tmp_path, config, monkeypatch):
    # Only a synthetic credential in pytest's temporary directory, never DEV config.
    folder = tmp_path / 'smtp-private'
    path = folder / 'smtp.json'
    folder.mkdir()
    executable = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    script = r'''
$ErrorActionPreference='Stop'
$folder=$env:SMTP_FIXTURE_FOLDER
$sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=[System.Security.AccessControl.DirectorySecurity]::new()
$acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false)
$acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
Set-Acl -LiteralPath $folder -AclObject $acl
$value=ConvertTo-SecureString 'synthetic-not-a-google-secret' -AsPlainText -Force
[Console]::Write((ConvertFrom-SecureString $value))
$value.Dispose()
'''
    def powershell(code):
        result = subprocess.run([str(executable),'-NoProfile','-NonInteractive','-EncodedCommand',
            base64.b64encode(code.encode('utf-16-le')).decode('ascii')],
            env={**{k:v for k,v in os.environ.items() if k.lower() != 'psmodulepath'},
                 'SMTP_FIXTURE_FOLDER':str(folder)}, capture_output=True, timeout=15)
        assert result.returncode == 0, result.stderr.decode('utf-8', errors='replace')
        return result.stdout.decode('ascii')
    encrypted = powershell(script)
    assert private._decrypt_password(encrypted) == config.password
    data = serialized(config); data['password'] = encrypted
    path.write_text(json.dumps(data), encoding='utf-8')
    powershell(r'''
$ErrorActionPreference='Stop'; $file=Join-Path $env:SMTP_FIXTURE_FOLDER 'smtp.json'
$sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=[System.Security.AccessControl.FileSecurity]::new(); $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false)
$acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','Allow'))
Set-Acl -LiteralPath $file -AclObject $acl
''')
    monkeypatch.setattr(private, 'PRIVATE_PATH', path)
    assert private.load_smtp_config() == config
    powershell(r'''
$ErrorActionPreference='Stop'; $file=Join-Path $env:SMTP_FIXTURE_FOLDER 'smtp.json'
$sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=[System.Security.AccessControl.FileSecurity]::new(); $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false)
$acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','Allow'))
$acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new([System.Security.Principal.SecurityIdentifier]::new('S-1-1-0'),'Read','Allow'))
[System.IO.File]::SetAccessControl($file,$acl)
''')
    with pytest.raises(smtp.InvitationMailUnavailable): private.load_smtp_config()
