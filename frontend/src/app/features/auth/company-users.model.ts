import { identityKeys } from '../../shared/identity/user-identity';
import { authExactKeys, authJsonRecord } from './professional-auth.model';

export interface CompanyUser {
  readonly userId: number;
  readonly displayName?: string | null;
  readonly role: string;
  readonly accountState: 'active' | 'suspended';
  readonly membershipState: 'active' | 'inactive';
}
export interface CompanyUsersPage {
  readonly companyId: number;
  readonly items: readonly CompanyUser[];
  readonly total: number;
  readonly page: number;
  readonly page_size: number;
  readonly pages: number;
}
export function parseCompanyUsers(value: unknown, companyId: number, page: number): CompanyUsersPage {
  if (!authJsonRecord(value) || !authExactKeys(value, ['companyId', 'items', 'total', 'page', 'page_size', 'pages'])
    || value['companyId'] !== companyId || value['page'] !== page || value['page_size'] !== 20
    || !Number.isSafeInteger(value['total']) || (value['total'] as number) < 0
    || value['pages'] !== Math.ceil((value['total'] as number) / 20)
    || !Array.isArray(value['items']) || value['items'].length > 20 || value['items'].length > (value['total'] as number)) {
    throw new TypeError('Invalid company users page');
  }
  const seen = new Set<number>();
  const items = value['items'].map((row: unknown): CompanyUser => {
    if (!authJsonRecord(row) || !identityKeys(row, ['userId', 'role', 'accountState', 'membershipState'])
      || !Number.isSafeInteger(row['userId']) || (row['userId'] as number) <= 0 || seen.has(row['userId'] as number)
      || typeof row['role'] !== 'string' || !row['role'].length || row['role'].length > 200
      || row['role'].trim() !== row['role'] || /[\u0000-\u001f\u007f]/.test(row['role'])
      || !['active', 'suspended'].includes(row['accountState'] as string)
      || !['active', 'inactive'].includes(row['membershipState'] as string)) throw new TypeError('Invalid collaborator');
    seen.add(row['userId'] as number);
    return Object.freeze({ ...('displayName' in row ? {displayName: row['displayName'] as string | null} : {}), userId: row['userId'] as number, role: row['role'],
      accountState: row['accountState'] as CompanyUser['accountState'], membershipState: row['membershipState'] as CompanyUser['membershipState'] });
  });
  return Object.freeze({ companyId, items: Object.freeze(items), total: value['total'] as number,
    page, page_size: 20, pages: value['pages'] as number });
}
