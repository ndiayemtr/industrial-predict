"""Single-transaction administration, explicitly bound to the existing runtime.

Production mutations go only through the separately qualified bounded SQL
function. A trusted test writer may be injected to exercise rollback in isolated
SQLite fixtures; there is no request-selected writer or default fake success.
"""
from uuid import uuid4
from sqlalchemy import select, text
from app.core.authorization import AccountState, MembershipState, Permission, Role
from app.core.caller_session import CallerUnauthenticated, CallerForbidden, CallerProviderUnavailable
from app.core.professional_permission_delegation import (
    PermissionSubject, DelegationReason, KNOWN_PERMISSIONS,
    administration_decision, permission_decision, delta_decision,
)
from app.models.application_session import ApplicationSessionRecord
from app.models.professional_account import LocalUserRecord, MembershipRecord, MembershipPermissionRecord
from app.models.company_permission_management import MembershipPermissionVersion
from app.schemas.company_permissions import (
    PermissionManagementRead, PermissionPatchRequest, PermissionPatchResponse,
    permission_etag, require_permission_version,
)
from app.b2b_runtime import B2BRouteRuntime


class PermissionAdministrationError(Exception):
    def __init__(self, status: int, code: str):
        self.status, self.code = status, code
        super().__init__(code)


def _reject(reason):
    if reason is DelegationReason.FOREIGN_COMPANY:
        raise PermissionAdministrationError(404, 'COLLABORATOR_UNAVAILABLE')
    if reason is DelegationReason.TARGET_INACTIVE:
        raise PermissionAdministrationError(409, 'TARGET_INACTIVE')
    if reason is DelegationReason.INVALID_SNAPSHOT:
        raise PermissionAdministrationError(503, 'PERMISSION_STATE_UNAVAILABLE')
    raise PermissionAdministrationError(403, 'PERMISSION_ADMINISTRATION_FORBIDDEN')


def postgres_permission_writer(db, *, reference, company_id, user_id, version, add, remove, reason, audit_id):
    # Only the function's EXECUTE privilege is required; no direct grant DML.
    row = db.execute(text('''SELECT next_version, audit_event_id, revoked_sessions
        FROM public.rbac042_change_permissions_v1(CAST(:reference AS text), CAST(:company AS integer),
            CAST(:target AS integer), CAST(:version AS bigint), CAST(:added AS text[]),
            CAST(:removed AS text[]), CAST(:reason AS text), CAST(:audit AS uuid))'''),
        dict(reference=reference.digest, company=company_id, target=user_id, version=version,
             added=list(add), removed=list(remove), reason=reason, audit=str(audit_id))).mappings().one()
    return row


class CompanyPermissionService:
    def __init__(self, runtime, *, qualification_guard, writer=postgres_permission_writer):
        if type(runtime) is not B2BRouteRuntime or not callable(qualification_guard) or not callable(writer):
            raise ValueError('PERMISSION_QUALIFICATION_REQUIRED')
        self.runtime, self.guard, self.writer = runtime, qualification_guard, writer

    def _subject(self, db, company_id, user_id):
        row = db.execute(select(MembershipRecord, LocalUserRecord.state)
            .join(LocalUserRecord, LocalUserRecord.id == MembershipRecord.user_id)
            .where(MembershipRecord.company_id == company_id, MembershipRecord.user_id == user_id)
            .with_for_update(of=MembershipRecord)).one_or_none()
        if row is None:
            raise PermissionAdministrationError(404, 'COLLABORATOR_UNAVAILABLE')
        member, state = row
        grants = db.execute(select(MembershipPermissionRecord.permission, MembershipPermissionRecord.role)
            .where(MembershipPermissionRecord.membership_id == member.id)
            .order_by(MembershipPermissionRecord.permission).with_for_update(read=True)).all()
        if any(grant.role != member.role for grant in grants):
            raise CallerProviderUnavailable()
        return PermissionSubject(user_id, company_id, member.id, Role(member.role), AccountState(state),
                                 MembershipState(member.state), frozenset(grant.permission for grant in grants))

    def _admit(self, db, reference, company_id, user_id):
        # Resolving a digest is NOT authorization. Recheck the persisted session
        # after both user locks; never accept a browser actor id or role.
        actor_id = db.execute(select(ApplicationSessionRecord.user_id)
            .where(ApplicationSessionRecord.secret_digest == reference.digest)).scalar_one_or_none()
        if actor_id is None:
            raise CallerUnauthenticated()
        # Unlocked hints select ONLY lock candidates, never authorize a write.
        # Do not lock an arbitrary foreign user's row before actor admission.
        actor_member = db.execute(select(MembershipRecord.id).where(MembershipRecord.user_id == actor_id,
            MembershipRecord.company_id == company_id, MembershipRecord.state == 'active',
            MembershipRecord.role == 'company_admin')).scalar_one_or_none()
        authority = set(db.execute(select(MembershipPermissionRecord.permission).where(
            MembershipPermissionRecord.membership_id == actor_member,
            MembershipPermissionRecord.permission.in_(('memberships:manage', 'permissions:manage')))).scalars())
        target_member = db.execute(select(MembershipRecord.id).where(MembershipRecord.user_id == user_id,
            MembershipRecord.company_id == company_id)).scalar_one_or_none() if len(authority) == 2 else None
        lock_ids = {actor_id, user_id} if target_member is not None else {actor_id}
        db.execute(select(LocalUserRecord.id).where(LocalUserRecord.id.in_(sorted(lock_ids)))
                   .order_by(LocalUserRecord.id).with_for_update()).all()
        caller = self.runtime._caller(db, reference, self.runtime.clock())
        if (caller.identity.user_id != actor_id or not self.runtime._allowed(caller, company_id,
                (Permission.MEMBERSHIPS_MANAGE, Permission.PERMISSIONS_MANAGE))):
            raise CallerForbidden()
        if len(authority) != 2:
            raise CallerProviderUnavailable()  # Authority changed during candidate selection; never upgrade locks out of order.
        if target_member is None:
            raise PermissionAdministrationError(404, 'COLLABORATOR_UNAVAILABLE')
        actor = self._subject(db, company_id, actor_id)
        target = self._subject(db, company_id, user_id)
        decision = administration_decision(actor, target)
        if not decision.allowed:
            _reject(decision.reason)
        return actor, target

    def _version(self, db, member):
        # Parent membership FOR UPDATE serializes empty/first revision rows.
        value = db.execute(select(MembershipPermissionVersion.version)
            .where(MembershipPermissionVersion.membership_id == member)).scalar_one_or_none()
        return value if value is not None else 0

    def _read(self, db, actor, target):
        delegable, locked = [], []
        for permission in sorted(KNOWN_PERMISSIONS):
            decision = permission_decision(actor, target, permission)
            if decision.allowed:
                delegable.append(permission)
            else:
                locked.append(dict(permission=permission, reason=decision.reason.value))
        version = self._version(db, target.membership_id)
        return PermissionManagementRead(companyId=target.company_id, userId=target.user_id,
            membershipId=target.membership_id, role=target.role.value,
            accountState=target.account_state.value, membershipState=target.membership_state.value,
            assignedPermissions=sorted(target.assigned_permissions), effectivePermissions=sorted(target.assigned_permissions),
            delegablePermissions=delegable, lockedPermissions=locked,
            scope=dict(companyId=target.company_id), version=version,
            etag=permission_etag(target.membership_id, version))

    def read(self, *, reference, company_id, user_id):
        return self._run(reference, company_id, user_id, None, None)

    def patch(self, *, reference, company_id, user_id, request: PermissionPatchRequest, if_match: str):
        return self._run(reference, company_id, user_id, request, if_match)

    def _run(self, reference, company_id, user_id, request, if_match):
        phase = 'work'
        try:
            with self.runtime.sql.session() as db:
                self.runtime._configure(db)
                if self.guard(db.connection()) is not None:
                    raise CallerProviderUnavailable()
                try:
                    actor, target = self._admit(db, reference, company_id, user_id)
                    before = self._read(db, actor, target)
                    if request is None:
                        return before
                    try:
                        require_permission_version(if_match, target.membership_id, before.version)
                    except ValueError:
                        raise PermissionAdministrationError(412, 'PERMISSION_VERSION_CONFLICT') from None
                    decision = delta_decision(actor, target, add=tuple(request.add), remove=tuple(request.remove))
                    if not decision.allowed:
                        _reject(decision.reason)
                    added = tuple(sorted(set(request.add) - target.assigned_permissions))
                    removed = tuple(sorted(set(request.remove) & target.assigned_permissions))
                    if not added and not removed:
                        return PermissionPatchResponse(changed=False, previousVersion=before.version,
                            access=before, auditEventId=None, revokedSessions=0)
                    audit_id = uuid4()
                    receipt = self.writer(db, reference=reference, company_id=company_id, user_id=user_id,
                        version=before.version, add=added, remove=removed, reason=request.reason, audit_id=audit_id)
                    actor, updated = self._admit(db, reference, company_id, user_id)
                    after = self._read(db, actor, updated)
                    expected = (target.assigned_permissions | set(added)) - set(removed)
                    if (updated.assigned_permissions != expected or after.version != receipt['next_version']
                            or str(receipt['audit_event_id']) != str(audit_id)):
                        raise CallerProviderUnavailable()
                    response = PermissionPatchResponse(changed=True, previousVersion=before.version,
                        access=after, auditEventId=audit_id, revokedSessions=receipt['revoked_sessions'])
                    phase = 'commit'
                    db.commit()
                    return response
                except Exception:
                    db.rollback()
                    raise
        except PermissionAdministrationError:
            raise
        except CallerUnauthenticated:
            raise PermissionAdministrationError(401, 'PERMISSION_SESSION_REQUIRED') from None
        except CallerForbidden:
            raise PermissionAdministrationError(403, 'PERMISSION_ADMINISTRATION_FORBIDDEN') from None
        except Exception as error:
            # No SQL, driver message, digest, raw body or secret is exposed.
            if phase != 'commit':
                primary = getattr(getattr(getattr(error, 'orig', None), 'diag', None), 'message_primary', None)
                public_errors = {
                    'RBAC042_SESSION_REQUIRED': (401, 'PERMISSION_SESSION_REQUIRED'),
                    'RBAC042_FORBIDDEN': (403, 'PERMISSION_ADMINISTRATION_FORBIDDEN'),
                    'RBAC042_TARGET_UNAVAILABLE': (404, 'COLLABORATOR_UNAVAILABLE'),
                    'RBAC042_TARGET_INACTIVE': (409, 'TARGET_INACTIVE'),
                    'RBAC042_VERSION_CONFLICT': (412, 'PERMISSION_VERSION_CONFLICT'),
                    'RBAC042_INVALID_REQUEST': (422, 'INVALID_PERMISSION_REQUEST'),
                }
                if primary in public_errors:
                    raise PermissionAdministrationError(*public_errors[primary]) from None
            code = 'PERMISSION_COMMIT_UNCERTAIN' if phase == 'commit' else 'PERMISSION_MANAGEMENT_UNAVAILABLE'
            raise PermissionAdministrationError(503, code) from None
