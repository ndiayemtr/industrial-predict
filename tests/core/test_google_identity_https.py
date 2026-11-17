"""No live listener, private operational files or Google calls. ACLs are simulated;
TLS signatures and SQLite commits are real with disposable synthetic fixtures.
"""
import copy
from datetime import timedelta
import ipaddress
import json
import os
from pathlib import Path
import ssl
import subprocess

from cryptography import x509
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from fastapi.testclient import TestClient
import pytest

from app import google_identity_test as m
from app.b2b_runtime import GoogleSessionLogin
from app.core.caller_session import CallerProviderUnavailable
from app.core.database_runtime import SqlRuntime
from app.core.oidc_client import GoogleOidcClient, OidcClientRejected
from test_google_identity_test import config, NOW, flow, no_network, begin, complete  # noqa: F401


def test_professional_client_still_refuses_gmail(flow, tmp_path):
    store = m.IntegrationTransactionStore(tmp_path / 'professional-fixture.sqlite3', encryption_key=Fernet.generate_key())
    professional = GoogleOidcClient(config=config(), approved_domains=('factory.example',),
        transport=flow['transport'], store=store, clock=lambda: NOW, allowed_return_targets=('identity-test',))
    start = professional._transactions.create(return_target='identity-test')
    flow['nonce'] = start.nonce
    with pytest.raises(OidcClientRejected):
        professional.complete_callback(state=start.state, browser_binding=start.browser_binding,
                                        code='synthetic-code', client_secret='synthetic-secret')


def test_integration_client_cannot_be_bound_to_professional_login(flow, tmp_path):
    client = GoogleOidcClient(config=config(), approved_domains=(), identity_test=True,
        transport=flow['transport'], store=m.IntegrationTransactionStore(tmp_path / 'fixture.sqlite3',
            encryption_key=Fernet.generate_key()), clock=lambda: NOW, allowed_return_targets=('identity-test',))
    # No engine/session: only demonstrate the explicit profile binding rejection.
    with pytest.raises(CallerProviderUnavailable):
        GoogleSessionLogin(client=client, runtime=object.__new__(SqlRuntime))
    start = client._transactions.create(return_target='identity-test')
    flow['nonce'] = start.nonce
    identity = client.complete_callback(state=start.state, browser_binding=start.browser_binding,
                                        code='synthetic-code', client_secret='synthetic-secret')
    assert identity.professional_email_verified is False and identity.access_authorized is False


@pytest.mark.parametrize('changes', [dict(email='other@gmail.com'), dict(email='ndiayemtr+test@gmail.com'),
    dict(email='ndiayemtr@googlemail.com'), dict(email='ndiayemtr@gmail.com', hd='gmail.com'),
    dict(email='synthetic@factory.example', hd='factory.example'), dict(email_verified=False)])
def test_exact_account_not_domain_or_alias_allowlist(flow, changes):
    flow['changes'] = changes
    assert complete(flow, begin(flow)).status_code == 403


def test_integration_policy_cannot_enable_production_or_another_callback(flow, tmp_path):
    store = m.IntegrationTransactionStore(tmp_path / 'fixture.sqlite3', encryption_key=Fernet.generate_key())
    for cfg, domains, targets in (
        (config(deployment_mode='production'), (), ('identity-test',)),
        (config(callback_url='https://other.example/callback'), (), ('identity-test',)),
        (config(), ('gmail.com',), ('identity-test',)), (config(), (), ('predictions',))):
        with pytest.raises(OidcClientRejected):
            GoogleOidcClient(config=cfg, approved_domains=domains, identity_test=True,
                transport=flow['transport'], store=store, clock=lambda: NOW, allowed_return_targets=targets)


def security_snapshot(root, names):
    sid = 'S-1-5-21-1000'
    def rules(inheritance):
        return [dict(sid=who, rights=0x1F01FF, type='Allow', inherited=False,
                     inheritance=inheritance, propagation=0) for who in (sid, 'S-1-5-18', 'S-1-5-32-544')]
    rows = [dict(path=str(root.parent), directory=True, reparse=False, owner='S-1-5-18', protected=False, rules=[]),
            dict(path=str(root), directory=True, reparse=False, owner=sid, protected=True, rules=rules(3))]
    rows.extend(dict(path=str(root / name), directory=False, reparse=False, owner=sid,
                     protected=True, rules=rules(0)) for name in names)
    return dict(sid=sid, rows=rows)


def test_private_metadata_exact_operator_and_three_sids():
    root = m.PRIVATE_ROOT
    snapshot = security_snapshot(root, m.PRIVATE_NAMES)
    m._validate_private_security(snapshot, root, m.PRIVATE_NAMES)
    # Inheritance from the protected root is equally restricted to these SIDs.
    snapshot['rows'][2]['protected'] = False
    for rule in snapshot['rows'][2]['rules']:
        rule['inherited'] = True
    m._validate_private_security(snapshot, root, m.PRIVATE_NAMES)


@pytest.mark.parametrize('case', ['owner', 'root-dacl', 'extra-ace', 'untrusted-sid', 'inherited-root',
    'reparse', 'parent-delete-child', 'parent-write-dac', 'parent-write-owner', 'missing-file', 'file-owner', 'file-write'])
def test_private_metadata_refusals(case):
    root = m.PRIVATE_ROOT
    snapshot = security_snapshot(root, m.PRIVATE_NAMES)
    parent, directory, file = snapshot['rows'][:3]
    if case == 'owner': directory['owner'] = 'S-1-5-18'
    elif case == 'root-dacl': directory['protected'] = False
    elif case == 'extra-ace': directory['rules'].append(copy.deepcopy(directory['rules'][0]))
    elif case == 'untrusted-sid': directory['rules'][0]['sid'] = 'S-1-5-11'
    elif case == 'inherited-root': directory['rules'][0]['inherited'] = True
    elif case == 'reparse': file['reparse'] = True
    elif case.startswith('parent-'):
        right = {'parent-delete-child': 0x40, 'parent-write-dac': 0x40000, 'parent-write-owner': 0x80000}[case]
        parent['rules'].append(dict(sid='S-1-5-11', rights=right, type='Allow', propagation=0))
    elif case == 'missing-file': snapshot['rows'].pop()
    elif case == 'file-owner': file['owner'] = 'S-1-5-18'
    elif case == 'file-write': file['rules'][0]['rights'] = 0x1F01FF | 0x10000000
    with pytest.raises(ValueError):
        m._validate_private_security(snapshot, root, m.PRIVATE_NAMES)


def test_native_powershell_child_environment_is_separate(monkeypatch):
    environment = dict(os.environ)
    expected = security_snapshot(m.PRIVATE_ROOT, m.PRIVATE_NAMES)
    def inspect(args, **kwargs):
        native = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0'
        assert args[0] == str(native / 'powershell.exe')
        assert kwargs['env']['PSModulePath'] == str(native / 'Modules')
        assert 'Get-Acl' in args[-1] and 'Get-Content' not in args[-1]
        assert kwargs['capture_output'] and kwargs['text']
        return subprocess.CompletedProcess(args, 0, json.dumps(expected), '')
    monkeypatch.setattr(m.subprocess, 'run', inspect)
    assert m._capture_private_security([m.PRIVATE_ROOT]) == expected
    assert dict(os.environ) == environment


def test_private_paths_missing_files_redirects_and_hardlinks(tmp_path, monkeypatch):
    monkeypatch.setattr(m, 'PRIVATE_ROOT', tmp_path)
    name = m.PRIVATE_NAMES[0]
    with pytest.raises(FileNotFoundError): m._private_file(tmp_path, name)
    path = tmp_path / name
    path.write_bytes(b'SYNTHETIC_ONLY')
    assert m._private_file(tmp_path, name) == path
    with pytest.raises(ValueError): m._private_file(tmp_path, '../outside')
    actual_resolve = Path.resolve
    def redirect(self, *args, **kwargs):
        return tmp_path / 'outside' if self == path else actual_resolve(self, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(Path, 'resolve', redirect)
        with pytest.raises(ValueError): m._private_file(tmp_path, name)
    os.link(path, tmp_path / 'hardlink')
    with pytest.raises(ValueError): m._private_file(tmp_path, name)


@pytest.fixture
def private_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(m, 'PRIVATE_ROOT', tmp_path)
    monkeypatch.setattr(m, '_private_windows_directory', lambda root: None)
    monkeypatch.setattr(m, '_validate_tls', lambda *args: None)
    values = {name: b'SYNTHETIC_TLS_FIXTURE_ONLY' for name in m.PRIVATE_NAMES}
    values[m.PRIVATE_NAMES[0]] = b'synthetic-client-secret\n'
    values[m.PRIVATE_NAMES[1]] = Fernet.generate_key() + b'\n'
    for name, value in values.items(): (tmp_path / name).write_bytes(value)
    return tmp_path


def test_private_inputs_require_valid_key_and_secret(private_inputs):
    root = private_inputs
    values, secret, key = m._load_private_runtime(root)
    assert secret == 'synthetic-client-secret' and len(key) == 44
    (root / m.PRIVATE_NAMES[1]).write_bytes(b'not-a-key')
    with pytest.raises(ValueError): m._load_private_runtime(root)
    (root / m.PRIVATE_NAMES[1]).write_bytes(Fernet.generate_key())
    (root / m.PRIVATE_NAMES[0]).write_bytes(b'bad secret with spaces')
    with pytest.raises(ValueError): m._load_private_runtime(root)
    assert not (root / m.DATABASE_NAME).exists()


def test_missing_required_input_fails_before_sqlite_creation(private_inputs):
    for name in m.PRIVATE_NAMES:
        content = (private_inputs / name).read_bytes()
        (private_inputs / name).unlink()  # Disposable fixture, never operational files.
        with pytest.raises(FileNotFoundError): m._load_private_runtime(private_inputs)
        assert not (private_inputs / m.DATABASE_NAME).exists()
        (private_inputs / name).write_bytes(content)


def test_local_https_options_static_routes_and_file_change_refusal(private_inputs, monkeypatch):
    build = private_inputs / 'angular-build'
    build.mkdir()
    (build / 'index.html').write_text('<html>synthetic Angular identity build</html>')
    (build / 'main.js').write_text('/* synthetic asset */')
    monkeypatch.setattr(m, 'ANGULAR_BUILD', build)
    app, options = m.prepare_local_https()
    assert options['host'] == '127.0.0.1' and options['port'] == 4443
    assert options['proxy_headers'] is False and options['forwarded_allow_ips'] == ''
    assert options['workers'] == 1 and options['reload'] is False and options['access_log'] is False
    assert options['ssl_version'] == ssl.PROTOCOL_TLS_SERVER
    assert ssl.SSLContext(options['ssl_version']).minimum_version >= ssl.TLSVersion.TLSv1_2
    assert options['ssl_keyfile'] == str(private_inputs / m.PRIVATE_NAMES[3])
    assert options['ssl_certfile'] == str(private_inputs / m.PRIVATE_NAMES[2])
    with TestClient(app, base_url=m.ORIGIN, follow_redirects=False) as browser:
        assert browser.get('/').headers['location'] == '/connexion'
        assert browser.get('/connexion').status_code == 200
        assert browser.get('/connexion').headers['cross-origin-opener-policy'] == 'same-origin-allow-popups'
        assert browser.get('/main.js').status_code == 200
        for path in ('/api/v1/auth/me', '/api/v1/auth/logout', '/api/v1/companies', '/companies',
                     '/auth/oidc/google/start', '/docs', '/openapi.json', '/index.html', '/../private.key'):
            assert browser.get(path).status_code == 404, path
        assert browser.get(m.READINESS).status_code == 200
        assert browser.get('/connexion', headers={'Host': 'evil.example'}).status_code == 503
        for header in ('Forwarded', 'X-Forwarded-Proto', 'X-Forwarded-Host', 'X-Forwarded-For'):
            assert browser.get('/connexion', headers={header: 'synthetic'}).status_code == 400
        (private_inputs / m.PRIVATE_NAMES[0]).write_bytes(b'changed-synthetic-secret')
        assert browser.get(m.READINESS).status_code == 503
        assert browser.get(m.START).status_code == 503


def test_cli_requires_explicit_https_and_exact_public_inputs(monkeypatch):
    monkeypatch.setattr(m, 'prepare_local_https', lambda: pytest.fail('must not inspect private inputs'))
    for arguments in ([], ['--integration-test'], ['--integration-test', '--local-https', '--client-id', 'other',
                       '--test-account', m.IDENTITY_TEST_ACCOUNT]):
        monkeypatch.setattr('sys.argv', ['identity-test', *arguments])
        with pytest.raises(SystemExit) as error: m.main()
        assert error.value.code == 2


@pytest.fixture(scope='module')
def tls_fixture():
    # Synthetic signing keys stay in memory. No operational TLS file is created.
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'SYNTHETIC ONLY CA')])
    ca = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(ca_key.public_key())
        .serial_number(1).not_valid_before(NOW - timedelta(days=1)).not_valid_after(NOW + timedelta(days=2))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
        .sign(ca_key, hashes.SHA256()))
    def leaf(host='localhost', expired=False, is_ca=False, eku=ExtendedKeyUsageOID.SERVER_AUTH):
        return (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'SYNTHETIC ONLY')]))
            .issuer_name(ca.subject).public_key(server_key.public_key()).serial_number(2)
            .not_valid_before(NOW - timedelta(hours=2)).not_valid_after(NOW + timedelta(hours=-1 if expired else 1))
            .add_extension(x509.BasicConstraints(ca=is_ca, path_length=None), critical=True)
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(host), x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False)
            .add_extension(x509.ExtendedKeyUsage([eku]), critical=False)
            .add_extension(x509.KeyUsage(True, False, True, False, False, False, False, False, False), critical=True)
            .sign(ca_key, hashes.SHA256()))
    key_bytes = server_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    return ca.public_bytes(serialization.Encoding.DER), key_bytes, leaf


def test_local_certificate_chain_and_identity(tls_fixture):
    ca, key, leaf = tls_fixture
    m._validate_tls(leaf().public_bytes(serialization.Encoding.PEM), key, ca, NOW)


@pytest.mark.parametrize('changes', [dict(host='wrong.example'), dict(expired=True), dict(is_ca=True),
                                    dict(eku=ExtendedKeyUsageOID.CLIENT_AUTH)])
def test_invalid_local_certificates_rejected(tls_fixture, changes):
    ca, key, leaf = tls_fixture
    with pytest.raises(ValueError):
        m._validate_tls(leaf(**changes).public_bytes(serialization.Encoding.PEM), key, ca, NOW)


def test_local_certificate_key_mismatch_rejected(tls_fixture):
    ca, key, leaf = tls_fixture
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    with pytest.raises(ValueError):
        m._validate_tls(leaf().public_bytes(serialization.Encoding.PEM), other, ca, NOW)
