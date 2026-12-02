import { authExactKeys as keys, authJsonRecord as record, PROFESSIONAL_PERMISSIONS } from './professional-auth.model';

export interface PermissionManagementRead {
  readonly canManagePermissions: true;
  readonly companyId: number; readonly userId: number; readonly membershipId: number;
  readonly role: 'reader' | 'technician' | 'company_admin';
  readonly accountState: 'active'; readonly membershipState: 'active';
  readonly assignedPermissions: readonly string[]; readonly effectivePermissions: readonly string[];
  readonly delegablePermissions: readonly string[];
  readonly lockedPermissions: readonly { permission: string; reason: string }[];
  readonly scope: { companyId: number; level: 'COMPANY'; siteIds: null; equipmentIds: null };
  readonly resourceAuthorization: 'NOT_EVALUATED'; readonly policyVersion: 'professional-permission-delegation-v1';
  readonly version: number; readonly etag: string;
}
export interface PermissionPatchRequest { readonly add: readonly string[]; readonly remove: readonly string[]; readonly reason: string; }
export interface PermissionPatchResponse {
  readonly changed: boolean; readonly previousVersion: number; readonly access: PermissionManagementRead;
  readonly auditEventId: string | null; readonly revokedSessions: number;
}
const DELEGABLE = new Set(['companies:read','companies:update','assets:read','measurements:read',
  'predictions:read','predictions:analyze','maintenance:write']);
const REASONS = ['PROTECTED_PERMISSION','NOT_DELEGABLE','ROLE_INCOMPATIBLE','ACTOR_PERMISSION_MISSING'];
const positive = (v: unknown): v is number => Number.isSafeInteger(v) && (v as number) > 0 && (v as number) <= 2147483647;
const version = (v: unknown): v is number => Number.isSafeInteger(v) && (v as number) >= 0;
function permissions(value: unknown): value is string[] {
  return Array.isArray(value) && value.length <= 10 && value.every(p => PROFESSIONAL_PERMISSIONS.some(k => k === p))
    && new Set(value).size === value.length;
}
export function parsePermissionManagement(value: unknown, userId: number, companyId: number): PermissionManagementRead {
  const fail = () => { throw new TypeError('Invalid permission management response'); };
  if (!record(value) || !keys(value, ['canManagePermissions','companyId','userId','membershipId','role','accountState',
    'membershipState','assignedPermissions','effectivePermissions','delegablePermissions','lockedPermissions','scope',
    'resourceAuthorization','policyVersion','version','etag']) || value['canManagePermissions'] !== true
    || value['userId'] !== userId || value['companyId'] !== companyId || !positive(value['membershipId'])
    || !positive(userId) || !positive(companyId) || !['reader','technician','company_admin'].includes(value['role'] as string)
    || value['accountState'] !== 'active' || value['membershipState'] !== 'active'
    || !permissions(value['assignedPermissions']) || !permissions(value['effectivePermissions'])
    || !permissions(value['delegablePermissions']) || !version(value['version'])
    || value['etag'] !== `"permissions-v1-${value['membershipId']}-${value['version']}"`
    || value['resourceAuthorization'] !== 'NOT_EVALUATED' || value['policyVersion'] !== 'professional-permission-delegation-v1'
    || !record(value['scope']) || !keys(value['scope'],['companyId','level','siteIds','equipmentIds'])
    || value['scope']['companyId'] !== companyId || value['scope']['level'] !== 'COMPANY'
    || value['scope']['siteIds'] !== null || value['scope']['equipmentIds'] !== null
    || !Array.isArray(value['lockedPermissions']) || value['lockedPermissions'].length > 10) return fail();
  const assigned = value['assignedPermissions'] as string[], delegable = value['delegablePermissions'] as string[];
  if ((value['effectivePermissions'] as string[]).some(p => !assigned.includes(p)) || delegable.some(p => !DELEGABLE.has(p))) return fail();
  const seen = new Set<string>();
  for (const locked of value['lockedPermissions']) {
    if (!record(locked) || !keys(locked,['permission','reason']) || typeof locked['permission'] !== 'string'
      || !PROFESSIONAL_PERMISSIONS.some(p => p === locked['permission']) || !REASONS.includes(locked['reason'] as string)
      || seen.has(locked['permission']) || delegable.includes(locked['permission'])) return fail();
    seen.add(locked['permission']);
  }
  return value as unknown as PermissionManagementRead;
}
export function validatePermissionPatch(body: PermissionPatchRequest): void {
  if (!record(body) || !keys(body,['add','remove','reason']) || !permissions(body.add) || !permissions(body.remove)
    || body.add.length + body.remove.length === 0 || body.add.some(p => body.remove.includes(p))
    || typeof body.reason !== 'string' || body.reason.length < 8 || body.reason.length > 500
    || body.reason.trim() !== body.reason || /[\x00-\x1f\x7f]/.test(body.reason)) throw new TypeError('Invalid permission delta');
}
export function parsePermissionPatchResponse(value: unknown, previous: PermissionManagementRead): PermissionPatchResponse {
  if (!record(value) || !keys(value,['changed','previousVersion','access','auditEventId','revokedSessions'])
    || typeof value['changed'] !== 'boolean' || value['previousVersion'] !== previous.version
    || !version(value['revokedSessions'])) throw new TypeError('Invalid permission mutation response');
  const access = parsePermissionManagement(value['access'], previous.userId, previous.companyId);
  if (access.membershipId !== previous.membershipId
    || (value['changed'] ? access.version <= previous.version || typeof value['auditEventId'] !== 'string'
        || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value['auditEventId'])
      : access.version !== previous.version || value['auditEventId'] !== null || value['revokedSessions'] !== 0))
    throw new TypeError('Incoherent permission mutation response');
  return { ...value, access } as unknown as PermissionPatchResponse;
}
