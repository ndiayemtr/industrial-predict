import { measurementInstant } from '../measurements/utils/measurement-time';

export interface AlertRecord {
  id: number; company_id: number; site_id: number; site_name: string; equipment_id: number;
  equipment_name: string; equipment_code: string; sensor_id: number; sensor_name: string; unit: string;
  measured_at: string; observed_value: number; detected_at: string; severity: string | null;
  source_kind: 'P101' | 'R102'; source_id: number; witness_count: number; status: 'NEW' | 'ACKNOWLEDGED';
  acknowledged_at: string | null; acknowledged_by: number | null; acknowledged_by_label: string | null;
}
export interface AlertIndicators { total: number; new: number; acknowledged: number; critical_new: number | null }
export interface AlertPage {
  items: AlertRecord[]; indicators: AlertIndicators; total: number; page: number; page_size: number; pages: number;
  sites: { id: number; name: string }[]; equipments: { id: number; name: string; site_id: number }[]; severities: string[];
}
export interface AlertDetail extends AlertRecord {
  witnesses: { source: 'P101' | 'R102'; id: number; recorded_at: string; evidence: Record<string, unknown> }[];
  witness_limit: number; acknowledgement_source: { source: string; id: number } | null;
}
export const alertReadPermissions = ['assets:read', 'measurements:read', 'predictions:read'];
export function severityLabel(value: string | null): string {
  return value === null ? 'Non renseignée' : ({ low: 'Basse', medium: 'Moyenne', high: 'Haute', critical: 'Critique' } as Record<string, string>)[value] ?? value;
}
const positive = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v > 0;
export function parseAlert(value: unknown, company: number, id?: number): AlertRecord {
  const a = value as AlertRecord;
  if (!a || a.company_id !== company || id !== undefined && a.id !== id
    || ![a.id, a.company_id, a.site_id, a.equipment_id, a.sensor_id, a.source_id, a.witness_count].every(positive)
    || !['NEW', 'ACKNOWLEDGED'].includes(a.status) || !['P101', 'R102'].includes(a.source_kind)
    || !Number.isFinite(a.observed_value) || a.severity !== null && typeof a.severity !== 'string'
    || ![a.site_name, a.equipment_name, a.equipment_code, a.sensor_name, a.unit].every(v => typeof v === 'string')
    || a.acknowledged_by_label !== null && typeof a.acknowledged_by_label !== 'string') throw new TypeError('Contrat alerte invalide');
  measurementInstant(a.measured_at); measurementInstant(a.detected_at);
  if (a.status === 'NEW') {
    if (a.acknowledged_at !== null || a.acknowledged_by !== null || a.acknowledged_by_label !== null) throw new TypeError('État incohérent');
  } else {
    if (!positive(a.acknowledged_by) || typeof a.acknowledged_at !== 'string') throw new TypeError('Acquittement incomplet');
    measurementInstant(a.acknowledged_at);
  }
  return a;
}
export function parseIndicators(value: unknown): AlertIndicators {
  const a = value as AlertIndicators;
  const count = (n: unknown) => typeof n === 'number' && Number.isSafeInteger(n) && n >= 0;
  if (!a || ![a.total, a.new, a.acknowledged].every(count) || a.new + a.acknowledged !== a.total
    || a.critical_new !== null && (!count(a.critical_new) || a.critical_new > a.new)) throw new TypeError('Indicateurs invalides');
  return a;
}
export function parseDetail(value: unknown, company: number, id: number): AlertDetail {
  const a = parseAlert(value, company, id) as AlertDetail;
  if (!Array.isArray(a.witnesses) || !positive(a.witness_limit) || a.witnesses.length > a.witness_limit
    || a.witnesses.length > a.witness_count) throw new TypeError('Preuves invalides');
  for (const w of a.witnesses) {
    if (!['P101', 'R102'].includes(w.source) || !positive(w.id) || !w.evidence || typeof w.evidence !== 'object' || Array.isArray(w.evidence)) throw new TypeError('Preuve invalide');
    measurementInstant(w.recorded_at);
  }
  if (a.status === 'ACKNOWLEDGED' && (!a.acknowledgement_source || !['P101', 'R102'].includes(a.acknowledgement_source.source) || !positive(a.acknowledgement_source.id))) throw new TypeError('Source acquittement invalide');
  return a;
}
