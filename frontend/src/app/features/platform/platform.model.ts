import { identityKeys } from '../../shared/identity/user-identity';
import { authExactKeys as keys, authJsonRecord as record } from '../auth/professional-auth.model';
export const PLATFORM_CAPABILITIES = [
  'directory:read',
  'admins:read',
  'permissions:read',
  'permissions:write',
];
export const DELEGABLE = [
  'companies:read',
  'companies:update',
  'assets:read',
  'measurements:read',
  'predictions:read',
  'predictions:analyze',
  'maintenance:write',
];
const KNOWN = [...DELEGABLE, 'memberships:manage', 'permissions:manage'];
export interface PlatformProfile {
  userId: number;
  capabilities: string[];
  companyIds: number[];
  policyVersion: 'platform-administration-v1';
  reauthenticateAt: string;
}
export interface PlatformAccess {
  companyId: number;
  userId: number;
  membershipId: number;
  role: 'company_admin';
  accountState: 'active' | 'suspended';
  membershipState: 'active' | 'inactive';
  assignedPermissions: string[];
  effectivePermissions: string[];
  addablePermissions: string[];
  removablePermissions: string[];
  version: number;
  etag: string;
  policyVersion: 'platform-administration-v1';
}
export interface PlatformDelta {
  add: string[];
  remove: string[];
  reason: string;
}
export interface PlatformReceipt {
  changed: boolean;
  previousVersion: number;
  access: PlatformAccess;
  auditEventId: string | null;
  revokedSessions: number;
}
export interface CompanyRow {
  id: number;
  name: string;
  code: string;
}
export interface AdminRow {
  displayName?: string | null;
  user_id: number;
  account_state: 'active' | 'suspended';
  membership_state: 'active' | 'inactive';
}
export interface Slice<T> {
  items: T[];
  page: number;
  hasMore: boolean;
}
export const positive = (v: unknown): v is number =>
  typeof v === 'number' && Number.isSafeInteger(v) && v > 0 && v <= 2147483647;
function strings(v: unknown, allowed: string[]): v is string[] {
  return (
    Array.isArray(v) &&
    v.every((x) => typeof x === 'string' && allowed.includes(x)) &&
    new Set(v).size === v.length
  );
}
function fail(): never {
  throw new TypeError('Réponse administrative invalide.');
}
export function profile(v: unknown): PlatformProfile {
  if (
    !record(v) ||
    !keys(v, ['userId', 'capabilities', 'companyIds', 'policyVersion', 'reauthenticateAt']) ||
    !positive(v['userId']) ||
    !strings(v['capabilities'], PLATFORM_CAPABILITIES) ||
    !v['capabilities'].includes('directory:read') ||
    !Array.isArray(v['companyIds']) ||
    !v['companyIds'].every(positive) ||
    new Set(v['companyIds']).size !== v['companyIds'].length ||
    v['policyVersion'] !== 'platform-administration-v1' ||
    typeof v['reauthenticateAt'] !== 'string' ||
    !/(?:Z|\+00:00)$/.test(v['reauthenticateAt']) ||
    !Number.isFinite(Date.parse(v['reauthenticateAt']))
  )
    return fail();
  return {
    userId: v['userId'],
    capabilities: v['capabilities'],
    companyIds: v['companyIds'],
    policyVersion: v['policyVersion'],
    reauthenticateAt: v['reauthenticateAt'],
  };
}
export function access(v: unknown, company: number, user: number): PlatformAccess {
  const fields = [
    'companyId',
    'userId',
    'membershipId',
    'role',
    'accountState',
    'membershipState',
    'assignedPermissions',
    'effectivePermissions',
    'addablePermissions',
    'removablePermissions',
    'version',
    'etag',
    'policyVersion',
  ];
  if (
    !record(v) ||
    !keys(v, fields) ||
    v['companyId'] !== company ||
    v['userId'] !== user ||
    !positive(v['membershipId']) ||
    v['role'] !== 'company_admin' ||
    !['active', 'suspended'].includes(String(v['accountState'])) ||
    !['active', 'inactive'].includes(String(v['membershipState'])) ||
    !strings(v['assignedPermissions'], KNOWN) ||
    !strings(v['effectivePermissions'], KNOWN) ||
    !strings(v['addablePermissions'], DELEGABLE) ||
    !strings(v['removablePermissions'], DELEGABLE) ||
    typeof v['version'] !== 'number' ||
    !Number.isSafeInteger(v['version']) ||
    v['version'] < 0 ||
    v['etag'] !== `"permissions-v1-${v['membershipId']}-${v['version']}"` ||
    v['policyVersion'] !== 'platform-administration-v1'
  )
    return fail();
  const assigned = v['assignedPermissions'];
  if (
    v['effectivePermissions'].some((p) => !assigned.includes(p)) ||
    ((v['accountState'] !== 'active' || v['membershipState'] !== 'active') &&
      v['effectivePermissions'].length)
  )
    return fail();
  return {
    companyId: company,
    userId: user,
    membershipId: v['membershipId'],
    role: 'company_admin',
    accountState: v['accountState'] === 'active' ? 'active' : 'suspended',
    membershipState: v['membershipState'] === 'active' ? 'active' : 'inactive',
    assignedPermissions: v['assignedPermissions'],
    effectivePermissions: v['effectivePermissions'],
    addablePermissions: v['addablePermissions'],
    removablePermissions: v['removablePermissions'],
    version: v['version'],
    etag: String(v['etag']),
    policyVersion: v['policyVersion'],
  };
}
export function delta(v: PlatformDelta, previous: PlatformAccess): void {
  if (
    !record(v) ||
    !keys(v, ['add', 'remove', 'reason']) ||
    !strings(v.add, previous.addablePermissions) ||
    !strings(v.remove, previous.removablePermissions) ||
    (!v.add.length && !v.remove.length) ||
    v.add.some((p) => v.remove.includes(p)) ||
    typeof v.reason !== 'string' ||
    v.reason.length < 8 ||
    v.reason.length > 500 ||
    v.reason !== v.reason.trim() ||
    /[\x00-\x1f\x7f]/.test(v.reason)
  )
    fail();
}
export function receipt(
  v: unknown,
  previous: PlatformAccess,
  change: PlatformDelta,
): PlatformReceipt {
  if (
    !record(v) ||
    !keys(v, ['changed', 'previousVersion', 'access', 'auditEventId', 'revokedSessions']) ||
    typeof v['changed'] !== 'boolean' ||
    v['previousVersion'] !== previous.version ||
    typeof v['revokedSessions'] !== 'number' ||
    !Number.isSafeInteger(v['revokedSessions']) ||
    v['revokedSessions'] < 0
  )
    return fail();
  const next = access(v['access'], previous.companyId, previous.userId);
  if (next.membershipId !== previous.membershipId) return fail();
  const expected = new Set(
    [...previous.assignedPermissions, ...change.add].filter((p) => !change.remove.includes(p)),
  );
  if (
    next.assignedPermissions.length !== expected.size ||
    next.assignedPermissions.some((p) => !expected.has(p))
  )
    return fail();
  if (
    v['changed']
      ? next.version <= previous.version ||
        typeof v['auditEventId'] !== 'string' ||
        !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(v['auditEventId'])
      : next.version !== previous.version ||
        v['auditEventId'] !== null ||
        v['revokedSessions'] !== 0
  )
    return fail();
  return {
    changed: v['changed'],
    previousVersion: previous.version,
    access: next,
    auditEventId: typeof v['auditEventId'] === 'string' ? v['auditEventId'] : null,
    revokedSessions: v['revokedSessions'],
  };
}
export function companies(v: unknown, page: number, allowed: number[]): Slice<CompanyRow> {
  if (
    !record(v) ||
    !keys(v, ['items', 'page', 'hasMore']) ||
    v['page'] !== page ||
    typeof v['hasMore'] !== 'boolean' ||
    !Array.isArray(v['items']) ||
    v['items'].length > 20
  )
    return fail();
  const items = v['items'].map((row) => {
    if (
      !record(row) ||
      !keys(row, ['id', 'name', 'code']) ||
      !positive(row['id']) ||
      !allowed.includes(row['id']) ||
      typeof row['name'] !== 'string' ||
      !row['name'].trim() ||
      typeof row['code'] !== 'string' ||
      !row['code'].trim()
    )
      return fail();
    return { id: row['id'], name: row['name'], code: row['code'] };
  });
  if (new Set(items.map((r) => r.id)).size !== items.length) return fail();
  return { items, page, hasMore: v['hasMore'] };
}
export function admins(v: unknown, company: number, page: number): Slice<AdminRow> {
  if (
    !record(v) ||
    !keys(v, ['items', 'companyId', 'page', 'hasMore']) ||
    v['companyId'] !== company ||
    v['page'] !== page ||
    typeof v['hasMore'] !== 'boolean' ||
    !Array.isArray(v['items']) ||
    v['items'].length > 20
  )
    return fail();
  const items: AdminRow[] = v['items'].map((row) => {
    if (
      !record(row) ||
      !identityKeys(row, ['user_id', 'account_state', 'membership_state']) ||
      !positive(row['user_id']) ||
      !['active', 'suspended'].includes(String(row['account_state'])) ||
      !['active', 'inactive'].includes(String(row['membership_state']))
    )
      return fail();
    return {
      ...('displayName' in row ? {displayName: row['displayName'] as string | null} : {}),
      user_id: row['user_id'],
      account_state: row['account_state'] === 'active' ? 'active' : 'suspended',
      membership_state: row['membership_state'] === 'active' ? 'active' : 'inactive',
    };
  });
  if (new Set(items.map((r) => r.user_id)).size !== items.length) return fail();
  return { items, page, hasMore: v['hasMore'] };
}
