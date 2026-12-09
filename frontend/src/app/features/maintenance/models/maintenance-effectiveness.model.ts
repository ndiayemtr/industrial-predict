export const effectivenessLabels = {
  EFFECTIVE: 'Efficace', PARTIALLY_EFFECTIVE: 'Partiellement efficace',
  INEFFECTIVE: 'Inefficace', INSUFFICIENT_DATA: 'Données insuffisantes',
} as const;
export type EffectivenessOutcome = keyof typeof effectivenessLabels;
export interface EffectivenessCommand { expected_version: number; before_hours: number; after_hours: number; }
export type EffectivenessOperation = {kind: 'history'; page: number} | {kind: 'detail'; id: number} | {kind: 'evaluate'; body: EffectivenessCommand};
export interface EffectivenessIndicator { sensor_id: number; before_count: number; after_count: number; before_alert_fraction: number; after_alert_fraction: number; before_value_mean: number|null; after_value_mean: number|null; unit: string; }
export interface EffectivenessView {
  id: number; maintenance_id: number; company_id: number; equipment_id: number; sequence: number;
  actor_user_id: number; actor_label: string|null; evaluated_at: string; rules_version: string; outcome: EffectivenessOutcome; evidence_sha256: string;
  evidence: {
    schema_version: string; outcome: EffectivenessOutcome; company_id: number; site_id: number; observed_at: string; p101_version: string;
    intervention: {maintenance_id: number; equipment_id: number; started_at: string; completed_at: string; execution_version: number; declared_outcome: string|null};
    periods: Record<'before'|'after', {start_at: string; end_at: string; end_exclusive: boolean; start_inclusive: boolean}>;
    limitations: string[]; indicators: EffectivenessIndicator[]; samples: unknown[]; criteria: Record<string, unknown>; interpretation: string;
  };
}
export interface EffectivenessPage { items: EffectivenessView[]; page: number; has_more: boolean; }
const record = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);
const positive = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v > 0 && v <= 2147483647;
const instant = (v: unknown): v is string => typeof v === 'string' && /(Z|[+-]\d{2}:\d{2})$/.test(v) && Number.isFinite(Date.parse(v));
function requireValue(v: unknown): asserts v { if (!v) throw new TypeError('Évaluation non confirmée.'); }
export function validateEffectivenessCommand(body: EffectivenessCommand): void {
  requireValue(record(body) && Object.keys(body).sort().join() === 'after_hours,before_hours,expected_version');
  requireValue(Number.isInteger(body.expected_version) && body.expected_version >= 0 && body.expected_version <= 2);
  requireValue([body.before_hours, body.after_hours].every(v => Number.isInteger(v) && v >= 1 && v <= 720));
}
export function parseEffectiveness(value: unknown, company: number, maintenance: number): EffectivenessView {
  requireValue(record(value) && value['company_id'] === company && value['maintenance_id'] === maintenance);
  requireValue(['id','equipment_id','sequence','actor_user_id'].every(k => positive(value[k])) && instant(value['evaluated_at']));
  requireValue(value['actor_label'] === null || typeof value['actor_label'] === 'string');
  requireValue(value['rules_version'] === 'r102-effectiveness-v1' && typeof value['outcome'] === 'string' && Object.hasOwn(effectivenessLabels,value['outcome']));
  requireValue(typeof value['evidence_sha256'] === 'string' && /^[a-f0-9]{64}$/.test(value['evidence_sha256']));
  const e = value['evidence'];
  requireValue(record(e) && e['schema_version'] === 'r102-effectiveness-evidence-v1' && e['company_id'] === company && e['outcome'] === value['outcome']);
  requireValue(positive(e['site_id']) && instant(e['observed_at']) && e['p101_version'] === 'p101-dev-stat-v1');
  const intervention = e['intervention'];
  requireValue(record(intervention) && intervention['maintenance_id'] === maintenance && intervention['equipment_id'] === value['equipment_id']);
  requireValue(instant(intervention['started_at']) && instant(intervention['completed_at']) && Date.parse(intervention['started_at']) <= Date.parse(intervention['completed_at']));
  requireValue([0,2].includes(intervention['execution_version'] as number) && [null,'RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED'].includes(intervention['declared_outcome'] as null|string));
  requireValue(record(e['periods']));
  for (const side of ['before','after']) {
    const p = e['periods'][side];
    requireValue(record(p) && instant(p['start_at']) && instant(p['end_at']) && Date.parse(p['start_at']) < Date.parse(p['end_at']) && p['end_exclusive'] === true && p['start_inclusive'] === (side === 'before'));
    requireValue(side === 'before' ? p['end_at'] === intervention['started_at'] : p['start_at'] === intervention['completed_at']);
  }
  requireValue(Array.isArray(e['limitations']) && e['limitations'].every(v => typeof v === 'string'));
  requireValue(Array.isArray(e['samples']) && Array.isArray(e['indicators']) && record(e['criteria']) && typeof e['interpretation'] === 'string');
  for (const i of e['indicators']) requireValue(record(i) && positive(i['sensor_id']) && positive(i['before_count']) && i['before_count'] === i['after_count'] && i['unit'] === '°C' && ['before_value_mean','after_value_mean'].every(k=>i[k]===null||typeof i[k]==='number'&&Number.isFinite(i[k])) && ['before_alert_fraction','after_alert_fraction'].every(k => typeof i[k] === 'number' && Number.isFinite(i[k]) && i[k] >= 0 && i[k] <= 1));
  if (value['outcome'] !== 'INSUFFICIENT_DATA') requireValue(e['limitations'].length === 0 && e['indicators'].length > 0);
  return value as unknown as EffectivenessView;
}
export function parseEffectivenessPage(value: unknown, company: number, mid: number, page: number): EffectivenessPage {
  requireValue(record(value) && value['page'] === page && typeof value['has_more'] === 'boolean' && Array.isArray(value['items']) && value['items'].length <= 20);
  const items = value['items'].map(v => parseEffectiveness(v,company,mid));
  requireValue(items.every((v,i) => i === 0 || v.sequence < items[i-1].sequence));
  return {items, page, has_more:value['has_more']};
}
