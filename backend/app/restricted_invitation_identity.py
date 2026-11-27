"""Local credential binding for an ALREADY authenticated restricted session.

No issuer, password endpoint, account provisioning or business session is added.
Purpose attestation is unavailable by default; missing proof always fails closed.
Only a future qualified SERVER guard may attest a persisted invitation-only
purpose and prove that the ordinary business loaders cannot accept its bearer.
"""
import logging
from datetime import datetime, timezone
from typing import Protocol

from sqlalchemy import func, select

from app.application_session_store import PostgresApplicationSessionStore, SessionStoreRejected
from app.core.caller_session import (
    CallerForbidden, CallerProviderUnavailable, CallerUnauthenticated, Reason,
    SessionReference,
)
from app.core.company_invitations import RestrictedIdentity, require, utc
from app.local_auth import LOCAL_ISSUER
from app.models.local_credential import LocalCredentialRecord
from app.models.professional_account import ExternalIdentityRecord


class RestrictedPurposeGuard(Protocol):
    def __call__(self, db, reference, identity, now) -> None:
        """Attest restricted purpose under locks or raise a constant public error.

        Must verify server-persisted issuance purpose/recipient binding, expiry,
        revocation and exclusion from business admission. Client booleans, an
        invitation token, a successful business login or the typed object alone
        cannot implement this contract. No implementation is installed here.
        """
        ...


class LocalRestrictedIdentityLoader:
    def __init__(self, sessions, *, purpose_guard: RestrictedPurposeGuard | None = None):
        if (type(sessions) is not PostgresApplicationSessionStore
                or (purpose_guard is not None and not callable(purpose_guard))):
            raise CallerProviderUnavailable()
        self.sessions, self.purpose_guard = sessions, purpose_guard

    def load_locked(self, db, reference, now):
        # Do not load an ordinary business record and label it restricted when
        # there is no separately qualified purpose authority.
        if self.purpose_guard is None:
            raise CallerProviderUnavailable()
        failed = False
        rejected = False
        inactive = False
        try:
            require(type(reference) is SessionReference and utc(now))
            engine = self.sessions._runtime.engine
            if (engine.dialect.name != 'postgresql' or engine.echo or not engine.hide_parameters
                    or engine.logger.isEnabledFor(logging.DEBUG)
                    or db.get_bind() is not engine or not db.in_transaction()
                    or db.autoflush or db.new or db.dirty or db.deleted):
                raise CallerProviderUnavailable()
            # Reuse AUTH-MVP's exact user -> session -> external-link locks and
            # account-state, idle/absolute expiry, rotation and revocation checks.
            row, record, loaded_at = self.sessions._load(db, reference)
            require(record.identity.issuer == LOCAL_ISSUER)
            statement = select(LocalCredentialRecord.user_id, LocalCredentialRecord.credential_id,
                LocalCredentialRecord.external_identity_id, LocalCredentialRecord.email,
                ExternalIdentityRecord.issuer, ExternalIdentityRecord.subject).join(ExternalIdentityRecord,
                (ExternalIdentityRecord.id == LocalCredentialRecord.external_identity_id)
                & (ExternalIdentityRecord.user_id == LocalCredentialRecord.user_id)).where(
                LocalCredentialRecord.user_id == record.identity.user_id,
                LocalCredentialRecord.external_identity_id == row['external_identity_id'])
            # _load retains the local_users FOR UPDATE lock. Existing credential
            # administration MUST take that lock first and revoke sessions in the
            # same transaction. No additional UPDATE privilege on credentials is
            # introduced merely to use FOR SHARE on this read-only table.
            credential = db.execute(statement).mappings().one_or_none()
            if credential is None:
                raise CallerUnauthenticated()
            require(str(credential['credential_id']) == record.identity.subject
                    and credential['external_identity_id'] == row['external_identity_id'])
            identity = RestrictedIdentity(record, credential['user_id'], credential['issuer'],
                credential['subject'], credential['email'])
            server_at = db.execute(select(func.clock_timestamp())).scalar_one()
            require(type(server_at) is datetime and server_at.tzinfo is not None)
            checked_at = max(now, loaded_at, server_at.astimezone(timezone.utc))
            identity.validate(reference, checked_at)
            # This guard must verify a real purpose source; lambda/fixture guards
            # in tests demonstrate composition, never a verified DEV identity.
            if self.purpose_guard(db, reference, identity, checked_at) is not None:
                raise CallerForbidden()
            return identity
        except SessionStoreRejected as error:
            inactive = error.reason is Reason.ACCOUNT_INACTIVE
            rejected = not inactive
        except CallerForbidden:
            inactive = True
        except CallerUnauthenticated:
            rejected = True
        except CallerProviderUnavailable:
            failed = True
        except (ValueError, TypeError, KeyError):
            rejected = True
        except Exception:
            failed = True
        # Outside handlers: no retained SQL/credential details in exception chains.
        if inactive:
            raise CallerForbidden()
        if rejected:
            raise CallerUnauthenticated()
        if failed:
            raise CallerProviderUnavailable()
