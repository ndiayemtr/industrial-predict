"""Explicit local password admission into the EXISTING professional session store.

No engines, routes, accounts or credentials are created on import. Provisioning
is deliberately absent. Administrative credential changes must lock local_users
first and revoke that user's sessions in the same transaction.
"""
from datetime import datetime, timezone
import hashlib
import secrets
from types import SimpleNamespace

from argon2 import PasswordHasher, Type, extract_parameters
from argon2.exceptions import VerificationError, InvalidHashError
from sqlalchemy import select, text

from app.application_session_store import PostgresApplicationSessionStore, SessionStoreRejected
from app.core.authorization import AccountState, VerifiedIdentity
from app.core.caller_session import AdmissionDecision, Outcome, Reason
from app.models.local_credential import LocalCredentialRecord
from app.models.professional_account import ExternalIdentityRecord

LOCAL_ISSUER = 'urn:industrial-predict:local-password:v1'
# Explicit, bounded Argon2id profile. No attacker-controlled work factors.
HASHER = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, hash_len=32, salt_len=16, type=Type.ID)


class LoginLimited(ValueError):
    def __init__(self):
        super().__init__('LOCAL_LOGIN_LIMITED')


def normalize_email(value):
    if type(value) is not str or not 3 <= len(value) <= 254:
        raise ValueError('LOCAL_CREDENTIAL_INVALID')
    value = value.strip().lower()
    # Deliberately ASCII for the MVP, no aliases/domain-based account discovery.
    if (not value.isascii() or value.count('@') != 1 or not all(value.split('@'))
            or any(ord(c) <= 32 or ord(c) == 127 for c in value)):
        raise ValueError('LOCAL_CREDENTIAL_INVALID')
    return value


def hash_password(password):
    """For a future approved admin provisioner; never accepts CLI arguments."""
    if type(password) is not str or not 15 <= len(password) <= 128 or len(password.encode('utf-8')) > 1024:
        raise ValueError('LOCAL_PASSWORD_POLICY')
    return HASHER.hash(password)


def verify_password(encoded, password):
    try:
        profile = extract_parameters(encoded)
        if (profile.type is not Type.ID or profile.version != 19 or profile.memory_cost != 19456
                or profile.time_cost != 2 or profile.parallelism != 1 or profile.hash_len != 32 or profile.salt_len != 16):
            return False
        return HASHER.verify(encoded, password)
    except (VerificationError, InvalidHashError, ValueError, TypeError):
        return False


def reserve_attempt(sql, *, email, peer):
    """Shared PostgreSQL counters. Reservations survive failed login rollback.

    Count all attempts, including successes; no reset-based guessing bypass.
    No forwarded-header trust. Global/IP checks precede per-account allocation.
    """
    return reserve_limits(sql, [('global', '', 60, 60), ('ip', peer, 30, 900), ('email', email, 5, 900)])


def reserve_limits(sql, limits):
    """Existing shared atomic buckets, distinct server-selected purpose labels."""
    limited = False
    with sql.session() as db:
        db.execute(text("SET LOCAL lock_timeout = '5s'"))
        db.execute(text("SET LOCAL statement_timeout = '5s'"))
        db.execute(text("DELETE FROM public.local_login_buckets WHERE window_started < clock_timestamp() - interval '1 day'"))
        for label, value, limit, seconds in limits:
            bucket = hashlib.sha256((label + '\0' + value).encode('utf-8')).hexdigest()
            count = db.execute(text('''INSERT INTO public.local_login_buckets AS b (bucket, window_started, attempts)
                VALUES (:bucket, clock_timestamp(), 1)
                ON CONFLICT (bucket) DO UPDATE SET
                attempts = CASE WHEN b.window_started <= clock_timestamp() - :seconds * interval '1 second'
                                THEN 1 ELSE b.attempts + 1 END,
                window_started = CASE WHEN b.window_started <= clock_timestamp() - :seconds * interval '1 second'
                                      THEN clock_timestamp() ELSE b.window_started END
                RETURNING attempts'''), {'bucket': bucket, 'seconds': seconds}).scalar_one()
            if count > limit:
                limited = True
                break
        db.commit()
    if limited:
        raise LoginLimited()


def verify_locked_local_credential(db, *, user_id, email, password, dummy_hash):
    """AUTH-MVP password/link proof; caller MUST already retain the user lock."""
    row = db.execute(select(LocalCredentialRecord, ExternalIdentityRecord).join(ExternalIdentityRecord,
        (ExternalIdentityRecord.id == LocalCredentialRecord.external_identity_id)
        & (ExternalIdentityRecord.user_id == LocalCredentialRecord.user_id)).where(
            LocalCredentialRecord.user_id == user_id, LocalCredentialRecord.email == email)).one_or_none()
    valid = row is not None and verify_password(row[0].password_hash, password)
    if row is None:
        verify_password(dummy_hash, password)
    if (not valid or row[1].issuer != LOCAL_ISSUER
            or str(row[0].credential_id) != row[1].subject):
        raise SessionStoreRejected()
    return row


class LocalPasswordLogin:
    def __init__(self, *, runtime, qualification_guard, enabled=False, clock=lambda: datetime.now(timezone.utc)):
        from app.b2b_runtime import B2BRouteRuntime
        if enabled is not True or type(runtime) is not B2BRouteRuntime or not callable(qualification_guard):
            raise ValueError('EXPLICIT_LOCAL_AUTH_RUNTIME_REQUIRED')
        self.runtime, self.guard, self.clock = runtime, qualification_guard, clock
        self._dummy = hash_password(secrets.token_urlsafe(32))
        self.check()

    def check(self):
        from app.core.caller_session import CallerProviderUnavailable
        sql = self.runtime.sql
        try:
            if (not sql.engine.echo and sql.engine.hide_parameters and not sql.engine.logger.isEnabledFor(10)
                    and self.guard(sql) is None):
                return
        except Exception:
            pass
        raise CallerProviderUnavailable()

    def login(self, *, email, password, peer):
        return self._login(email=email, password=password, peer=peer)

    def _login(self, *, email, password, peer, require_company_access=True, admission_check=None, prepare=None):
        self.check()
        email = normalize_email(email)
        if type(password) is not str or not 1 <= len(password) <= 128 or len(password.encode('utf-8')) > 1024:
            raise SessionStoreRejected()
        reserve_attempt(self.runtime.sql, email=email, peer=peer)
        # Discover ONLY a local credential. Never adopt/link a Google email.
        with self.runtime.sql.session() as db:
            user_id = db.execute(select(LocalCredentialRecord.user_id).where(LocalCredentialRecord.email == email)).scalar_one_or_none()
        if user_id is None:
            verify_password(self._dummy, password)
            raise SessionStoreRejected()

        # The store locks this user and checks active state before password proof.
        def admission():
            with self.runtime.sql.session() as db:
                credential_id = db.execute(select(LocalCredentialRecord.credential_id).where(
                    LocalCredentialRecord.user_id == user_id, LocalCredentialRecord.email == email)).scalar_one_or_none()
            if credential_id is None:
                raise SessionStoreRejected()
            identity = VerifiedIdentity(user_id, LOCAL_ISSUER, str(credential_id), AccountState.ACTIVE)
            return AdmissionDecision(Outcome.READY, Reason.VALID, identity)

        def validate_locked(db, identity):
            row = verify_locked_local_credential(db, user_id=user_id, email=email, password=password, dummy_hash=self._dummy)
            if row[1].subject != identity.subject:
                raise SessionStoreRejected()
            if admission_check is not None:
                admission_check(db, identity.user_id)

        store = PostgresApplicationSessionStore(self.runtime.sql,
            admission_provider=SimpleNamespace(admit=admission), clock=self.clock,
            validate_locked_admission=validate_locked, locking=self.runtime.sessions._locking)
        return store._create(require_company_access=require_company_access, prepare=prepare) if prepare is not None else store.create(require_company_access=require_company_access)
