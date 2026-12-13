import { authJsonRecord } from '../auth/professional-auth.model';
import { AlertDetail } from './alerts.model';

export function proofCount(n: number) { return `${n} ${n === 1 ? 'preuve enregistrée' : 'preuves enregistrées'}`; }
const number = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 });
export const formatAlertNumber = (value: unknown) => typeof value === 'number' && Number.isFinite(value) ? number.format(value) : 'Non disponible';
const fields = [
  ['mean', 'Moyenne de référence'], ['sample_std', 'Écart-type de l’échantillon'],
  ['absolute_deviation', 'Écart absolu observé'], ['threshold', 'Seuil statistique de détection'],
] as const;
type Witness = AlertDetail['witnesses'][number];
function source(evidence: Record<string, unknown>) {
  const recommendation = evidence['recommendation'];
  const nested = authJsonRecord(recommendation) && recommendation['evidence'];
  const details = authJsonRecord(nested) && nested['p101_details'];
  return authJsonRecord(details) ? details : evidence;
}
function sourceUnit(a: AlertDetail, w: Witness): string | null {
  const data = source(w.evidence), target = data['target'], asset = data['asset'];
  if (!authJsonRecord(target) || target['measurement_id'] !== a.id
    || (asset != null && (!authJsonRecord(asset) || asset['company_id'] !== a.company_id
      || asset['equipment_id'] !== a.equipment_id || asset['sensor_id'] !== a.sensor_id))) return null;
  const unit = target['unit'];
  return typeof unit === 'string' && unit.trim() && unit.length <= 30 && !/[\x00-\x1f\x7f]/.test(unit) ? unit : null;
}
function statistics(w: Witness): Record<string, unknown> {
  const stats = w.evidence['statistics'];
  return authJsonRecord(stats) ? stats : {};
}
export function alertProofFacts(a: AlertDetail, w: Witness) {
  const stats = statistics(w), unit = sourceUnit(a, w);
  return fields.map(([key, label]) => {
    const value = formatAlertNumber(stats[key]);
    return { label, value: value === 'Non disponible' ? value : `${value} ${unit ?? '(unité non disponible)'}` };
  });
}
// Never average witnesses or mix fields from different snapshots, even if rounding would hide a divergence.
export function alertSummary(a: AlertDetail) {
  const signatures = a.witnesses.map(w => JSON.stringify([sourceUnit(a, w), ...fields.map(([key]) => statistics(w)[key] ?? null)]));
  const divergent = new Set(signatures).size > 1;
  const representative = a.witnesses.find(w => w.source === a.source_kind && w.id === a.source_id);
  return { divergent, reference: representative ? `${representative.source} #${representative.id}` : null,
    facts: !divergent && representative ? alertProofFacts(a, representative).filter(f => f.label !== 'Écart-type de l’échantillon') : [] };
}
