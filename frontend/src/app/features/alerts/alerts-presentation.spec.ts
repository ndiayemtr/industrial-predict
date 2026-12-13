import { formatUtcDateTime } from '../../shared/utils/datetime-display';
import { AlertDetail } from './alerts.model';
import { alertProofFacts, alertSummary, formatAlertNumber, proofCount } from './alerts-presentation';

const stats = { mean: 40, sample_std: 1.4907119849998598, absolute_deviation: 25, threshold: 4.47213595499958 };
const witness = { source: 'R102' as const, id: 4, recorded_at: '2026-12-07T14:15:42.215006Z', evidence: {
  statistics: stats, unknown: { retained: true }, recommendation: { evidence: { p101_details: {
    target: { measurement_id: 40, value: 65, unit: '°C' }, asset: { company_id: 2, equipment_id: 4, sensor_id: 5 },
  } } },
} };
const alert = { id: 40, company_id: 2, equipment_id: 4, sensor_id: 5, source_kind: 'R102', source_id: 4,
  witnesses: [witness], witness_count: 1 } as unknown as AlertDetail;

describe('AL-01 business presentation without changing source evidence', () => {
  it('formats UTC instants to seconds without rounding or altering the complete instant', () => {
    const raw = '2026-12-07T16:15:42.999999+02:00';
    expect(formatUtcDateTime(raw)).toBe('07/12/2026 à 14:15:42 UTC');
    expect(raw).toBe('2026-12-07T16:15:42.999999+02:00');
    expect(formatUtcDateTime('2026-02-30T00:00:00Z')).toBe('Non disponible');
  });
  it('uses singular/plural documentary proof terminology', () => {
    expect(proofCount(1)).toBe('1 preuve enregistrée'); expect(proofCount(6)).toBe('6 preuves enregistrées');
  });
  it('rounds only business quantities to at most two decimals, keeps zero and does not invent missing numbers', () => {
    expect(formatAlertNumber(4.47213595499958)).toBe('4,47'); expect(formatAlertNumber(0)).toBe('0');
    for (const n of [null, undefined, '40', Infinity, NaN]) expect(formatAlertNumber(n)).toBe('Non disponible');
  });
  it('presents coherent source statistics with their established unit and retains all original attributes', () => {
    const before = JSON.stringify(alert);
    expect(alertProofFacts(alert, witness).map(f => f.value)).toEqual(['40 °C', '1,49 °C', '25 °C', '4,47 °C']);
    const summary = alertSummary(alert);
    expect(summary.divergent).toBe(false); expect(summary.reference).toBe('R102 #4');
    expect(summary.facts.map(f => f.value)).toEqual(['40 °C', '25 °C', '4,47 °C']);
    expect(JSON.stringify(alert)).toBe(before);
  });
  it('does not guess the statistical unit from the live alert when a source has no coherent target', () => {
    const old = { ...witness, evidence: { statistics: stats } };
    expect(alertProofFacts(alert, old)[0].value).toBe('40 (unité non disponible)');
    const mismatch = { ...alert, id: 29 };
    expect(alertProofFacts(mismatch, witness)[0].value).toBe('40 (unité non disponible)');
  });
  it('does not combine partial or divergent witnesses, even when display rounding would hide divergence', () => {
    const different = { ...witness, id: 5, evidence: { ...witness.evidence, statistics: { ...stats, threshold: 4.472135955 } } };
    expect(alertSummary({ ...alert, witnesses: [witness, different] }).divergent).toBe(true);
    expect(alertSummary({ ...alert, witnesses: [witness, different] }).facts).toEqual([]);
    const partial = { ...witness, id: 6, evidence: { statistics: { mean: 40 } } };
    expect(alertSummary({ ...alert, witnesses: [witness, partial] }).facts).toEqual([]);
    expect(alertProofFacts(alert, partial)[3].value).toBe('Non disponible');
  });
  it('accepts consistent duplicate documentary sources without summing or averaging their values', () => {
    expect(alertSummary({ ...alert, witnesses: [witness, { ...witness, id: 5 }] }).facts[0].value).toBe('40 °C');
    expect(alertSummary({ ...alert, source_id: 99 }).facts).toEqual([]);
  });
});
