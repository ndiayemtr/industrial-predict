"""AUTH-MVP restricted admission: existing credentials, throttle and session store.

Invitation-scoped registration; no default recipient assurance or delivery. The optional SMTP
binding supplies delivered-code possession assurance after password validation.
Secrets use another digest domain, are never URLs, and never enter business
admission. Binding and session are committed atomically before secret delivery.
"""
from dataclasses import dataclass, replace
from datetime import timedelta
import hashlib
import hmac
from types import SimpleNamespace
from uuid import UUID, uuid4

from sqlalchemy import MetaData, insert, select, update, func

from app.application_session_store import (PostgresApplicationSessionStore, _token,
    SessionStoreRejected)
from app.core.authorization import AccountState, Role, VerifiedIdentity
from app.core.caller_session import AdmissionDecision, Outcome, Reason, SessionPolicy, SessionReference, CallerProviderUnavailable
from app.core.company_invitations import (RestrictedAcceptanceReference, InvitationState, InvitationRejected, token_digest, require)
from app.company_invitation_store import INVITATIONS, _domain
from app.local_auth import (LocalPasswordLogin, LOCAL_ISSUER, normalize_email, reserve_attempt,
    verify_password, verify_locked_local_credential, hash_password)
from app.models.application_session import ApplicationSessionRecord
from app.models.invitation_identity import InvitationIdentityRecord
from app.models.local_credential import LocalCredentialRecord
from app.models.professional_account import LocalUserRecord, ExternalIdentityRecord
from app.restricted_invitation_identity import LocalRestrictedIdentityLoader

PROOFS = InvitationIdentityRecord.__table__.to_metadata(MetaData(), schema='public')
LIFETIME = timedelta(minutes=5)


def restricted_digest(raw):
    return SessionReference(hashlib.sha256(('industrial-predict:invitation-identity:v1\0' + _token(raw)).encode('ascii')).hexdigest())


def restricted_reference(secret):
    if type(secret) is not str or not secret.startswith('ia1.'):
        raise SessionStoreRejected()
    return RestrictedAcceptanceReference(restricted_digest(secret[4:]))


def restricted_request_reference(request):
    values = request.headers.getlist('authorization')
    if len(values) != 1 or not values[0].startswith('Invitation '):
        raise SessionStoreRejected()
    return restricted_reference(values[0][11:])


@dataclass(frozen=True, slots=True, repr=False)
class IssuedInvitationIdentity:
    secret: str
    expires_at: object


class AuthMvpInvitationIdentity(LocalRestrictedIdentityLoader):
    """Closed until a SERVER authority attests the recipient address reliability.

    recipient_assurance(db, credential, external_identity, invitation) must check
    authoritative address provenance/confidential recipient binding, or refuse.
    A password alone is NOT mailbox verification. The SMTP binding can supply
    DeliveredCodePossession; no authority is installed in DEV by default.
    """
    def __init__(self, login, *, recipient_assurance=None):
        if (type(login) is not LocalPasswordLogin
                or (recipient_assurance is not None and not callable(recipient_assurance))):
            raise CallerProviderUnavailable()
        self.login, self.recipient_assurance = login, recipient_assurance
        super().__init__(login.runtime.sessions, purpose_guard=self._purpose)

    def check(self):
        if self.recipient_assurance is None:
            raise CallerProviderUnavailable()
        self.login.check()

    def _invitation_for_code(self, db, invitation_id, company_id, email, token, now):
        require(type(invitation_id) is UUID and type(company_id) is int and company_id > 0)
        row = db.execute(select(INVITATIONS).where(INVITATIONS.c.id == invitation_id,
            INVITATIONS.c.company_id == company_id, INVITATIONS.c.email == email)
            .with_for_update()).mappings().one_or_none()
        require(row is not None)
        invitation = _domain(row)
        require(invitation.state is InvitationState.PENDING and invitation.created_at <= now < invitation.expires_at
                and invitation.delivery_state == 'transport_accepted' and invitation.email_verified_at is None
                and invitation.requested_role is Role.READER
                and hmac.compare_digest(token_digest(token), invitation.secret_digest))
        return invitation

    def register(self, *, email, password, peer, invitation_id, company_id, token):
        """Invitation-scoped identity only. No membership, proof or business session.

        The code is still required with the password for restricted admission.
        Duplicate accounts get the same acknowledgement, never adoption/reset.
        """
        self.check()
        try:
            email = normalize_email(email)
        except (ValueError, TypeError):
            raise SessionStoreRejected() from None
        reserve_attempt(self.login.runtime.sql, email=email, peer=peer)
        try:
            digest = hash_password(password)
            with self.login.runtime.sql.session() as db:
                try:
                    self.login.runtime._configure(db)
                    now = db.execute(select(func.clock_timestamp())).scalar_one()
                    invitation = self._invitation_for_code(db, invitation_id, company_id, email, token, now)
                    existing = db.execute(select(LocalCredentialRecord.user_id).where(
                        LocalCredentialRecord.email == email)).scalar_one_or_none()
                    if existing is None:
                        credential_id = uuid4()
                        user_id = db.execute(insert(LocalUserRecord.__table__).values(state='active')
                            .returning(LocalUserRecord.id)).scalar_one()
                        external_id = db.execute(insert(ExternalIdentityRecord.__table__).values(
                            user_id=user_id, issuer=LOCAL_ISSUER, subject=str(credential_id))
                            .returning(ExternalIdentityRecord.id)).scalar_one()
                        credential = SimpleNamespace(user_id=user_id, credential_id=credential_id, email=email)
                        external = SimpleNamespace(user_id=user_id, issuer=LOCAL_ISSUER, subject=str(credential_id))
                        # The locked invitation/code check above precedes this authority.
                        require(self.recipient_assurance(db, credential, external, invitation) is None)
                        db.execute(insert(LocalCredentialRecord.__table__).values(user_id=user_id,
                            credential_id=credential_id, external_identity_id=external_id,
                            email=email, password_hash=digest))
                    require(db.execute(select(func.clock_timestamp())).scalar_one() < invitation.expires_at)
                    self.check()
                    db.commit()
                    return  # Same public acknowledgement for existing/new identities.
                except BaseException:
                    db.rollback()
                    raise
        except Exception:
            pass
        raise SessionStoreRejected() from None

    def issue(self, *, email, password, peer, invitation_id, company_id, token):
        self.check()
        try:
            email = normalize_email(email)
        except (ValueError, TypeError):
            raise SessionStoreRejected() from None
        if (type(password) is not str or not 1 <= len(password) <= 128
                or len(password.encode('utf-8')) > 1024):
            raise SessionStoreRejected()
        # Existing PostgreSQL limits, independent commit and bounded Argon2id.
        reserve_attempt(self.login.runtime.sql, email=email, peer=peer)
        holder = {}

        def admit():
            with self.login.runtime.sql.session() as db:
                user_id = db.execute(select(LocalCredentialRecord.user_id)
                    .where(LocalCredentialRecord.email == email)).scalar_one_or_none()
                credential_id = db.execute(select(LocalCredentialRecord.credential_id).where(
                    LocalCredentialRecord.user_id == user_id, LocalCredentialRecord.email == email)).scalar_one_or_none() if user_id is not None else None
            if user_id is None or credential_id is None:
                verify_password(self.login._dummy, password)
                raise SessionStoreRejected()
            return AdmissionDecision(Outcome.READY, Reason.VALID,
                VerifiedIdentity(user_id, LOCAL_ISSUER, str(credential_id), AccountState.ACTIVE))

        def validate(db, identity):
            credential, external = verify_locked_local_credential(db, user_id=identity.user_id,
                email=email, password=password, dummy_hash=self.login._dummy)
            if str(credential.credential_id) != identity.subject:
                raise SessionStoreRejected()
            holder['credential'], holder['external'] = credential, external

        def prepare_binding(db, record):
            now = max(store._times(db))
            invitation = self._invitation_for_code(db, invitation_id, company_id, email, token, now)
            credential, external = holder['credential'], holder['external']
            if self.recipient_assurance(db, credential, external, invitation) is not None:
                raise SessionStoreRejected()
            marked = db.execute(update(INVITATIONS).where(INVITATIONS.c.id == invitation.id,
                INVITATIONS.c.company_id == company_id, INVITATIONS.c.email_verified_at.is_(None),
                INVITATIONS.c.state == 'pending').values(email_verified_at=now))
            require(marked.rowcount == 1)
            db.execute(insert(PROOFS).values(session_digest=record.reference.digest,
                invitation_id=invitation.id, company_id=company_id, user_id=record.identity.user_id,
                credential_id=credential.credential_id, email=email, created_at=record.created_at,
                expires_at=record.absolute_expires_at, used_at=None, email_verified_at=now))

        def prepare(db, record):
            try:
                return prepare_binding(db, record)
            except InvitationRejected:
                raise SessionStoreRejected() from None

        store = PostgresApplicationSessionStore(self.login.runtime.sql,
            admission_provider=SimpleNamespace(admit=admit), clock=self.login.clock,
            validate_locked_admission=validate, locking=self.sessions._locking,
            policy=SessionPolicy(LIFETIME, LIFETIME))
        issued = store._create(reference_factory=restricted_digest, prepare=prepare)
        return IssuedInvitationIdentity('ia1.' + issued.secret, issued.record.absolute_expires_at)

    def _proof(self, db, reference):
        row = db.execute(select(PROOFS).where(PROOFS.c.session_digest == reference.digest)
                         .with_for_update()).mappings().one_or_none()
        if row is None:
            raise SessionStoreRejected()
        return row

    def _purpose(self, db, reference, identity, now):
        proof = self._proof(db, reference)
        require(proof['used_at'] is None and proof['created_at'] <= now < proof['expires_at']
                and proof['created_at'] == identity.session.created_at
                and proof['created_at'] <= proof['email_verified_at'] <= now < proof['email_verified_at'] + LIFETIME
                and proof['expires_at'] == identity.session.absolute_expires_at
                and identity.session.policy.absolute_timeout == LIFETIME
                and identity.session.policy.idle_timeout == LIFETIME
                and proof['user_id'] == identity.session.identity.user_id
                and str(proof['credential_id']) == identity.session.identity.subject
                and proof['email'] == identity.credential_email)
        invitation = db.execute(select(INVITATIONS.c.email_verified_at).where(
            INVITATIONS.c.id == proof['invitation_id'], INVITATIONS.c.company_id == proof['company_id'],
            INVITATIONS.c.email == proof['email'])).scalar_one_or_none()
        require(invitation == proof['email_verified_at'])

    def load_locked(self, db, reference, now):
        self.check()
        require(type(reference) is RestrictedAcceptanceReference)
        identity = super().load_locked(db, reference.reference, now)
        proof = self._proof(db, reference.reference)
        return replace(identity, invitation_id=proof['invitation_id'], company_id=proof['company_id'])

    def consume_locked(self, db, reference, invitation, now):
        identity = self.load_locked(db, reference, now)
        require(identity.invitation_id == invitation.id and identity.company_id == invitation.company_id
                and identity.session.identity.user_id == invitation.accepted_by)
        result = db.execute(update(PROOFS).where(PROOFS.c.session_digest == reference.reference.digest,
            PROOFS.c.used_at.is_(None), PROOFS.c.expires_at > now).values(used_at=now))
        require(result.rowcount == 1)
        result = db.execute(update(ApplicationSessionRecord.__table__).where(
            ApplicationSessionRecord.secret_digest == reference.reference.digest,
            ApplicationSessionRecord.revoked_at.is_(None)).values(revoked_at=now))
        require(result.rowcount == 1)

    def revoke(self, reference):
        self.check()
        require(type(reference) is RestrictedAcceptanceReference)
        self.sessions.revoke(reference.reference)
