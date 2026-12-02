import { parseP101Response, validateP101Request } from './p101-analysis.model';

const request = { company_id: 7, site_id: 9, sensor_id: 20, target_measurement_id: 30, cutoff_utc: '2026-11-27T12:00:00.123456Z' };
const computed = { equipment_id: 12, target_measurement_id: 30, protocol_version: 'p101-dev-stat-v1',
  persisted: false, synthetic: false, provenance_source: 'test double', status: 'COMPUTED', score: 1, is_alert: true,
  reference_ids: [1,2,3,4,5,6,7,8,9,10], statistics: { mean: 65, sample_std: 1, absolute_deviation: 5, threshold: 3 } };

describe('P101 HTTP contract', () => {
  it('accepts the non-persisting HTTP contract', () => {
    expect(() => validateP101Request(12, request)).not.toThrow();
    expect(parseP101Response(computed, 12, 30)).toEqual(computed);
  });
  it.each([{ user_id: 17 }, { synthetic: false }, { provenance_source: 'client' }])('rejects client authority %j', extra => {
    expect(() => validateP101Request(12, { ...request, ...extra })).toThrow();
  });
  it('preserves explicitly synthetic recipe provenance', () => {
    expect(parseP101Response({ ...computed, synthetic: true }, 12, 30).synthetic).toBe(true);
  });
  it.each([{ equipment_id: 99 }, { target_measurement_id: 99 }, { persisted: true }, { synthetic: 'true' },
    { status: 'UNKNOWN' }, { score: 0.85 }, { is_alert: false }, { protocol_version: 'unknown' },
    { reference_ids: [1,2] }, { statistics: { mean: Infinity } }])('rejects incoherent or persisted responses %j', changes => {
    expect(() => parseP101Response({ ...computed, ...changes }, 12, 30)).toThrow();
  });
});
