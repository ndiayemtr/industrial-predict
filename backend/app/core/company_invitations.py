"""Preparatory invitation domain. No routes, SQL, session issuer or default grants.

Only trusted transaction adapters may supply fresh session/credential snapshots.
The PostgreSQL adapter is opt-in and is not mounted in DEV. Restricted identity
loading is unavailable by default. Typed data is not authentication. In-memory
adapters in tests demonstrate orchestration, not PostgreSQL locking.
"""
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import Enum
import hashlib
import hmac
import re
import secrets
from typing import ContextManager, Protocol
from uuid import UUID, uuid4

from app.core.authorization import (
    AuthorizationEffect, CompanyMembership, MembershipState, Permission, Role,
    decide_authorization,
)
from app.core.caller_session import CurrentCaller, Outcome, SessionRecord, SessionReference, evaluate_session
from app.local_auth import LOCAL_ISSUER, normalize_email


class InvitationRejected(ValueError):
    def __init__(self):
        super().__init__('INVITATION_REFUSED')


def require(condition):
    if not condition:
        raise InvitationRejected()


def utc(value):
    return type(value) is datetime and value.tzinfo is not None and value.utcoffset() == timedelta(0)


def positive(value):
    return type(value) is int and value > 0


def email(value):
    try:
        normalized = normalize_email(value)
        require(re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*", normalized) is not None
                and not normalized.startswith('.') and '..' not in normalized.split('@')[0]
                and not normalized.split('@')[0].endswith('.'))
        return normalized
    except (ValueError, TypeError):
        raise InvitationRejected() from None


@dataclass(frozen=True, slots=True)
class DelegationPolicy:
    """Trusted server policy, never constructed from request roles/booleans.

    Empty in production. Tests explicitly opt into a synthetic reader policy.
    Every approved role still yields ZERO permission grants.
    """
    roles: frozenset[Role] = frozenset()

    def __post_init__(self):
        require(type(self.roles) is frozenset and all(type(r) is Role for r in self.roles))

    def permits(self, role):
        return type(role) is Role and role in self.roles


DEFAULT_DELEGATION = DelegationPolicy()
# Explicit candidate only; the runtime default remains closed. A qualified,
# separately approved invitation binding must opt in to this policy.
READER_CANDIDATE = DelegationPolicy(frozenset({Role.READER}))


class InvitationState(str, Enum):
    PENDING = 'pending'
    ACCEPTED = 'accepted'
    EXPIRED = 'expired'
    REVOKED = 'revoked'


@dataclass(frozen=True, slots=True, repr=False)
class Invitation:
    id: UUID
    company_id: int
    recipient: str
    author_id: int
    requested_role: Role | None
    secret_digest: str
    created_at: datetime
    expires_at: datetime
    state: InvitationState = InvitationState.PENDING
    accepted_at: datetime | None = None
    accepted_by: int | None = None
    membership_id: int | None = None
    delivery_state: str = 'created'
    delivery_requested_at: datetime | None = None
    transport_accepted_at: datetime | None = None
    delivery_channel_id: str | None = None
    email_verified_at: datetime | None = None

    def __post_init__(self):
        require(type(self.id) is UUID and positive(self.company_id) and positive(self.author_id))
        require(email(self.recipient) == self.recipient)
        require(self.requested_role is None or type(self.requested_role) is Role)
        require(type(self.secret_digest) is str and re.fullmatch('[0-9a-f]{64}', self.secret_digest) is not None)
        require(utc(self.created_at) and utc(self.expires_at) and self.created_at < self.expires_at)
        require(type(self.state) is InvitationState)
        if self.state is InvitationState.ACCEPTED:
            require(utc(self.accepted_at) and self.created_at <= self.accepted_at < self.expires_at
                    and positive(self.accepted_by) and positive(self.membership_id)
                    and type(self.requested_role) is Role)
        else:
            require(self.accepted_at is None and self.accepted_by is None and self.membership_id is None)
        require(self.delivery_state in ('created', 'requested', 'transport_accepted', 'failed'))
        if self.delivery_state == 'created':
            require(self.delivery_requested_at is None)
        else:
            require(utc(self.delivery_requested_at) and self.created_at <= self.delivery_requested_at < self.expires_at)
        if self.delivery_state == 'transport_accepted':
            require(utc(self.transport_accepted_at)
                    and self.delivery_requested_at <= self.transport_accepted_at < self.expires_at
                    and type(self.delivery_channel_id) is str
                    and re.fullmatch('[a-z][a-z0-9_-]{0,63}', self.delivery_channel_id) is not None)
        else:
            require(self.transport_accepted_at is None and self.delivery_channel_id is None)
        if self.email_verified_at is not None:
            require(self.delivery_state == 'transport_accepted' and utc(self.email_verified_at)
                    and self.transport_accepted_at <= self.email_verified_at < self.expires_at)

    def public(self, now):
        require(utc(now) and now >= self.created_at)
        state = (InvitationState.EXPIRED if self.state is InvitationState.PENDING and now >= self.expires_at
                 else self.state)
        return {'id': str(self.id), 'companyId': self.company_id, 'email': self.recipient,
                'requestedRole': self.requested_role.value if self.requested_role else None,
                'state': state.value, 'createdAt': self.created_at.isoformat(),
                'expiresAt': self.expires_at.isoformat(), 'deliveryState': self.delivery_state,
                'deliveryRequestedAt': self.delivery_requested_at.isoformat() if self.delivery_requested_at else None,
                'transportAcceptedAt': self.transport_accepted_at.isoformat() if self.transport_accepted_at else None,
                'emailVerifiedAt': self.email_verified_at.isoformat() if self.email_verified_at else None}


def token_digest(token):
    require(type(token) is str and re.fullmatch('[A-Za-z0-9_-]{43}', token) is not None)
    return hashlib.sha256(b'industrial-predict:invitation:v1\0' + token.encode('ascii')).hexdigest()


@dataclass(frozen=True, slots=True, repr=False)
class DeliveryProposal:
    """Secret available only to a future confidential transport AFTER commit.

    Not an API response, email receipt or evidence that delivery happened.
    """
    invitation: Invitation
    token: str


@dataclass(frozen=True, slots=True, repr=False)
class RestrictedIdentity:
    """Port contract: stored purpose invitation-only, NOT a business bearer.

    Adapter must verify the existing password proof/account/link under locks,
    revalidate this restricted session and re-read credential binding each time.
    Never wrap an ordinary business session based on browser-supplied metadata.
    No issuer for this purpose is installed by this module.
    """
    session: SessionRecord
    credential_user_id: int
    credential_issuer: str
    credential_subject: str
    credential_email: str
    invitation_id: UUID | None = None
    company_id: int | None = None

    def validate(self, reference, now):
        if type(reference) is RestrictedAcceptanceReference:
            reference = reference.reference
        require(type(self.session) is SessionRecord)
        require(evaluate_session(self.session, reference=reference, now=now).outcome is Outcome.READY)
        identity = self.session.identity
        require(self.credential_user_id == identity.user_id and positive(self.credential_user_id)
                and identity.issuer == self.credential_issuer == LOCAL_ISSUER
                and identity.subject == self.credential_subject
                and email(self.credential_email) == self.credential_email)
        require((self.invitation_id is None and self.company_id is None)
                or (type(self.invitation_id) is UUID and positive(self.company_id)))


@dataclass(frozen=True, slots=True, repr=False)
class RestrictedAcceptanceReference:
    """Internal purpose-tagged digest, produced only by a qualified HTTP parser."""
    reference: SessionReference

    def __post_init__(self):
        require(type(self.reference) is SessionReference)
        self.reference.__post_init__()


def manager(caller, company_id, now):
    require(type(caller) is CurrentCaller and positive(company_id) and utc(now))
    caller.__post_init__()
    require(caller.refreshed_at == now and decide_authorization(identity=caller.identity,
            memberships=caller.memberships, company_id=company_id,
            permission=Permission.MEMBERSHIPS_MANAGE).effect is AuthorizationEffect.ALLOW)


def acceptance(invitation, identity, reference, token, company_id, now, policy=DEFAULT_DELEGATION):
    """Validate locked snapshots; returns a membership with no industrial grants."""
    require(type(invitation) is Invitation and type(identity) is RestrictedIdentity
            and type(policy) is DelegationPolicy and positive(company_id) and utc(now))
    identity.validate(reference, now)
    if identity.invitation_id is not None:
        require(identity.invitation_id == invitation.id and identity.company_id == company_id)
        require(invitation.email_verified_at is not None)
    require(invitation.company_id == company_id and invitation.state is InvitationState.PENDING
            and invitation.created_at <= now < invitation.expires_at
            and identity.credential_email == invitation.recipient
            and policy.permits(invitation.requested_role))
    require(hmac.compare_digest(token_digest(token), invitation.secret_digest))
    return CompanyMembership(identity.session.identity.user_id, company_id, MembershipState.ACTIVE,
                             invitation.requested_role, frozenset())


class InvitationTransaction(Protocol):
    """All methods share ONE real transaction, fresh clocks and retained locks.

    Adapter must enforce uniqueness for pending company/email and user/company,
    company FK/state, strict restricted-purpose separation and atomic rollback.
    Resolve an expired pending duplicate before renewal under the same key lock.
    No ORM create_all, auto-commit, role grants or callback into admin bootstrap.
    """
    def now(self) -> datetime: ...
    def manager(self, reference: SessionReference, company_id: int) -> CurrentCaller: ...
    def identity(self, reference: SessionReference) -> RestrictedIdentity: ...
    def company_active(self, company_id: int) -> bool: ...
    def pending_exists(self, company_id: int, recipient: str) -> bool: ...
    def insert_invitation(self, invitation: Invitation) -> None: ...
    def invitation_for_update(self, invitation_id: UUID) -> Invitation | None: ...
    def author_can_manage(self, author_id: int, company_id: int) -> bool: ...
    def membership_exists(self, user_id: int, company_id: int) -> bool: ...
    def insert_membership_without_permissions(self, member: CompanyMembership) -> int: ...
    def replace_invitation(self, invitation: Invitation) -> None: ...
    def list_invitations(self, company_id: int, offset: int, limit: int) -> tuple[Invitation, ...]: ...


class InvitationStore(Protocol):
    def transaction(self) -> ContextManager[InvitationTransaction]:
        """Commit confirmed on exit; failure/uncertain commit must raise, never retry."""
        ...


class InvitationService:
    """Unbound application operations. There is no default or DEV store."""
    def __init__(self, store: InvitationStore, *, policy=DEFAULT_DELEGATION):
        require(type(policy) is DelegationPolicy)
        self.store, self.policy = store, policy

    def create(self, *, reference, company_id, recipient, requested_role=None):
        with self.store.transaction() as tx:
            caller = tx.manager(reference, company_id)
            now = tx.now()
            manager(caller, company_id, now)
            require(tx.company_active(company_id) is True)
            recipient = email(recipient)
            require(requested_role is None or self.policy.permits(requested_role))
            require(not tx.pending_exists(company_id, recipient))
            token = secrets.token_urlsafe(32)
            invitation = Invitation(uuid4(), company_id, recipient, caller.identity.user_id,
                                    requested_role, token_digest(token), now, now + timedelta(hours=24))
            tx.insert_invitation(invitation)
        return DeliveryProposal(invitation, token)

    def accept(self, *, reference, company_id, invitation_id, token):
        require(type(invitation_id) is UUID and positive(company_id))
        with self.store.transaction() as tx:
            identity = tx.identity(reference)
            invitation = tx.invitation_for_update(invitation_id)
            now = tx.now()  # Refresh after lock wait; expiry boundary is exclusive.
            member = acceptance(invitation, identity, reference, token, company_id, now, self.policy)
            require(tx.company_active(company_id) is True
                    and tx.author_can_manage(invitation.author_id, company_id) is True
                    and not tx.membership_exists(member.user_id, company_id))
            membership_id = tx.insert_membership_without_permissions(member)
            require(positive(membership_id))
            tx.replace_invitation(replace(invitation, state=InvitationState.ACCEPTED,
                accepted_at=now, accepted_by=member.user_id, membership_id=membership_id))
        return member

    def revoke(self, *, reference, company_id, invitation_id):
        with self.store.transaction() as tx:
            caller = tx.manager(reference, company_id)
            now = tx.now()
            manager(caller, company_id, now)
            require(tx.company_active(company_id) is True)
            invitation = tx.invitation_for_update(invitation_id)
            now = tx.now()
            require(type(invitation) is Invitation and invitation.company_id == company_id
                    and invitation.state is InvitationState.PENDING and now < invitation.expires_at)
            tx.replace_invitation(replace(invitation, state=InvitationState.REVOKED))

    def list(self, *, reference, company_id, page=1):
        require(positive(page) and page <= 1000000)
        with self.store.transaction() as tx:
            caller = tx.manager(reference, company_id)
            now = tx.now()
            manager(caller, company_id, now)
            require(tx.company_active(company_id) is True)
            rows = tx.list_invitations(company_id, (page - 1) * 20, 20)
            require(type(rows) is tuple and len(rows) <= 20
                    and all(type(row) is Invitation and row.company_id == company_id for row in rows))
            now = tx.now()
            result = tuple(row.public(now) for row in rows)
        return result
