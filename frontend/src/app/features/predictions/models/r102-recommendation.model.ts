import { authExactKeys, authJsonRecord } from '../../auth/professional-auth.model';

export interface MaintenanceRecommendation {
  readonly rule_id: 'R102-THERMAL-P101';
  readonly rule_version: '1.0.0';
  readonly status: 'RECOMMENDED' | 'NO_ANOMALY' | 'UNAVAILABLE';
  readonly reason: string;
  readonly title: string;
  readonly explanation: string;
  readonly priority: null;
  readonly actions: readonly { title: string; justification: string }[];
  readonly limits: readonly string[];
  readonly evidence: Readonly<Record<string, unknown>>;
  readonly provenance: Readonly<Record<string, unknown>>;
}

/** Reject mismatched evidence instead of showing an advisory for another result. */
export function validateRecommendation(value: unknown, parent: Record<string, unknown>): void {
  const text = (v: unknown): v is string => typeof v === 'string' && !!v.trim();
  if (!authJsonRecord(value) || !authExactKeys(value, ['rule_id', 'rule_version', 'status', 'reason', 'title', 'explanation', 'priority', 'actions', 'limits', 'evidence', 'provenance'])
    || value['rule_id'] !== 'R102-THERMAL-P101' || value['rule_version'] !== '1.0.0'
    || !['RECOMMENDED', 'NO_ANOMALY', 'UNAVAILABLE'].includes(value['status'] as string)
    || ![value['title'], value['explanation'], value['reason']].every(text) || value['priority'] !== null
    || !Array.isArray(value['limits']) || !value['limits'].length || !value['limits'].every(text)
    || !Array.isArray(value['actions']) || !value['actions'].every(a => authJsonRecord(a)
      && authExactKeys(a, ['title', 'justification']) && text(a['title']) && text(a['justification']))
    || !authJsonRecord(value['evidence']) || !authJsonRecord(value['provenance'])) throw new TypeError('Recommandation R102 invalide.');
  const evidence = value['evidence'], provenance = value['provenance'];
  if (Object.hasOwn(evidence,'business_sha256') && (typeof evidence['business_sha256'] !== 'string'
    || !/^[a-f0-9]{64}$/.test(evidence['business_sha256']))) throw new TypeError('Empreinte métier R102 invalide.');
  if (value['status'] === 'UNAVAILABLE') {
    if (value['actions'].length || Object.keys(evidence).length) throw new TypeError('Recommandation indisponible incohérente.');
    return;
  }
  const recommended = value['status'] === 'RECOMMENDED';
  if (parent['status'] !== 'COMPUTED' || parent['is_alert'] !== recommended
    || value['reason'] !== (recommended ? 'P101_THERMAL_ALERT' : 'P101_NO_ALERT')
    || (recommended ? !value['actions'].length : !!value['actions'].length)
    || provenance['source_id'] !== parent['provenance_source'] || provenance['synthetic'] !== parent['synthetic']
    || !text(provenance['declaration_ref']) || !Array.isArray(provenance['evidence']) || !provenance['evidence'].length
    || evidence['equipment_id'] !== parent['equipment_id'] || evidence['target_measurement_id'] !== parent['target_measurement_id']
    || evidence['protocol_version'] !== parent['protocol_version']
    || !Number.isSafeInteger(evidence['sensor_id']) || (evidence['sensor_id'] as number) <= 0
    || !Array.isArray(evidence['reference_ids']) || !Array.isArray(parent['reference_ids'])
    || evidence['reference_ids'].join(',') !== parent['reference_ids'].join(',')
    || !authJsonRecord(evidence['statistics']) || !authJsonRecord(parent['statistics'])
    || !authExactKeys(evidence['statistics'], Object.keys(parent['statistics']))
    || Object.keys(parent['statistics']).some(k => (evidence['statistics'] as Record<string, unknown>)[k] !== (parent['statistics'] as Record<string, unknown>)[k])
    || !['input_sha256', 'details_sha256'].every(k => typeof evidence[k] === 'string' && /^[a-f0-9]{64}$/.test(evidence[k] as string))) {
    throw new TypeError('Recommandation R102 incohérente avec P101.');
  }
}
