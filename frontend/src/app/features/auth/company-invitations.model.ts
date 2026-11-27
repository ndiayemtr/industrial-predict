import { authExactKeys, authJsonRecord } from './professional-auth.model';

export type InvitationOperation = 'readiness' | 'list' | 'create' | 'revoke';
export interface InvitationRow {
  id: string; companyId: number; email: string; requestedRole: 'reader' | null;
  state: 'pending' | 'accepted' | 'expired' | 'revoked'; createdAt: string; expiresAt: string;
  deliveryState: 'created' | 'requested' | 'transport_accepted' | 'failed';
  deliveryRequestedAt: string | null; transportAcceptedAt: string | null;
  emailVerifiedAt: string | null;
}
export const INVITATION_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export function invitationRow(value: unknown, company: number): InvitationRow {
  if (!authJsonRecord(value) || !authExactKeys(value,
    ['id', 'companyId', 'email', 'requestedRole', 'state', 'createdAt', 'expiresAt', 'deliveryState', 'deliveryRequestedAt', 'transportAcceptedAt', 'emailVerifiedAt'])
    || value['companyId'] !== company || typeof value['id'] !== 'string' || !INVITATION_ID.test(value['id'])
    || typeof value['email'] !== 'string' || value['email'].length > 254
    || !/^[\x21-\x7e]+$/.test(value['email'])
    || !/^[^\s@]+@[^\s@]+$/.test(value['email']) || value['email'] !== value['email'].trim().toLowerCase()
    || ![null, 'reader'].includes(value['requestedRole'] as null | string)
    || !['pending', 'accepted', 'expired', 'revoked'].includes(value['state'] as string)
    || typeof value['createdAt'] !== 'string' || typeof value['expiresAt'] !== 'string'
    || !Number.isFinite(Date.parse(value['createdAt'])) || !Number.isFinite(Date.parse(value['expiresAt']))
    || Date.parse(value['expiresAt']) <= Date.parse(value['createdAt'])) {
    throw new TypeError('Invalid invitation');
  }
  if (!['created', 'requested', 'transport_accepted', 'failed'].includes(value['deliveryState'] as string)
    || (value['deliveryState'] === 'created' ? value['deliveryRequestedAt'] !== null
      : typeof value['deliveryRequestedAt'] !== 'string' || !Number.isFinite(Date.parse(value['deliveryRequestedAt'])))
    || (value['deliveryState'] === 'transport_accepted' ? typeof value['transportAcceptedAt'] !== 'string'
      || !Number.isFinite(Date.parse(value['transportAcceptedAt'])) : value['transportAcceptedAt'] !== null)) {
    throw new TypeError('Invalid invitation delivery');
  }
  if (value['emailVerifiedAt'] !== null && (value['deliveryState'] !== 'transport_accepted'
    || typeof value['emailVerifiedAt'] !== 'string' || !Number.isFinite(Date.parse(value['emailVerifiedAt'])))) {
    throw new TypeError('Invalid email proof');
  }
  return value as unknown as InvitationRow;
}

export function parseInvitationResponse(value: unknown, company: number, operation: InvitationOperation): Record<string, unknown> {
  if (!authJsonRecord(value) || value['companyId'] !== company) throw new TypeError('Invalid invitation scope');
  if (operation === 'readiness') {
    if (!authExactKeys(value, ['companyId', 'available', 'roles']) || typeof value['available'] !== 'boolean'
      || !Array.isArray(value['roles']) || JSON.stringify(value['roles']) !== (value['available'] ? '["reader"]' : '[]')) {
      throw new TypeError('Invalid invitation capability');
    }
  } else if (operation === 'list') {
    if (!authExactKeys(value, ['companyId', 'items', 'page', 'hasMore']) || !Array.isArray(value['items'])
      || value['items'].length > 20 || !Number.isSafeInteger(value['page']) || (value['page'] as number) < 1
      || typeof value['hasMore'] !== 'boolean') throw new TypeError('Invalid invitations');
    value['items'] = value['items'].map(row => invitationRow(row, company));
  } else if (operation === 'create') {
    if (!authExactKeys(value, ['companyId', 'invitation', 'delivery'])
      || !['transport_accepted', 'unavailable'].includes(value['delivery'] as string)) throw new TypeError('Invalid creation');
    value['invitation'] = invitationRow(value['invitation'], company);
    if (value['delivery'] === 'transport_accepted' && (value['invitation'] as InvitationRow).deliveryState !== 'transport_accepted') {
      throw new TypeError('Unconfirmed transport acceptance');
    }
  } else if (!authExactKeys(value, ['companyId', 'revoked']) || value['revoked'] !== true) {
    throw new TypeError('Invalid revocation');
  }
  return value;
}
