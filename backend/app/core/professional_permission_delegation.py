"""Prepared RBAC-04.2 policy, with no runtime binding or grant side effects.

Subjects must be freshly loaded by a trusted server transaction AFTER session
validation. These dataclasses and a decision do not authenticate a caller, prove
freshness, or authorize a resource. RBAC-04.2-02 adds the explicit management
authority to the contracts; a qualified SQL installation and stored grant are
still required. No authority is inferred from a role or enabled here.
"""
from dataclasses import dataclass
from enum import Enum

from app.core.authorization import AccountState, MembershipState, Permission, Role, _role_permissions

POLICY_VERSION = 'professional-permission-delegation-v1'
MANAGEMENT_AUTHORITY = 'permissions:manage'
PROTECTED_PERMISSIONS = frozenset((Permission.MEMBERSHIPS_MANAGE.value, MANAGEMENT_AUTHORITY))
KNOWN_PERMISSIONS = frozenset(p.value for p in Permission) | {MANAGEMENT_AUTHORITY}
DELEGABLE_PERMISSIONS = frozenset((
    'companies:read', 'companies:update', 'assets:read', 'measurements:read',
    'predictions:read', 'predictions:analyze', 'maintenance:write',
))


class DelegationReason(str, Enum):
    ALLOWED = 'ALLOWED'
    INVALID_SNAPSHOT = 'INVALID_SNAPSHOT'
    ACTOR_NOT_AUTHORIZED = 'ACTOR_NOT_AUTHORIZED'
    FOREIGN_COMPANY = 'FOREIGN_COMPANY'
    SELF_MODIFICATION = 'SELF_MODIFICATION'
    TARGET_INACTIVE = 'TARGET_INACTIVE'
    UNKNOWN_PERMISSION = 'UNKNOWN_PERMISSION'
    PROTECTED_PERMISSION = 'PROTECTED_PERMISSION'
    NOT_DELEGABLE = 'NOT_DELEGABLE'
    ROLE_INCOMPATIBLE = 'ROLE_INCOMPATIBLE'
    ACTOR_PERMISSION_MISSING = 'ACTOR_PERMISSION_MISSING'
    INVALID_DELTA = 'INVALID_DELTA'


def prepared_role_ceiling(role: Role) -> frozenset[str]:
    """Future ceiling only: existing ceilings plus ONE company_admin authority."""
    if type(role) is not Role:
        return frozenset()
    existing = frozenset(p.value for p in _role_permissions(role))
    return existing | {MANAGEMENT_AUTHORITY} if role is Role.COMPANY_ADMIN else existing


@dataclass(frozen=True, slots=True, repr=False)
class PermissionSubject:
    user_id: int
    company_id: int
    membership_id: int
    role: Role
    account_state: AccountState
    membership_state: MembershipState
    assigned_permissions: frozenset[str]


@dataclass(frozen=True, slots=True)
class DelegationDecision:
    allowed: bool
    reason: DelegationReason
    policy_version: str = POLICY_VERSION


def _decision(reason):
    return DelegationDecision(reason is DelegationReason.ALLOWED, reason)


def _coherent(subject):
    try:
        return (type(subject) is PermissionSubject
            and all(type(v) is int and 0 < v <= 2147483647
                    for v in (subject.user_id, subject.company_id, subject.membership_id))
            and type(subject.role) is Role and type(subject.account_state) is AccountState
            and type(subject.membership_state) is MembershipState
            and type(subject.assigned_permissions) is frozenset
            and all(type(p) is str for p in subject.assigned_permissions)
            and subject.assigned_permissions <= prepared_role_ceiling(subject.role))
    except (AttributeError, TypeError):
        return False


def _active(subject):
    return subject.account_state is AccountState.ACTIVE and subject.membership_state is MembershipState.ACTIVE


def administration_decision(actor: PermissionSubject, target: PermissionSubject) -> DelegationDecision:
    if not _coherent(actor) or not _coherent(target):
        return _decision(DelegationReason.INVALID_SNAPSHOT)
    if (not _active(actor) or actor.role is not Role.COMPANY_ADMIN
            or not PROTECTED_PERMISSIONS <= actor.assigned_permissions):
        return _decision(DelegationReason.ACTOR_NOT_AUTHORIZED)
    if actor.company_id != target.company_id:
        return _decision(DelegationReason.FOREIGN_COMPANY)
    if actor.user_id == target.user_id:
        return _decision(DelegationReason.SELF_MODIFICATION)
    if actor.membership_id == target.membership_id:
        return _decision(DelegationReason.INVALID_SNAPSHOT)
    if not _active(target):
        return _decision(DelegationReason.TARGET_INACTIVE)
    return _decision(DelegationReason.ALLOWED)


def permission_decision(actor: PermissionSubject, target: PermissionSubject, permission: str) -> DelegationDecision:
    admission = administration_decision(actor, target)
    if not admission.allowed:
        return admission
    if type(permission) is not str or permission not in KNOWN_PERMISSIONS:
        return _decision(DelegationReason.UNKNOWN_PERMISSION)
    if permission in PROTECTED_PERMISSIONS:
        return _decision(DelegationReason.PROTECTED_PERMISSION)
    if permission not in DELEGABLE_PERMISSIONS:
        return _decision(DelegationReason.NOT_DELEGABLE)
    if permission not in prepared_role_ceiling(target.role):
        return _decision(DelegationReason.ROLE_INCOMPATIBLE)
    if permission not in actor.assigned_permissions:
        return _decision(DelegationReason.ACTOR_PERMISSION_MISSING)
    return _decision(DelegationReason.ALLOWED)


def delta_decision(actor: PermissionSubject, target: PermissionSubject, *, add: tuple[str, ...],
                   remove: tuple[str, ...]) -> DelegationDecision:
    admission = administration_decision(actor, target)
    if not admission.allowed:
        return admission
    if (type(add) is not tuple or type(remove) is not tuple or not add and not remove
            or any(type(p) is not str for p in (*add, *remove))):
        return _decision(DelegationReason.INVALID_DELTA)
    if len(set(add)) != len(add) or len(set(remove)) != len(remove) or set(add) & set(remove):
        return _decision(DelegationReason.INVALID_DELTA)
    for permission in (*add, *remove):
        decision = permission_decision(actor, target, permission)
        if not decision.allowed:
            return decision
    return _decision(DelegationReason.ALLOWED)
