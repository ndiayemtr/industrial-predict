import { authExactKeys, authJsonRecord } from '../../auth/professional-auth.model';
import { measurementInstant } from '../../measurements/utils/measurement-time';

export type TrackingStatus = 'PENDING' | 'UNDER_REVIEW' | 'ACTION_REQUIRED' | 'REJECTED';
export type DecisionAction = 'CONFIRM_ACTION' | 'REJECT';
export type TrackingAction = 'TAKE_OWNERSHIP' | DecisionAction;
export type TrackingOperation =
  | { kind: 'read' }
  | { kind: 'take'; expectedVersion: number }
  | { kind: 'decide'; action: DecisionAction; expectedVersion: number; comment?: string };
export interface TrackingEvent {
  id: number;
  recommendation_id: number;
  action: TrackingAction;
  from_status: TrackingStatus;
  to_status: TrackingStatus;
  version: number;
  actor_user_id: number;
  occurred_at: string;
  comment?: string | null;
}
export interface TrackingIdentity {
  user_id: number;
  label: string;
}
export interface R102Tracking {
  recommendation_id: number;
  company_id: number;
  equipment_id: number;
  status: TrackingStatus;
  version: number;
  owner_user_id: number | null;
  taken_at: string | null;
  events: TrackingEvent[];
  identities?: TrackingIdentity[];
}
export const MAX_TRACKING_COMMENT = 500;
export function normalizeTrackingComment(raw: unknown): string | null {
  if (raw === undefined || raw === null) return null;
  if (typeof raw !== 'string') throw new TypeError('Invalid comment');
  const value = raw.replace(/\r\n?/g, '\n');
  if (/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/.test(value)) throw new TypeError('Invalid comment');
  const normalized = value.replace(/^[\p{White_Space}\uFEFF]+|[\p{White_Space}\uFEFF]+$/gu, '');
  if (Array.from(normalized).length > MAX_TRACKING_COMMENT)
    throw new TypeError('Comment exceeds 500 characters');
  return normalized || null;
}
export const terminalTracking = (status: TrackingStatus) =>
  status === 'ACTION_REQUIRED' || status === 'REJECTED';
export const trackingTarget = (action: TrackingAction): TrackingStatus =>
  action === 'TAKE_OWNERSHIP'
    ? 'UNDER_REVIEW'
    : action === 'CONFIRM_ACTION'
      ? 'ACTION_REQUIRED'
      : 'REJECTED';
const status = (v: unknown): v is TrackingStatus =>
  v === 'PENDING' || v === 'UNDER_REVIEW' || v === 'ACTION_REQUIRED' || v === 'REJECTED';
const action = (v: unknown): v is TrackingAction =>
  v === 'TAKE_OWNERSHIP' || v === 'CONFIRM_ACTION' || v === 'REJECT';
const id = (v: unknown): v is number =>
  typeof v === 'number' && Number.isSafeInteger(v) && v > 0 && v <= 2147483647;
function utc(v: unknown): v is string {
  if (typeof v !== 'string' || !/(Z|\+00:00)$/.test(v)) return false;
  measurementInstant(v);
  return true;
}
export function trackingCommand(operation: Exclude<TrackingOperation, { kind: 'read' }>) {
  if (
    !Number.isSafeInteger(operation.expectedVersion) ||
    operation.expectedVersion < 0 ||
    operation.expectedVersion > 2147483647
  )
    throw new TypeError('Invalid version');
  if (operation.kind === 'take')
    return { action: 'TAKE_OWNERSHIP', expected_version: operation.expectedVersion };
  if (operation.kind !== 'decide' || !['CONFIRM_ACTION', 'REJECT'].includes(operation.action))
    throw new TypeError('Invalid action');
  const comment = normalizeTrackingComment(operation.comment);
  if (operation.action === 'REJECT' && !comment)
    throw new TypeError('Rejection justification required');
  return {
    action: operation.action,
    expected_version: operation.expectedVersion,
    ...(comment === null ? {} : { comment }),
  };
}
export function parseTracking(
  value: unknown,
  company: number,
  equipment: number,
  record: number,
): R102Tracking {
  const invalid = () => new TypeError('Invalid maintenance tracking');
  const keys = ['recommendation_id', 'company_id', 'equipment_id', 'status', 'version', 'owner_user_id', 'taken_at', 'events'];
  if (
    !authJsonRecord(value) ||
    !(authExactKeys(value, keys) || authExactKeys(value, [...keys, 'identities'])) ||
    value['recommendation_id'] !== record ||
    value['company_id'] !== company ||
    value['equipment_id'] !== equipment ||
    !status(value['status']) ||
    !Array.isArray(value['events'])
  )
    throw invalid();
  const base = { recommendation_id: record, company_id: company, equipment_id: equipment };
  if (value['status'] === 'PENDING') {
    if (
      value['version'] !== 0 ||
      value['owner_user_id'] !== null ||
      value['taken_at'] !== null ||
      value['events'].length
    )
      throw invalid();
    return {
      ...base,
      status: 'PENDING',
      version: 0,
      owner_user_id: null,
      taken_at: null,
      events: [],
      ...identityProjection(value['identities'], new Set<number>()),
    };
  }
  if (
    typeof value['version'] !== 'number' ||
    ![1, 2].includes(value['version']) ||
    !id(value['owner_user_id']) ||
    !utc(value['taken_at']) ||
    value['events'].length !== value['version']
  )
    throw invalid();
  const events: TrackingEvent[] = [];
  let previous: TrackingStatus = 'PENDING',
    stamp = measurementInstant(value['taken_at']);
  for (const raw of value['events']) {
    if (
      !authJsonRecord(raw) ||
      !(
        authExactKeys(raw, [
          'id',
          'recommendation_id',
          'action',
          'from_status',
          'to_status',
          'version',
          'actor_user_id',
          'occurred_at',
        ]) ||
        authExactKeys(raw, [
          'id',
          'recommendation_id',
          'action',
          'from_status',
          'to_status',
          'version',
          'actor_user_id',
          'occurred_at',
          'comment',
        ])
      ) ||
      !id(raw['id']) ||
      raw['recommendation_id'] !== record ||
      !action(raw['action']) ||
      raw['from_status'] !== previous ||
      !status(raw['to_status']) ||
      raw['to_status'] !== trackingTarget(raw['action']) ||
      raw['version'] !== events.length + 1 ||
      !id(raw['actor_user_id']) ||
      !utc(raw['occurred_at']) ||
      terminalTracking(previous) ||
      (raw['action'] === 'TAKE_OWNERSHIP' && previous !== 'PENDING')
    )
      throw invalid();
    const comment = normalizeTrackingComment(raw['comment']);
    if (
      (raw['comment'] !== undefined && raw['comment'] !== null && raw['comment'] !== comment) ||
      (raw['action'] === 'REJECT' && !comment) ||
      (raw['action'] === 'TAKE_OWNERSHIP' && comment !== null)
    )
      throw invalid();
    const now = measurementInstant(raw['occurred_at']);
    if (now < stamp) throw invalid();
    if (
      !events.length &&
      (raw['actor_user_id'] !== value['owner_user_id'] ||
        now !== measurementInstant(value['taken_at']))
    )
      throw invalid();
    if (events.some((e) => e.id === raw['id'])) throw invalid();
    events.push({
      id: raw['id'],
      recommendation_id: record,
      action: raw['action'],
      from_status: previous,
      to_status: raw['to_status'],
      version: events.length + 1,
      actor_user_id: raw['actor_user_id'],
      occurred_at: raw['occurred_at'],
      ...(comment === null ? {} : { comment }),
    });
    previous = raw['to_status'];
    stamp = now;
  }
  if (previous !== value['status']) throw invalid();
  return {
    ...base,
    status: value['status'],
    version: value['version'],
    owner_user_id: value['owner_user_id'],
    taken_at: value['taken_at'],
    events,
    ...identityProjection(value['identities'], new Set([value['owner_user_id'], ...events.map(e => e.actor_user_id)])),
  };
}

function identityProjection(raw: unknown, participants: Set<number>): { identities?: TrackingIdentity[] } {
  if (raw === undefined) return {};
  if (!Array.isArray(raw) || raw.length > 3) throw new TypeError('Invalid display identities');
  const identities: TrackingIdentity[] = [];
  for (const entry of raw) {
    if (!authJsonRecord(entry) || !authExactKeys(entry, ['user_id', 'label'])
      || !id(entry['user_id']) || !participants.has(entry['user_id'])
      || identities.some(value => value.user_id === entry['user_id'])
      || typeof entry['label'] !== 'string' || !entry['label'].trim()
      || entry['label'] !== entry['label'].trim() || Array.from(entry['label']).length > 254
      || /[\x00-\x1f\x7f]/.test(entry['label'])) throw new TypeError('Invalid display identities');
    identities.push({user_id: entry['user_id'], label: entry['label']});
  }
  return {identities};
}
