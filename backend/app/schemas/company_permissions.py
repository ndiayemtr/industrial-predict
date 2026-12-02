"""Unbound management DTOs. No routes, dependencies, database or identity input."""
import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.authorization import Role
from app.core.professional_permission_delegation import (
    DELEGABLE_PERMISSIONS, POLICY_VERSION, prepared_role_ceiling,
)

PermissionCode = Literal['companies:read', 'companies:update', 'companies:create', 'assets:read',
    'measurements:read', 'predictions:read', 'predictions:analyze', 'maintenance:write',
    'memberships:manage', 'permissions:manage']
PositiveId = Annotated[int, Field(strict=True, gt=0, le=2147483647)]
Version = Annotated[int, Field(strict=True, ge=0, le=9223372036854775807)]
PermissionList = Annotated[list[PermissionCode], Field(max_length=10)]


def permission_etag(membership_id: int, version: int) -> str:
    if (type(membership_id) is not int or not 0 < membership_id <= 2147483647
            or type(version) is not int or not 0 <= version <= 9223372036854775807):
        raise ValueError('INVALID_PERMISSION_VERSION')
    return f'"permissions-v1-{membership_id}-{version}"'


def parse_permission_etag(value: str) -> tuple[int, int]:
    if type(value) is not str or len(value) > 80:
        raise ValueError('STRONG_PERMISSION_ETAG_REQUIRED')
    match = re.fullmatch(r'"permissions-v1-([1-9][0-9]{0,9})-(0|[1-9][0-9]{0,18})"', value)
    if match is None:
        raise ValueError('STRONG_PERMISSION_ETAG_REQUIRED')
    member, version = map(int, match.groups())
    permission_etag(member, version)
    return member, version


def require_permission_version(value: str, membership_id: int, version: int) -> None:
    """Compare only under retained DB locks in the future writer, never as auth."""
    permission_etag(membership_id, version)
    if parse_permission_etag(value) != (membership_id, version):
        raise ValueError('PERMISSION_VERSION_CONFLICT')


class StrictDTO(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)


class PermissionPrecondition(StrictDTO):
    """Future route must require this If-Match header (missing -> HTTP 428)."""
    if_match: str

    @field_validator('if_match')
    @classmethod
    def strong_etag(cls, value):
        parse_permission_etag(value)
        return value


class CompanyPermissionScope(StrictDTO):
    companyId: PositiveId
    level: Literal['COMPANY'] = 'COMPANY'
    siteIds: None = None
    equipmentIds: None = None


class LockedPermission(StrictDTO):
    permission: PermissionCode
    reason: Literal['PROTECTED_PERMISSION', 'NOT_DELEGABLE', 'ROLE_INCOMPATIBLE', 'ACTOR_PERMISSION_MISSING']


class PermissionManagementRead(StrictDTO):
    canManagePermissions: Literal[True] = True
    companyId: PositiveId
    userId: PositiveId
    membershipId: PositiveId
    role: Literal['reader', 'technician', 'company_admin']
    accountState: Literal['active', 'suspended']
    membershipState: Literal['active', 'inactive']
    assignedPermissions: PermissionList
    effectivePermissions: PermissionList
    delegablePermissions: PermissionList
    lockedPermissions: Annotated[list[LockedPermission], Field(max_length=10)]
    scope: CompanyPermissionScope
    resourceAuthorization: Literal['NOT_EVALUATED'] = 'NOT_EVALUATED'
    version: Version
    etag: str
    policyVersion: Literal['professional-permission-delegation-v1'] = POLICY_VERSION

    @model_validator(mode='after')
    def coherent(self):
        assigned, effective, delegable = (set(self.assignedPermissions), set(self.effectivePermissions), set(self.delegablePermissions))
        for values in (self.assignedPermissions, self.effectivePermissions, self.delegablePermissions):
            if len(set(values)) != len(values):
                raise ValueError('DUPLICATE_PERMISSION')
        ceiling = prepared_role_ceiling(Role(self.role))
        if not assigned <= ceiling or not effective <= assigned:
            raise ValueError('INCOHERENT_EFFECTIVE_PERMISSIONS')
        if (self.accountState != 'active' or self.membershipState != 'active') and effective:
            raise ValueError('INACTIVE_EFFECTIVE_PERMISSIONS')
        if not delegable <= DELEGABLE_PERMISSIONS & ceiling:
            raise ValueError('INCOHERENT_DELEGABLE_PERMISSIONS')
        locked = [entry.permission for entry in self.lockedPermissions]
        if len(set(locked)) != len(locked) or set(locked) & delegable:
            raise ValueError('INCOHERENT_LOCKED_PERMISSIONS')
        if self.scope.companyId != self.companyId or self.etag != permission_etag(self.membershipId, self.version):
            raise ValueError('INCOHERENT_SCOPE_OR_ETAG')
        return self


class PermissionPatchRequest(StrictDTO):
    add: PermissionList
    remove: PermissionList
    reason: Annotated[str, Field(min_length=8, max_length=500)]

    @field_validator('reason')
    @classmethod
    def clean_reason(cls, value):
        if value != value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ValueError('INVALID_ADMINISTRATION_REASON')
        return value

    @model_validator(mode='after')
    def valid_delta(self):
        if (not self.add and not self.remove or len(set(self.add)) != len(self.add)
                or len(set(self.remove)) != len(self.remove) or set(self.add) & set(self.remove)):
            raise ValueError('INVALID_PERMISSION_DELTA')
        return self


class PermissionPatchResponse(StrictDTO):
    changed: bool
    previousVersion: Version
    access: PermissionManagementRead
    auditEventId: UUID | None
    revokedSessions: Annotated[int, Field(strict=True, ge=0)]

    @model_validator(mode='after')
    def committed_result(self):
        if self.changed:
            if self.auditEventId is None or self.access.version <= self.previousVersion:
                raise ValueError('COMMITTED_CHANGE_REQUIRED')
        elif self.auditEventId is not None or self.revokedSessions != 0 or self.access.version != self.previousVersion:
            raise ValueError('INCOHERENT_NOOP')
        return self
