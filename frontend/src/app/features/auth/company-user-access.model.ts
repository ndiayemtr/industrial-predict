import { identityKeys } from '../../shared/identity/user-identity';
import { authExactKeys, authJsonRecord, PROFESSIONAL_PERMISSIONS } from './professional-auth.model';

export type CapabilityStatus = 'AUTHORIZED' | 'FORBIDDEN' | 'UNAVAILABLE' | 'PRECONDITION_REQUIRED';
export interface ProfessionalCapability {
  readonly module: string;
  readonly action: string;
  readonly label: string;
  readonly requiredPermissions: readonly string[];
  readonly roleCompatible: boolean | null;
  readonly permissionStatus: 'ALLOW' | 'DENY' | 'NOT_DEFINED';
  readonly availability: 'ACTIVE' | 'INACTIVE' | 'FUTURE';
  readonly status: CapabilityStatus;
  readonly reason: string;
}
export interface CompanyUserAccess {
  readonly catalogVersion: 'auth-mvp-capabilities-v1';
  readonly userId: number;
  readonly displayName?: string | null;
  readonly companyId: number;
  readonly membershipId: number;
  readonly role: string;
  readonly accountState: 'active' | 'suspended';
  readonly membershipState: 'active' | 'inactive';
  readonly assignedPermissions: readonly string[];
  readonly effectivePermissions: readonly string[];
  readonly incompatibilities: readonly string[];
  readonly scope: { readonly companyId: number; readonly level: 'COMPANY'; readonly siteIds: null; readonly equipmentIds: null };
  readonly resourceAuthorization: 'NOT_EVALUATED';
  readonly capabilities: readonly ProfessionalCapability[];
}
const modules = ['dashboard', 'companies', 'sites', 'equipments', 'sensors', 'assets', 'measurements', 'predictions',
  'recommendations', 'maintenance', 'users', 'invitations', 'permissions', 'notifications', 'reports', 'settings'];
const statuses = ['AUTHORIZED', 'FORBIDDEN', 'UNAVAILABLE', 'PRECONDITION_REQUIRED'];
export function parseCompanyUserAccess(value: unknown, userId: number, companyId: number): CompanyUserAccess {
  const fail = () => { throw new TypeError('Invalid collaborator access response'); };
  const text = (v: unknown): v is string => typeof v === 'string' && v.trim().length > 0 && v.length <= 200 && !/[\x00-\x1f\x7f]/.test(v);
  const texts = (v: unknown): v is string[] => Array.isArray(v) && v.every(text) && new Set(v).size === v.length;
  if (!authJsonRecord(value) || !identityKeys(value, ['catalogVersion', 'userId', 'companyId', 'membershipId', 'role', 'accountState',
    'membershipState', 'assignedPermissions', 'effectivePermissions', 'incompatibilities', 'scope', 'resourceAuthorization', 'capabilities'])
    || value['catalogVersion'] !== 'auth-mvp-capabilities-v1' || value['userId'] !== userId || value['companyId'] !== companyId
    || !Number.isSafeInteger(value['membershipId']) || (value['membershipId'] as number) <= 0 || !text(value['role'])
    || !['active', 'suspended'].includes(value['accountState'] as string) || !['active', 'inactive'].includes(value['membershipState'] as string)
    || !texts(value['assignedPermissions']) || !texts(value['effectivePermissions']) || !texts(value['incompatibilities'])
    || !authJsonRecord(value['scope']) || !authExactKeys(value['scope'], ['companyId', 'level', 'siteIds', 'equipmentIds'])
    || value['scope']['companyId'] !== companyId || value['scope']['level'] !== 'COMPANY'
    || value['scope']['siteIds'] !== null || value['scope']['equipmentIds'] !== null
    || value['resourceAuthorization'] !== 'NOT_EVALUATED'
    || !Array.isArray(value['capabilities']) || value['capabilities'].length === 0 || value['capabilities'].length > 100) return fail();
  const assigned = value['assignedPermissions'] as string[];
  if ((value['effectivePermissions'] as string[]).some(p => !assigned.includes(p) || !PROFESSIONAL_PERMISSIONS.some(known => known === p))) return fail();
  if ((value['accountState'] !== 'active' || value['membershipState'] !== 'active' || value['incompatibilities'].length > 0)
    && value['effectivePermissions'].length > 0) return fail();
  const seen = new Set<string>();
  for (const c of value['capabilities']) {
    if (!authJsonRecord(c) || !authExactKeys(c, ['module', 'action', 'label', 'requiredPermissions', 'roleCompatible', 'permissionStatus', 'availability', 'status', 'reason'])
      || !modules.includes(c['module'] as string) || !text(c['action']) || !text(c['label']) || !text(c['reason'])
      || !texts(c['requiredPermissions']) || c['requiredPermissions'].some(p => !PROFESSIONAL_PERMISSIONS.some(known => known === p))
      || ![true, false, null].includes(c['roleCompatible'] as boolean | null)
      || !['ALLOW', 'DENY', 'NOT_DEFINED'].includes(c['permissionStatus'] as string)
      || !['ACTIVE', 'INACTIVE', 'FUTURE'].includes(c['availability'] as string) || !statuses.includes(c['status'] as string)) return fail();
    const key = c['module'] + ':' + c['action'];
    if (seen.has(key)) return fail();
    seen.add(key);
    if ((c['status'] === 'FORBIDDEN' && c['permissionStatus'] !== 'DENY')
      || (['AUTHORIZED', 'PRECONDITION_REQUIRED'].includes(c['status'] as string)
        && (c['availability'] !== 'ACTIVE' || c['permissionStatus'] !== 'ALLOW'))
      || (c['status'] === 'UNAVAILABLE' && (c['availability'] === 'ACTIVE' || c['permissionStatus'] === 'DENY'))) return fail();
  }
  return value as unknown as CompanyUserAccess;
}
