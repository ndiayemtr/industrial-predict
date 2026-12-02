import { measurementInstant } from '../../measurements/utils/measurement-time';
import { authExactKeys, authJsonRecord } from '../../auth/professional-auth.model';
import { MaintenanceRecommendation, validateRecommendation } from './r102-recommendation.model';

export interface P101AnalysisRequest {
  readonly company_id: number;
  readonly site_id: number;
  readonly sensor_id: number;
  readonly target_measurement_id: number;
  readonly cutoff_utc: string;
}
interface AnalysisBase {
  readonly recommendation?: MaintenanceRecommendation | null;
  readonly equipment_id: number;
  readonly target_measurement_id: number;
  readonly protocol_version: string;
  readonly persisted: false;
  readonly provenance_source: string;
  readonly synthetic: boolean;
}
export type P101AnalysisResponse = AnalysisBase & (
  | { readonly status: 'COMPUTED'; readonly score: 0 | 1; readonly is_alert: boolean;
      readonly reference_ids: readonly number[]; readonly statistics: Readonly<{
        mean: number; sample_std: number; absolute_deviation: number; threshold: number;
      }> }
  | { readonly status: 'ABSTAINED'; readonly reason: string; readonly reference_count: number }
  | { readonly status: 'REJECTED'; readonly reason: string; readonly field: string }
);
function id(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value > 0 && value <= 2147483647;
}
export function validateP101Request(equipmentId: number, value: P101AnalysisRequest): void {
  if (!id(equipmentId) || !authJsonRecord(value)
    || !authExactKeys(value, ['company_id', 'site_id', 'sensor_id', 'target_measurement_id', 'cutoff_utc'])
    || ![value.company_id, value.site_id, value.sensor_id, value.target_measurement_id].every(id)
    || typeof value.cutoff_utc !== 'string' || !/(?:Z|\+00:00)$/.test(value.cutoff_utc)) {
    throw new TypeError('Sélection ou cutoff UTC invalide.');
  }
  measurementInstant(value.cutoff_utc);
}
export function parseP101Response(value: unknown, equipmentId: number, targetId: number): P101AnalysisResponse {
  const base = ['equipment_id', 'target_measurement_id', 'protocol_version', 'persisted', 'provenance_source', 'synthetic', 'status'];
  if (authJsonRecord(value) && Object.hasOwn(value, 'recommendation')) base.push('recommendation');
  const text = (v: unknown) => typeof v === 'string' && v.trim().length > 0;
  const finite = (v: unknown) => typeof v === 'number' && Number.isFinite(v);
  if (!authJsonRecord(value) || value['equipment_id'] !== equipmentId || value['target_measurement_id'] !== targetId
    || value['persisted'] !== false || typeof value['synthetic'] !== 'boolean'
    || value['protocol_version'] !== 'p101-dev-stat-v1' || !text(value['provenance_source'])) throw new TypeError('Réponse P101 incohérente.');
  if (value['status'] === 'COMPUTED') {
    const statistics = value['statistics'], refs = value['reference_ids'];
    if (!authExactKeys(value, [...base, 'score', 'is_alert', 'reference_ids', 'statistics'])
      || ![0, 1].includes(value['score'] as number) || typeof value['score'] !== 'number'
      || value['is_alert'] !== (value['score'] === 1)
      || !Array.isArray(refs) || refs.length !== 10 || !refs.every(id)
      || new Set(refs).size !== 10 || refs.includes(targetId)
      || !authJsonRecord(statistics) || !authExactKeys(statistics, ['mean', 'sample_std', 'absolute_deviation', 'threshold'])
      || !Object.values(statistics).every(finite) || (statistics['sample_std'] as number) <= 0
      || (statistics['threshold'] as number) <= 0 || (statistics['absolute_deviation'] as number) < 0) throw new TypeError('Résultat P101 invalide.');
  } else if (value['status'] === 'ABSTAINED') {
    if (!authExactKeys(value, [...base, 'reason', 'reference_count']) || !text(value['reason'])
      || !Number.isSafeInteger(value['reference_count']) || (value['reference_count'] as number) < 0) throw new TypeError('Abstention P101 invalide.');
  } else if (value['status'] === 'REJECTED') {
    if (!authExactKeys(value, [...base, 'reason', 'field']) || !text(value['reason']) || !text(value['field'])) throw new TypeError('Rejet P101 invalide.');
  } else throw new TypeError('Statut P101 inconnu.');
  if (value['recommendation'] != null) validateRecommendation(value['recommendation'], value);
  return value as unknown as P101AnalysisResponse;
}
