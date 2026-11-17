"""Opt-in integration-only identity check. No B2B runtime or application session.

Transactions use the existing manager/client and an encrypted, committed SQLite
adapter. The encryption key stays in this process: restart invalidates pending
attempts. No Google identity or credential is returned to the browser.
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

from cryptography.fernet import Fernet
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
import httpx

from app.api.routes.b2b_login import popup_response
from app.core.oidc_client import GoogleOidcClient, OidcClientRejected, OidcClientUnavailable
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
HEADERS = {'Cache-Control': 'no-store', 'Pragma': 'no-cache', 'Referrer-Policy': 'no-referrer'}


class IntegrationTransactionStore:
    """Disk-backed atomic transactions; no plaintext verifier/nonce in journals.

    One local process, local filesystem only. FULL synchronous DELETE journals;
    BEGIN IMMEDIATE serializes consumers. A commit exception never confirms an
    operation. Expired ciphertext is purged on insert; validity is checked on
    every consume. This adapter is never installed in the professional runtime.
    """
    def __init__(self, path: Path):
        self.path = path.absolute()
        if self.path.resolve() != self.path or not self.path.parent.is_dir():
            raise TransactionStoreUnavailable()
        self._cipher = Fernet(Fernet.generate_key())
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


def create_identity_test_app(*, integration_test=False, config, approved_domains, transaction_file,
                             client_secret_loader, transport=None, clock=lambda: datetime.now(timezone.utc)):
    if (integration_test is not True or type(config) is not OidcConfig
            or config.callback_url != ORIGIN + CALLBACK or config.deployment_mode != 'development'
            or config.allow_http_loopback_callback or not callable(client_secret_loader)):
        raise ValueError('EXPLICIT_GOOGLE_IDENTITY_INTEGRATION_REQUIRED')
    store = IntegrationTransactionStore(Path(transaction_file))
    owned_transport = transport is None
    transport = transport if transport is not None else httpx.HTTPTransport(verify=True, retries=0)
    client = GoogleOidcClient(config=config, approved_domains=approved_domains, store=store,
                              transport=transport, clock=clock, allowed_return_targets=('identity-test',))

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            if owned_transport:
                transport.close()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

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

    return app


def _private_windows_directory(root):
    """Use the existing protected directory; never create it or change its ACL."""
    if os.name != 'nt' or root != PRIVATE_ROOT or root.resolve(strict=True) != root:
        raise ValueError('PRIVATE_IDENTITY_TEST_DIRECTORY_REQUIRED')
    native = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0'
    environment = os.environ.copy()
    environment['PSModulePath'] = str(native / 'Modules')
    script = """
$ErrorActionPreference='Stop'
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$acl=Get-Acl -LiteralPath 'D:\\IndustrialPredict-OIDC-Isolated'
$rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
$allowed=@($sid,'S-1-5-18','S-1-5-32-544')
if (-not $acl.AreAccessRulesProtected -or $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid -or $rules.Count -ne 3) { exit 1 }
foreach ($rule in $rules) {
 if ($rule.IdentityReference.Value -notin $allowed -or $rule.IsInherited -or $rule.AccessControlType -ne 'Allow' -or [int64]$rule.FileSystemRights -ne 2032127 -or [int]$rule.InheritanceFlags -ne 3 -or [int]$rule.PropagationFlags -ne 0) { exit 1 }
}
if (@(Compare-Object ($allowed | Sort-Object) ($rules.IdentityReference.Value | Sort-Object)).Count -ne 0) { exit 1 }
$secretPath='D:\\IndustrialPredict-OIDC-Isolated\\google-identity-test-client-secret.txt'
$secret=Get-Item -LiteralPath $secretPath -Force
if ($secret.PSIsContainer -or ($secret.Attributes -band [IO.FileAttributes]::ReparsePoint)) { exit 1 }
$secretAcl=Get-Acl -LiteralPath $secretPath
$secretRules=@($secretAcl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
if ($secretAcl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid -or $secretRules.Count -ne 3) { exit 1 }
if (@(Compare-Object ($allowed | Sort-Object) ($secretRules.IdentityReference.Value | Sort-Object)).Count -ne 0) { exit 1 }
foreach ($rule in $secretRules) {
 if ($rule.AccessControlType -ne 'Allow' -or [int64]$rule.FileSystemRights -ne 2032127) { exit 1 }
}
$parent=Get-Acl -LiteralPath 'D:\\'
foreach ($rule in $parent.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
 if (-not ($rule.PropagationFlags -band 2) -and $rule.AccessControlType -eq 'Allow' -and $rule.IdentityReference.Value -notin $allowed -and ([int64]$rule.FileSystemRights -band 269221952)) { exit 1 }
}
"""
    result = subprocess.run([str(native / 'powershell.exe'), '-NoProfile', '-NonInteractive', '-Command', script],
                            capture_output=True, env=environment)
    if result.returncode:
        raise ValueError('PRIVATE_IDENTITY_TEST_DIRECTORY_REQUIRED')


def main():
    parser = argparse.ArgumentParser(description='Explicit integration-only Google identity verification')
    parser.add_argument('--integration-test', action='store_true', required=True)
    parser.add_argument('--client-id', required=True)
    parser.add_argument('--approved-domain', action='append', required=True)
    args = parser.parse_args()
    try:
        _private_windows_directory(PRIVATE_ROOT)
        secret_file = PRIVATE_ROOT / 'google-identity-test-client-secret.txt'
        def load_secret():
            if (secret_file.resolve(strict=True) != secret_file or not secret_file.is_file()
                    or secret_file.stat().st_nlink != 1):
                raise ValueError()
            return secret_file.read_text(encoding='ascii').removesuffix('\n').removesuffix('\r')
        config = OidcConfig(issuer='https://accounts.google.com', client_id=args.client_id,
            callback_url=ORIGIN + CALLBACK, signature_algorithms=('RS256',), deployment_mode='development',
            transaction_ttl_seconds=300, clock_skew_seconds=30, max_id_token_age_seconds=300)
        app = create_identity_test_app(integration_test=args.integration_test, config=config,
            approved_domains=tuple(args.approved_domain), transaction_file=PRIVATE_ROOT / 'google-identity-test.sqlite3',
            client_secret_loader=load_secret)
        import uvicorn
        uvicorn.run(app, host='127.0.0.1', port=8002, workers=1, access_log=False,
                    log_level='critical', proxy_headers=True, forwarded_allow_ips='127.0.0.1')
    except Exception:
        raise SystemExit('IDENTITY_TEST_CONFIGURATION_REJECTED') from None


if __name__ == '__main__':
    main()
