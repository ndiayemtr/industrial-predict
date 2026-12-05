import { authExactKeys, authJsonRecord } from '../../auth/professional-auth.model';
import { measurementInstant } from '../../measurements/utils/measurement-time';

export type TrackingOperation = { kind: 'read' } | { kind: 'take'; expectedVersion: number };
export interface TrackingEvent {
  id: number;
  recommendation_id: number;
  action: 'TAKE_OWNERSHIP';
  from_status: 'PENDING';
  to_status: 'UNDER_REVIEW';
  version: 1;
  actor_user_id: number;
  occurred_at: string;
}
export interface R102Tracking {
  recommendation_id: number;
  company_id: number;
  equipment_id: number;
  status: 'PENDING' | 'UNDER_REVIEW';
  version: number;
  owner_user_id: number | null;
  taken_at: string | null;
  events: TrackingEvent[];
}
const id = (v: unknown): v is number =>
  typeof v === 'number' && Number.isSafeInteger(v) && v > 0 && v <= 2147483647;
function utc(v: unknown): v is string {
  if (typeof v !== 'string' || !/(Z|\+00:00)$/.test(v)) return false;
  measurementInstant(v);
  return true;
}
export function parseTracking(
  value: unknown,
  company: number,
  equipment: number,
  record: number,
): R102Tracking {
  const invalid = () => new TypeError('Suivi de maintenance incohérent.');
  if (
    !authJsonRecord(value) ||
    !authExactKeys(value, [
      'recommendation_id',
      'company_id',
      'equipment_id',
      'status',
      'version',
      'owner_user_id',
      'taken_at',
      'events',
    ]) ||
    value['recommendation_id'] !== record ||
    value['company_id'] !== company ||
    value['equipment_id'] !== equipment ||
    !Array.isArray(value['events'])
  )
    throw invalid();
  const base = { recommendation_id: record, company_id: company, equipment_id: equipment };
  if (
    value['status'] === 'PENDING' &&
    value['version'] === 0 &&
    value['owner_user_id'] === null &&
    value['taken_at'] === null &&
    !value['events'].length
  )
    return {
      ...base,
      status: 'PENDING',
      version: 0,
      owner_user_id: null,
      taken_at: null,
      events: [],
    };
  if (
    value['status'] !== 'UNDER_REVIEW' ||
    value['version'] !== 1 ||
    !id(value['owner_user_id']) ||
    !utc(value['taken_at']) ||
    value['events'].length !== 1
  )
    throw invalid();
  const event: unknown = value['events'][0];
  if (
    !authJsonRecord(event) ||
    !authExactKeys(event, [
      'id',
      'recommendation_id',
      'action',
      'from_status',
      'to_status',
      'version',
      'actor_user_id',
      'occurred_at',
    ]) ||
    !id(event['id']) ||
    event['recommendation_id'] !== record ||
    event['action'] !== 'TAKE_OWNERSHIP' ||
    event['from_status'] !== 'PENDING' ||
    event['to_status'] !== 'UNDER_REVIEW' ||
    event['version'] !== 1 ||
    event['actor_user_id'] !== value['owner_user_id'] ||
    event['occurred_at'] !== value['taken_at']
  )
    throw invalid();
  return {
    ...base,
    status: 'UNDER_REVIEW',
    version: 1,
    owner_user_id: value['owner_user_id'],
    taken_at: value['taken_at'],
    events: [
      {
        id: event['id'],
        recommendation_id: record,
        action: 'TAKE_OWNERSHIP',
        from_status: 'PENDING',
        to_status: 'UNDER_REVIEW',
        version: 1,
        actor_user_id: value['owner_user_id'],
        occurred_at: value['taken_at'],
      },
    ],
  };
}
