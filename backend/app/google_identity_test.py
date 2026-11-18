"""Opt-in integration-only identity check. No B2B runtime or application session.

Transactions use the existing manager/client and an encrypted, committed SQLite
adapter. A private Fernet key is mandatory; startup invalidates pending attempts.
No Google identity or credential is returned to the browser.
"""
import argparse
from contextlib import closing, asynccontextmanager
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import ssl
import sys

from cryptography.fernet import Fernet
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from starlette.staticfiles import StaticFiles
import httpx

from app.api.routes.b2b_login import popup_response
from app.core.oidc_client import GoogleOidcClient, IDENTITY_TEST_ACCOUNT, OidcClientRejected, OidcClientUnavailable
from app.core.oidc_config import OidcConfig
from app.core.oidc_transactions import (
    ConsumptionReceipt, ConsumeStatus, InsertStatus, OidcTransaction,
    TransactionCommitUncertain, TransactionError, TransactionStoreUnavailable,
)

ORIGIN = 'https://localhost:4443'
START = '/auth/integration/google/start'
READINESS = '/auth/integration/google/readiness'
CALLBACK = '/auth/oidc/google/callback'
BRIDGE = 'industrial-predict:google-identity-test:v1'
COOKIE = '__Host-industrial-google-identity-test'
PRIVATE_ROOT = Path('D:/IndustrialPredict-OIDC-Isolated')
APPROVED_CLIENT_ID = '518062606827-f0qridk261ppj5cadj651b96u98oqnuf.apps.googleusercontent.com'
ANGULAR_BUILD = Path(__file__).resolve().parents[2] / 'frontend/dist/industrial-predict-ui-google-identity-test/browser'
PRIVATE_NAMES = ('google-identity-test-client-secret.txt', 'google-identity-test-fernet.key',
                 'google-identity-test-localhost.pem', 'google-identity-test-localhost-key.pem',
                 'google-identity-test-local-ca.cer')
DATABASE_NAME = 'google-identity-test.sqlite3'
HEADERS = {'Cache-Control': 'no-store', 'Pragma': 'no-cache', 'Referrer-Policy': 'no-referrer'}


class IntegrationTransactionStore:
    """Disk-backed atomic transactions; no plaintext verifier/nonce in journals.

    One local process, local filesystem only. FULL synchronous DELETE journals;
    BEGIN IMMEDIATE serializes consumers. A commit exception never confirms an
    operation. Expired ciphertext is purged on insert; validity is checked on
    every consume. This adapter is never installed in the professional runtime.
    """
    def __init__(self, path: Path, *, encryption_key: bytes):
        if type(encryption_key) is not bytes:
            raise TransactionStoreUnavailable()
        try:
            self._cipher = Fernet(encryption_key)
        except Exception:
            raise TransactionStoreUnavailable() from None
        self.path = path.absolute()
        if self.path.resolve() != self.path or not self.path.parent.is_dir():
            raise TransactionStoreUnavailable()
        # Refuse aliases and special files, including hardlinks to another DB.
        if self.path.exists():
            self._check_file()
        else:
            descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
        self._check_file()
        with closing(self._connect()) as db:
            application_id = db.execute('PRAGMA application_id').fetchone()[0]
            tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if application_id not in (0, 0x4F494454) or (application_id == 0 and tables):
                raise TransactionStoreUnavailable()
            db.execute('PRAGMA application_id=1330201684')
            db.execute('CREATE TABLE IF NOT EXISTS identity_test_transactions ('
                       'transaction_id TEXT PRIMARY KEY, state_digest TEXT UNIQUE NOT NULL, '
                       'binding_digest TEXT NOT NULL, policy_digest TEXT NOT NULL, '
                       'contract TEXT NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, '
                       'payload BLOB NOT NULL)')
            # Preserve the integration contract even with a persisted key:
            # each authorized single-process start requires a fresh attempt.
            db.execute('DELETE FROM identity_test_transactions')

    def _check_file(self):
        info = self.path.lstat()
        if (self.path.resolve() != self.path or not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1 or (os.name != 'nt' and info.st_mode & 0o077)):
            raise TransactionStoreUnavailable()

    def _connect(self):
        self._check_file()
        db = sqlite3.connect(self.path, isolation_level=None, timeout=5)
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA secure_delete=ON')
        return db

    def _run(self, operation):
        try:
            with closing(self._connect()) as db:
                db.execute('BEGIN IMMEDIATE')
                result = operation(db)
                try:
                    db.commit()
                except Exception:
                    raise TransactionCommitUncertain() from None
                return result
        except TransactionCommitUncertain:
            raise
        except Exception:
            raise TransactionStoreUnavailable() from None

    def insert_new(self, transaction):
        values = asdict(transaction)
        values['created_at'] = transaction.created_at.isoformat()
        values['expires_at'] = transaction.expires_at.isoformat()
        ciphertext = self._cipher.encrypt(json.dumps(values, separators=(',', ':')).encode())

        def operation(db):
            db.execute('DELETE FROM identity_test_transactions WHERE expires_at<=?', (values['created_at'],))
            try:
                db.execute('INSERT INTO identity_test_transactions VALUES (?,?,?,?,?,?,?,?)', (
                    transaction.transaction_id, transaction.state_digest, transaction.browser_binding_digest,
                    transaction.policy_digest, transaction.contract_version, values['created_at'],
                    values['expires_at'], ciphertext))
            except sqlite3.IntegrityError:
                return InsertStatus.COLLISION
            return InsertStatus.CONFIRMED
        return self._run(operation)

    def consume(self, condition):
        def operation(db):
            parameters = (condition.state_digest, condition.browser_binding_digest, condition.policy_digest,
                          condition.contract_version, condition.now.isoformat(), condition.now.isoformat())
            row = db.execute('SELECT transaction_id,payload FROM identity_test_transactions WHERE '
                             'state_digest=? AND binding_digest=? AND policy_digest=? AND contract=? '
                             'AND created_at<=? AND expires_at>?', parameters).fetchone()
            if row is None:
                return ConsumptionReceipt(ConsumeStatus.REJECTED)
            db.execute('DELETE FROM identity_test_transactions WHERE transaction_id=?', (row[0],))
            try:
                values = json.loads(self._cipher.decrypt(row[1]))
                values['created_at'] = datetime.fromisoformat(values['created_at'])
                values['expires_at'] = datetime.fromisoformat(values['expires_at'])
                transaction = OidcTransaction(**values)
            except Exception:
                # Restart/tampering: burn the attempt, never reconstruct secrets.
                return ConsumptionReceipt(ConsumeStatus.REJECTED)
            return ConsumptionReceipt(ConsumeStatus.CONFIRMED, transaction)
        return self._run(operation)


def create_identity_test_app(*, integration_test=False, config, transaction_file, encryption_key,
                             client_secret_loader, angular_directory=None, transport=None,
                             clock=lambda: datetime.now(timezone.utc)):
    if (integration_test is not True or type(config) is not OidcConfig
            or config.callback_url != ORIGIN + CALLBACK or config.deployment_mode != 'development'
            or config.allow_http_loopback_callback or not callable(client_secret_loader)):
        raise ValueError('EXPLICIT_GOOGLE_IDENTITY_INTEGRATION_REQUIRED')
    if angular_directory is not None:
        angular_directory = Path(angular_directory).absolute()
        if (angular_directory.resolve(strict=True) != angular_directory
                or (angular_directory / 'index.html').resolve(strict=True) != angular_directory / 'index.html'
                or not (angular_directory / 'index.html').is_file()):
            raise ValueError('IDENTITY_TEST_ANGULAR_BUILD_REQUIRED')
    store = IntegrationTransactionStore(Path(transaction_file), encryption_key=encryption_key)
    owned_transport = transport is None
    transport = transport if transport is not None else httpx.HTTPTransport(verify=True, retries=0)
    client = GoogleOidcClient(config=config, approved_domains=(), store=store, identity_test=True,
                              transport=transport, clock=clock, allowed_return_targets=('identity-test',))

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            if owned_transport:
                transport.close()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    @app.middleware('http')
    async def exact_public_origin(request, call_next):
        if request.url.scheme + '://' + request.url.netloc != ORIGIN:
            return JSONResponse({'detail': 'IDENTITY_TEST_UNAVAILABLE'}, status_code=503, headers=HEADERS)
        if any(name.lower() == 'forwarded' or name.lower().startswith('x-forwarded-')
               for name in request.headers.keys()):
            return JSONResponse({'detail': 'FORWARDED_HEADERS_FORBIDDEN'}, status_code=400, headers=HEADERS)
        return await call_next(request)

    def qualified(request):
        origins = request.headers.getlist('origin')
        sites = request.headers.getlist('sec-fetch-site')
        return (request.url.scheme + '://' + request.url.netloc == ORIGIN
                and len(origins) <= 1 and (not origins or origins == [ORIGIN])
                and len(sites) <= 1 and (not sites or sites == ['same-origin']))

    def secret():
        value = client_secret_loader()
        if type(value) is not str or not 1 <= len(value) <= 4096 or any(not 33 <= ord(c) <= 126 for c in value):
            raise ValueError('INTEGRATION_SECRET_UNAVAILABLE')
        return value

    @app.get(READINESS)
    def readiness(request: Request):
        try:
            if not qualified(request):
                raise ValueError()
            secret()
            return JSONResponse({'profile': 'google-identity-integration', 'bridgeVersion': BRIDGE}, headers=HEADERS)
        except Exception:
            return JSONResponse({'detail': 'IDENTITY_TEST_UNAVAILABLE'}, status_code=503, headers=HEADERS)

    @app.get(START)
    def start(request: Request):
        try:
            if not qualified(request):
                raise ValueError()
            secret()
            transaction = client._transactions.create(return_target='identity-test')
            response = RedirectResponse(client.authorization_url(transaction), status_code=302, headers=HEADERS)
            response.set_cookie(COOKIE, transaction.browser_binding, secure=True, httponly=True,
                                samesite='lax', path='/', max_age=config.transaction_ttl_seconds)
            return response
        except Exception:
            return JSONResponse({'detail': 'IDENTITY_TEST_UNAVAILABLE'}, status_code=503, headers=HEADERS)

    @app.get(CALLBACK)
    def callback(request: Request):
        if request.url.scheme + '://' + request.url.netloc != ORIGIN:
            return JSONResponse({'detail': 'IDENTITY_TEST_UNAVAILABLE'}, status_code=503, headers=HEADERS)
        payload = {'kind': BRIDGE, 'error': 'denied'}
        status = 403
        try:
            # Cross-site top-level navigation from Google is expected here.
            # Host/scheme remain exact. The one-use state + HttpOnly binding,
            # rather than Sec-Fetch-Site, correlate this provider callback.
            origins = request.headers.getlist('origin')
            if len(origins) > 1 or (origins and origins != [ORIGIN]):
                raise ValueError()
            bindings = [part.strip().split('=', 1)[0] for header in request.headers.getlist('cookie')
                        for part in header.split(';')]
            states = request.query_params.getlist('state')
            codes = request.query_params.getlist('code')
            if len(states) != 1 or bindings.count(COOKIE) != 1 or not request.cookies.get(COOKIE):
                raise ValueError()
            if 'error' in request.query_params:
                client._transactions.consume(state=states[0], browser_binding=request.cookies[COOKIE],
                                             callback_outcome='provider_error')
                raise ValueError()
            if len(codes) != 1:
                raise ValueError()
            client.complete_callback(state=states[0], browser_binding=request.cookies[COOKIE],
                                     code=codes[0], client_secret=secret())
            payload = {'kind': BRIDGE, 'verified': True, 'professionalAccess': False}
            status = 200
        except (OidcClientUnavailable, TransactionStoreUnavailable, TransactionCommitUncertain):
            payload = {'kind': BRIDGE, 'error': 'unavailable'}
            status = 503
        except (OidcClientRejected, TransactionError, ValueError):
            pass
        except Exception:
            payload = {'kind': BRIDGE, 'error': 'unavailable'}
            status = 503
        response = popup_response(payload, origin=ORIGIN, status_code=status)
        response.delete_cookie(COOKIE, secure=True, httponly=True, samesite='lax', path='/')
        return response

    if angular_directory is not None:
        class IdentityTestFiles(StaticFiles):
            async def get_response(self, path, scope):
                if path == 'connexion':
                    return FileResponse(angular_directory / 'index.html', headers={**HEADERS,
                        'Cross-Origin-Opener-Policy': 'same-origin-allow-popups',
                        'X-Content-Type-Options': 'nosniff'})
                if path == '.':
                    return RedirectResponse('/connexion', headers=HEADERS)
                # Only generated static assets; never a fallback for an API or
                # business URL. Angular's existing guard also closes navigation.
                if (path.startswith(('api', 'auth', '__', 'docs', 'redoc', 'health', 'openapi'))
                        or Path(path).suffix not in {'.js', '.css', '.svg', '.png', '.ico', '.woff', '.woff2', '.webp'}):
                    return JSONResponse({'detail': 'Not Found'}, status_code=404, headers=HEADERS)
                response = await super().get_response(path, scope)
                response.headers['Cross-Origin-Opener-Policy'] = 'same-origin-allow-popups'
                response.headers['X-Content-Type-Options'] = 'nosniff'
                return response
        app.mount('/', IdentityTestFiles(directory=angular_directory, follow_symlink=False))
    return app


def _capture_private_security(paths):
    """Read native NTFS metadata only; no secret content or global environment change."""
    native = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0'
    environment = os.environ.copy()
    environment['PSModulePath'] = str(native / 'Modules')
    encoded = json.dumps([str(path) for path in paths]).replace("'", "''")
    script = """
$ErrorActionPreference='Stop'
$paths=ConvertFrom-Json '%s'
$rows=@(foreach ($path in $paths) {
 $item=Get-Item -LiteralPath $path -Force
 $acl=Get-Acl -LiteralPath $path
 $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]) | ForEach-Object {
  @{sid=$_.IdentityReference.Value;rights=[int64]$_.FileSystemRights;inherited=$_.IsInherited;inheritance=[int]$_.InheritanceFlags;propagation=[int]$_.PropagationFlags;type=$_.AccessControlType.ToString()}
 })
 @{path=$item.FullName;directory=$item.PSIsContainer;reparse=(($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0);owner=$acl.GetOwner([Security.Principal.SecurityIdentifier]).Value;protected=$acl.AreAccessRulesProtected;rules=$rules}
})
@{sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value;rows=$rows} | ConvertTo-Json -Depth 6 -Compress
""" % encoded
    result = subprocess.run([str(native / 'powershell.exe'), '-NoLogo', '-NoProfile', '-NonInteractive',
                             '-Command', script], capture_output=True, text=True, env=environment)
    if result.returncode:
        raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
    return json.loads(result.stdout)


def _validate_private_security(snapshot, root, names):
    """Pure checks so denial cases can be tested without changing real ACLs."""
    sid = snapshot['sid']
    allowed = {sid, 'S-1-5-18', 'S-1-5-32-544'}
    if not isinstance(sid, str) or not sid.startswith('S-1-5-21-') or len(allowed) != 3:
        raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
    rows = snapshot['rows']
    expected = {str(root.parent), str(root), *(str(root / name) for name in names)}
    if len(rows) != len(expected) or {row['path'] for row in rows} != expected:
        raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
    for row in rows:
        if row['reparse']:
            raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
        if row['path'] == str(root.parent):
            if not row['directory']:
                raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
            for rule in row['rules']:
                if (not rule['propagation'] & 2 and rule['type'] == 'Allow'
                        and rule['sid'] not in allowed and rule['rights'] & 0x100C0040):
                    raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
            continue
        is_root = row['path'] == str(root)
        rules = row['rules']
        if (row['owner'] != sid or row['directory'] is not is_root or len(rules) != 3
                or {rule['sid'] for rule in rules} != allowed or (is_root and not row['protected'])):
            raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
        for rule in rules:
            if (rule['type'] != 'Allow' or rule['rights'] != 0x1F01FF or rule['propagation'] != 0
                    or rule['inheritance'] != (3 if is_root else 0) or (is_root and rule['inherited'])):
                raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
        # Files may inherit ONLY the three trusted ACEs from the protected root.


def _private_file(root, name):
    if root != PRIVATE_ROOT or name not in (*PRIVATE_NAMES, DATABASE_NAME):
        raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
    path = root / name
    if (root.resolve(strict=True) != root or path.resolve(strict=True) != path
            or not path.is_file() or path.stat().st_nlink != 1
            or getattr(path.lstat(), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
    return path


def _private_windows_directory(root):
    if os.name != 'nt' or root != PRIVATE_ROOT or root.resolve(strict=True) != root:
        raise ValueError('PRIVATE_IDENTITY_TEST_DIRECTORY_REQUIRED')
    names = list(PRIVATE_NAMES)
    if (root / DATABASE_NAME).exists():
        names.append(DATABASE_NAME)
    paths = [root.parent, root]
    paths.extend(_private_file(root, name) for name in names)
    _validate_private_security(_capture_private_security(paths), root, names)


def _validate_tls(certificate, private_key, ca_der, now):
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID
    import ipaddress
    cert = x509.load_pem_x509_certificate(certificate)
    ca = x509.load_der_x509_certificate(ca_der)
    key = serialization.load_pem_private_key(private_key, password=None)
    ca.verify_directly_issued_by(ca)
    cert.verify_directly_issued_by(ca)
    if not (ca.not_valid_before_utc <= now < ca.not_valid_after_utc
            and cert.not_valid_before_utc <= now < cert.not_valid_after_utc <= ca.not_valid_after_utc
            and ca.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
            and ca.extensions.get_extension_for_class(x509.KeyUsage).value.key_cert_sign
            and not cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
            and cert.extensions.get_extension_for_class(x509.KeyUsage).value.digital_signature
            and isinstance(key, rsa.RSAPrivateKey) and key.key_size >= 2048
            and isinstance(ca.public_key(), rsa.RSAPublicKey) and ca.public_key().key_size >= 2048
            and cert.signature_hash_algorithm.name in ('sha256', 'sha384', 'sha512')
            and ca.signature_hash_algorithm.name in ('sha256', 'sha384', 'sha512')
            and cert.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
            == key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)):
        raise ValueError('IDENTITY_TEST_TLS_REJECTED')
    san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    eku = cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
    if ('localhost' not in san.get_values_for_type(x509.DNSName)
            or ipaddress.ip_address('127.0.0.1') not in san.get_values_for_type(x509.IPAddress)
            or list(eku) != [ExtendedKeyUsageOID.SERVER_AUTH]):
        raise ValueError('IDENTITY_TEST_TLS_REJECTED')


def _load_private_runtime(root):
    import base64
    import re
    _private_windows_directory(root)
    values = {}
    for name in PRIVATE_NAMES:
        path = _private_file(root, name)
        if not 0 < path.stat().st_size <= (4098 if name.endswith('.txt') else 32768):
            raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
        values[name] = path.read_bytes()
    secret = values[PRIVATE_NAMES[0]].decode('ascii').removesuffix('\n').removesuffix('\r')
    if not 1 <= len(secret) <= 4096 or any(not 33 <= ord(c) <= 126 for c in secret):
        raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
    key = values[PRIVATE_NAMES[1]].removesuffix(b'\n').removesuffix(b'\r')
    if (not re.fullmatch(rb'[A-Za-z0-9_-]{43}=', key)
            or base64.urlsafe_b64encode(base64.urlsafe_b64decode(key)) != key):
        raise ValueError('PRIVATE_IDENTITY_TEST_FILES_REJECTED')
    Fernet(key)
    _validate_tls(values[PRIVATE_NAMES[2]], values[PRIVATE_NAMES[3]], values[PRIVATE_NAMES[4]],
                  datetime.now(timezone.utc))
    return values, secret, key


def prepare_local_https():
    """Fail closed before binding a listener. Never generates missing inputs."""
    import hashlib
    values, secret, encryption_key = _load_private_runtime(PRIVATE_ROOT)
    fingerprints = {name: hashlib.sha256(value).digest() for name, value in values.items()}
    def load_secret():
        _private_windows_directory(PRIVATE_ROOT)
        for name, expected in fingerprints.items():
            if hashlib.sha256(_private_file(PRIVATE_ROOT, name).read_bytes()).digest() != expected:
                raise ValueError('PRIVATE_IDENTITY_TEST_FILES_CHANGED')
        return secret
    config = OidcConfig(issuer='https://accounts.google.com', client_id=APPROVED_CLIENT_ID,
        callback_url=ORIGIN + CALLBACK, signature_algorithms=('RS256',), deployment_mode='development',
        transaction_ttl_seconds=300, clock_skew_seconds=30, max_id_token_age_seconds=300)
    app = create_identity_test_app(integration_test=True, config=config, encryption_key=encryption_key,
        transaction_file=PRIVATE_ROOT / DATABASE_NAME, client_secret_loader=load_secret,
        angular_directory=ANGULAR_BUILD)
    load_secret()  # Includes the newly created SQLite file's real NTFS ACL.
    options = dict(host='127.0.0.1', port=4443, workers=1, reload=False, access_log=False,
                   log_level='critical', proxy_headers=False, forwarded_allow_ips='',
                   ssl_version=ssl.PROTOCOL_TLS_SERVER,
                   ssl_certfile=str(PRIVATE_ROOT / PRIVATE_NAMES[2]),
                   ssl_keyfile=str(PRIVATE_ROOT / PRIVATE_NAMES[3]))
    return app, options


def main():
    parser = argparse.ArgumentParser(description='Explicit local HTTPS Google identity integration')
    parser.add_argument('--integration-test', action='store_true', required=True)
    parser.add_argument('--local-https', action='store_true', required=True)
    parser.add_argument('--client-id', choices=(APPROVED_CLIENT_ID,), required=True)
    parser.add_argument('--test-account', choices=(IDENTITY_TEST_ACCOUNT,), required=True)
    parser.parse_args()
    try:
        app, options = prepare_local_https()
        print('IDENTITY_TEST_PREPARATION_COMPLETE', file=sys.stderr, flush=True)
        import uvicorn
        print('IDENTITY_TEST_HTTPS_START_ATTEMPT', file=sys.stderr, flush=True)
        try:
            uvicorn.run(app, **options)
        except SystemExit as error:
            if error.code not in (None, 0):
                # Preserve numeric failures. Never render a string/object exit
                # payload, which could contain sensitive exception details.
                code = error.code if type(error.code) is int else 1
                print(f'IDENTITY_TEST_HTTPS_START_FAILED exit_code={code}', file=sys.stderr, flush=True)
                raise SystemExit(code) from None
            raise
        except Exception:
            print('IDENTITY_TEST_HTTPS_START_FAILED exit_code=1', file=sys.stderr, flush=True)
            raise SystemExit(1) from None
    except Exception:
        raise SystemExit('IDENTITY_TEST_CONFIGURATION_REJECTED') from None


if __name__ == '__main__':
    main()
