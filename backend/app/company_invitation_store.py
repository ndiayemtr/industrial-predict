"""Opt-in PostgreSQL invitation adapter. No discovery, engines, routes or grants.

Uses the existing SqlRuntime/session transaction and professional caller locks.
Restricted identity loading is deliberately unavailable by default. This module
is NOT imported by the running AUTH-MVP launcher or its qualification guard.
"""
from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta, timezone
import hashlib
import logging
from typing import Protocol

from sqlalchemy import MetaData, func, insert, select, text, update
from sqlalchemy.exc import IntegrityError

from app.b2b_runtime import B2BRouteRuntime
from app.core.authorization import CompanyMembership, MembershipState, Role
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable, CallerUnauthenticated
from app.core.company_invitations import (
    DEFAULT_DELEGATION, DelegationPolicy, Invitation, InvitationRejected,
    InvitationState, RestrictedIdentity, manager, positive, require,
)
from app.models.company import Company
from app.models.company_invitation import CompanyInvitationRecord
from app.models.professional_account import LocalUserRecord, MembershipRecord, MembershipPermissionRecord


# Explicit schema for the new table. Historical model names keep the configured
# public search_path used by B2BRouteRuntime._configure.
INVITATIONS = CompanyInvitationRecord.__table__.to_metadata(MetaData(), schema='public')


class InvitationStorageUnavailable(RuntimeError):
    def __init__(self):
        super().__init__('INVITATION_STORAGE_UNAVAILABLE')


class RestrictedIdentityLoader(Protocol):
    def load_locked(self, db, reference, now) -> RestrictedIdentity:
        """Trusted server adapter ONLY; no default implementation.

        Must verify a persisted invitation-only purpose, existing password proof,
        active account, session expiry/revocation and exact credential link under
        retained locks. Must reject business sessions even for existing members.
        A caller-supplied purpose flag or Invitation.token is never sufficient.
        """
        ...


def _domain(row):
    return Invitation(row['id'], row['company_id'], row['email'], row['author_id'],
        Role(row['requested_role']) if row['requested_role'] is not None else None,
        row['secret_digest'], row['created_at'], row['expires_at'], InvitationState(row['state']),
        row['accepted_at'], row['accepted_by'], row['membership_id'], row['delivery_state'],
        row['delivery_requested_at'], row['transport_accepted_at'], row['delivery_channel_id'], row['email_verified_at'])


def _values(invitation):
    return dict(id=invitation.id, company_id=invitation.company_id, email=invitation.recipient,
        author_id=invitation.author_id,
        requested_role=invitation.requested_role.value if invitation.requested_role else None,
        secret_digest=invitation.secret_digest, created_at=invitation.created_at,
        expires_at=invitation.expires_at, state=invitation.state.value,
        accepted_at=invitation.accepted_at, accepted_by=invitation.accepted_by,
        membership_id=invitation.membership_id, delivery_state=invitation.delivery_state,
        delivery_requested_at=invitation.delivery_requested_at,
        transport_accepted_at=invitation.transport_accepted_at, delivery_channel_id=invitation.delivery_channel_id,
        email_verified_at=invitation.email_verified_at)


class PostgresInvitationStore:
    def __init__(self, runtime, *, qualification_guard, identity_loader=None, delegation=DEFAULT_DELEGATION):
        if (type(runtime) is not B2BRouteRuntime or not callable(qualification_guard)
                or type(delegation) is not DelegationPolicy):
            raise InvitationStorageUnavailable()
        # The concrete local loader may only resolve sessions in THIS runtime.
        # Other implementations remain trusted server ports, never HTTP inputs.
        from app.restricted_invitation_identity import LocalRestrictedIdentityLoader
        if (isinstance(identity_loader, LocalRestrictedIdentityLoader)
                and identity_loader.sessions is not runtime.sessions):
            raise InvitationStorageUnavailable()
        self.runtime, self.guard = runtime, qualification_guard
        self.identity_loader, self.delegation = identity_loader, delegation
        self._safe_engine()

    def _safe_engine(self):
        engine = self.runtime.sql.engine
        if (engine.dialect.name != 'postgresql' or engine.echo or not engine.hide_parameters
                or engine.logger.isEnabledFor(logging.DEBUG)):
            raise InvitationStorageUnavailable()

    def record_delivery(self, *, reference, company_id, proposal, state, receipt=None):
        from app.invitation_delivery import valid_receipt
        with self.transaction() as tx:
            tx.manager(reference, company_id)
            current = tx.invitation_for_update(proposal.invitation.id)
            now = tx._clock()
            require(current is not None and current.state is InvitationState.PENDING
                    and current.secret_digest == proposal.invitation.secret_digest and now < current.expires_at)
            if state == 'requested':
                require(current.delivery_state == 'created')
                changed = replace(current, delivery_state=state, delivery_requested_at=now)
            else:
                require(current.delivery_state == 'requested' and state in ('transport_accepted', 'failed'))
                require(state != 'transport_accepted' or valid_receipt(receipt, proposal))
                changed = replace(current, delivery_state=state,
                    transport_accepted_at=now if state == 'transport_accepted' else None,
                    delivery_channel_id=receipt.channel_id if state == 'transport_accepted' else None)
            result = tx.db.execute(update(INVITATIONS).where(INVITATIONS.c.id == current.id,
                INVITATIONS.c.company_id == company_id, INVITATIONS.c.state == 'pending',
                INVITATIONS.c.delivery_state == current.delivery_state,
                INVITATIONS.c.expires_at > func.clock_timestamp()).values(
                delivery_state=changed.delivery_state, delivery_requested_at=changed.delivery_requested_at,
                transport_accepted_at=changed.transport_accepted_at, delivery_channel_id=changed.delivery_channel_id))
            require(result.rowcount == 1)
        return changed

    @contextmanager
    def transaction(self):
        failed = False
        duplicate = False
        try:
            self._safe_engine()
            with self.runtime.sql.session() as db:
                try:
                    self.runtime._configure(db)
                    # Real cluster/database/revision/ACL guard supplied by the
                    # approved deployment; a successful constructor is not proof.
                    if self.guard(db) is not None:
                        raise InvitationStorageUnavailable()
                    tx = _Transaction(self, db)
                    yield tx
                    tx.before_commit()
                    db.commit()
                except BaseException:
                    db.rollback()
                    raise
        except (InvitationRejected, CallerForbidden, CallerUnauthenticated):
            raise
        except IntegrityError as error:
            constraint = getattr(getattr(error.orig, 'diag', None), 'constraint_name', None)
            duplicate = constraint in {'uq_invitations_pending_recipient', 'uq_company_memberships_user_company'}
            failed = not duplicate
        except Exception:
            failed = True
        if duplicate:
            raise InvitationRejected() from None
        if failed:
            # Outside the driver handler: do not retain SQL parameter-bearing
            # exceptions or claim that a failed commit was definitely rolled back.
            raise InvitationStorageUnavailable() from None


class _Transaction:
    def __init__(self, store, db):
        self.store, self.db = store, db
        self.scope = None
        self.manager_reference = self.manager_caller = None
        self.identity_reference = self.restricted = None
        self.next_clock = None
        self.locked = None
        self.pending_key = None
        self.author_checked = False
        self.created_member = None
        self.accepted = None

    def _clock(self):
        value = self.db.execute(select(func.clock_timestamp())).scalar_one()
        require(value.tzinfo is not None)
        return value.astimezone(timezone.utc)

    def now(self):
        if self.next_clock is not None:
            value, self.next_clock = self.next_clock, None
            return value
        return self._clock()

    def manager(self, reference, company_id):
        require(self.restricted is None and self.scope is None)
        now = self._clock()
        caller = self.store.runtime._caller(self.db, reference, now)
        manager(caller, company_id, now)
        self.scope, self.manager_reference, self.manager_caller = company_id, reference, caller
        self.next_clock = now
        return caller

    def identity(self, reference):
        require(self.scope is None and self.manager_reference is None)
        if self.store.identity_loader is None:
            raise CallerProviderUnavailable()
        now = self._clock()
        identity = self.store.identity_loader.load_locked(self.db, reference, now)
        require(type(identity) is RestrictedIdentity)
        identity.validate(reference, now)
        self.identity_reference, self.restricted = reference, identity
        return identity

    def _scope(self, company_id, *, managing=False):
        require(positive(company_id) and self.scope == company_id)
        require(self.manager_caller is not None if managing else
                self.manager_caller is not None or self.restricted is not None)

    def company_active(self, company_id):
        self._scope(company_id)
        # Company has no lifecycle state column in this schema. Existence plus
        # retained row lock is the available company invariant, not an invented flag.
        return self.db.execute(select(Company.id).where(Company.id == company_id)
            .with_for_update(read=True)).scalar_one_or_none() == company_id

    def pending_exists(self, company_id, recipient):
        self._scope(company_id, managing=True)
        # Serialize even when no row exists; partial unique index is the final
        # concurrent-insert protection. Bound numeric key contains no raw email.
        key = int.from_bytes(hashlib.sha256(
            f'industrial-predict:invitation-key:v1:{company_id}:{recipient}'.encode()).digest()[:8],
            'big', signed=True)
        self.db.execute(text('SELECT pg_catalog.pg_advisory_xact_lock(:key)'), {'key': key})
        same = (INVITATIONS.c.company_id == company_id, INVITATIONS.c.email == recipient,
                INVITATIONS.c.state == 'pending')
        self.db.execute(update(INVITATIONS).where(*same, INVITATIONS.c.expires_at <= func.clock_timestamp())
                        .values(state='expired'))
        found = self.db.execute(select(INVITATIONS.c.id).where(*same)
                               .with_for_update()).scalar_one_or_none()
        self.pending_key = (company_id, recipient)
        return found is not None

    def insert_invitation(self, invitation):
        require(type(invitation) is Invitation)
        self._scope(invitation.company_id, managing=True)
        require(self.pending_key == (invitation.company_id, invitation.recipient)
                and invitation.author_id == self.manager_caller.identity.user_id
                and invitation.state is InvitationState.PENDING
                and invitation.delivery_state == 'created' and invitation.email_verified_at is None
                and (invitation.requested_role is None or self.store.delegation.permits(invitation.requested_role))
                and invitation.created_at <= self._clock() < invitation.expires_at
                and invitation.expires_at - invitation.created_at <= timedelta(hours=24))
        saved = self.db.execute(insert(INVITATIONS).values(**_values(invitation))
                                .returning(INVITATIONS.c.id)).scalar_one()
        require(saved == invitation.id)

    def invitation_for_update(self, invitation_id):
        from uuid import UUID
        require(type(invitation_id) is UUID and self.locked is None)
        statement = select(INVITATIONS).where(INVITATIONS.c.id == invitation_id)
        if self.manager_caller is not None:
            statement = statement.where(INVITATIONS.c.company_id == self.scope)
        else:
            require(self.restricted is not None)
            statement = statement.where(INVITATIONS.c.email == self.restricted.credential_email)
        row = self.db.execute(statement.with_for_update()).mappings().one_or_none()
        if row is None:
            return None
        require(row['company_id'] == self.scope if self.manager_caller is not None else
                row['email'] == self.restricted.credential_email)
        self.locked = _domain(row)
        self.scope = self.locked.company_id
        return self.locked

    def author_can_manage(self, author_id, company_id):
        self._scope(company_id)
        require(self.locked is not None and self.locked.author_id == author_id)
        # No fabricated VerifiedIdentity for the author: lock actual persisted
        # account/membership/grant rows and require the exact explicit grant.
        statement = select(LocalUserRecord.id).join(MembershipRecord,
            MembershipRecord.user_id == LocalUserRecord.id).join(MembershipPermissionRecord,
            (MembershipPermissionRecord.membership_id == MembershipRecord.id)
            & (MembershipPermissionRecord.role == MembershipRecord.role)).where(
            LocalUserRecord.id == author_id, LocalUserRecord.state == 'active',
            MembershipRecord.company_id == company_id, MembershipRecord.state == 'active',
            MembershipRecord.role == 'company_admin', MembershipPermissionRecord.permission == 'memberships:manage')
        found = self.db.execute(statement.with_for_update(read=True,
            of=(LocalUserRecord, MembershipRecord, MembershipPermissionRecord))).scalar_one_or_none()
        self.author_checked = found == author_id
        return self.author_checked

    def membership_exists(self, user_id, company_id):
        self._scope(company_id)
        require(self.restricted is not None and user_id == self.restricted.session.identity.user_id)
        return self.db.execute(select(MembershipRecord.id).where(MembershipRecord.user_id == user_id,
            MembershipRecord.company_id == company_id).with_for_update()).scalar_one_or_none() is not None

    def insert_membership_without_permissions(self, member):
        require(type(member) is CompanyMembership and self.locked is not None and self.author_checked)
        self._scope(member.company_id)
        require(self.restricted is not None and member.user_id == self.restricted.session.identity.user_id
                and member.state is MembershipState.ACTIVE and not member.permissions
                and member.role is self.locked.requested_role and self.store.delegation.permits(member.role)
                and self.locked.state is InvitationState.PENDING and self.created_member is None)
        membership_id = self.db.execute(insert(MembershipRecord).values(user_id=member.user_id,
            company_id=member.company_id, state='active', role=member.role.value)
            .returning(MembershipRecord.id)).scalar_one()
        require(positive(membership_id))
        self.created_member = (membership_id, member)
        return membership_id

    def replace_invitation(self, invitation):
        require(type(invitation) is Invitation and self.locked is not None)
        self._scope(invitation.company_id)
        old = self.locked
        require(old.state is InvitationState.PENDING and invitation.id == old.id
                and (invitation.company_id, invitation.recipient, invitation.author_id, invitation.requested_role,
                     invitation.secret_digest, invitation.created_at, invitation.expires_at,
                     invitation.delivery_state, invitation.delivery_requested_at, invitation.transport_accepted_at,
                     invitation.delivery_channel_id, invitation.email_verified_at) ==
                    (old.company_id, old.recipient, old.author_id, old.requested_role,
                     old.secret_digest, old.created_at, old.expires_at,
                     old.delivery_state, old.delivery_requested_at, old.transport_accepted_at,
                     old.delivery_channel_id, old.email_verified_at))
        if invitation.state is InvitationState.ACCEPTED:
            require(self.created_member is not None and self.restricted is not None
                    and invitation.membership_id == self.created_member[0]
                    and invitation.accepted_by == self.created_member[1].user_id)
            self.accepted = invitation
        else:
            require(invitation.state is InvitationState.REVOKED and self.manager_caller is not None)
        result = self.db.execute(update(INVITATIONS).where(INVITATIONS.c.id == old.id,
            INVITATIONS.c.company_id == self.scope, INVITATIONS.c.state == 'pending',
            INVITATIONS.c.expires_at > func.clock_timestamp()).values(
            state=invitation.state.value, accepted_at=invitation.accepted_at,
            accepted_by=invitation.accepted_by, membership_id=invitation.membership_id))
        require(result.rowcount == 1)
        self.locked = invitation

    def list_invitations(self, company_id, offset, limit):
        self._scope(company_id, managing=True)
        require(type(offset) is int and offset >= 0 and limit == 20)
        rows = self.db.execute(select(INVITATIONS).where(INVITATIONS.c.company_id == company_id)
            .order_by(INVITATIONS.c.created_at, INVITATIONS.c.id).offset(offset).limit(limit)).mappings().all()
        require(all(row['company_id'] == company_id for row in rows))
        return tuple(_domain(row) for row in rows)

    def before_commit(self):
        now = self._clock()
        if self.manager_reference is not None:
            caller = self.store.runtime._caller(self.db, self.manager_reference, now)
            manager(caller, self.scope, now)
            require(caller.identity == self.manager_caller.identity)
        if self.identity_reference is not None:
            refreshed = self.store.identity_loader.load_locked(self.db, self.identity_reference, now)
            require(type(refreshed) is RestrictedIdentity)
            refreshed.validate(self.identity_reference, now)
            require(refreshed.session.identity == self.restricted.session.identity
                    and refreshed.credential_email == self.restricted.credential_email
                    and refreshed.invitation_id == self.restricted.invitation_id
                    and refreshed.company_id == self.restricted.company_id)
        if self.created_member is not None:
            require(self.accepted is not None and now < self.accepted.expires_at)
            consume = getattr(self.store.identity_loader, 'consume_locked', None)
            if callable(consume):
                consume(self.db, self.identity_reference, self.accepted, now)
