import { parseP101Response, validateP101Request } from './p101-analysis.model';
import { r102Fixture } from './r102-recommendation.fixture';
import { fastapiRecipeResponse } from './p101-r102-fastapi.fixture';

const request = { company_id: 7, site_id: 9, sensor_id: 20, target_measurement_id: 30, cutoff_utc: '2026-11-27T12:00:00.123456Z' };
const computed = { equipment_id: 12, target_measurement_id: 30, protocol_version: 'p101-dev-stat-v1',
  persisted: false, synthetic: false, provenance_source: 'test double', status: 'COMPUTED', score: 1, is_alert: true,
  reference_ids: [1,2,3,4,5,6,7,8,9,10], statistics: { mean: 65, sample_std: 1, absolute_deviation: 5, threshold: 3 } };

describe('P101 HTTP contract', () => {
  it('accepts the complete serialized FastAPI recipe with legitimate nulls', () => {
    const result = parseP101Response(fastapiRecipeResponse, 4, 29);
    expect(result).toEqual(fastapiRecipeResponse);
    expect(result.status).toBe('COMPUTED');
    if (result.status !== 'COMPUTED') throw new Error('Expected the computed recipe');
    expect(result.score).toBe(1);
    expect(result.recommendation?.priority).toBeNull();
    expect(result.recommendation?.provenance['code_revision']).toBeNull();
    expect(result.recommendation?.provenance['synthetic']).toBe(true);
    expect(result.recommendation?.actions).toHaveLength(3);
    expect(result.recommendation?.limits).toHaveLength(5);
    expect(result.recommendation?.evidence['reference_ids']).toEqual([19,20,21,22,23,24,25,26,27,28]);
  });
  it.each([
    { equipment_id: 999 }, { target_measurement_id: 999 }, { synthetic: false },
    { statistics: { ...fastapiRecipeResponse.statistics, mean: 99 } },
  ])('still rejects a mismatched FastAPI recipe %j', changes => {
    expect(() => parseP101Response({ ...fastapiRecipeResponse, ...changes }, 4, 29)).toThrow();
  });
  it('requires an explicit null priority and rejects a missing field', () => {
    const { priority, ...missingPriority } = fastapiRecipeResponse.recommendation;
    expect(priority).toBeNull();
    expect(() => parseP101Response({ ...fastapiRecipeResponse, recommendation: missingPriority }, 4, 29)).toThrow();
  });
  it('accepts R102 with matching P101 evidence and synthetic provenance', () => {
    const body = { ...computed, synthetic: true, recommendation: r102Fixture };
    expect(parseP101Response(body, 12, 30).recommendation).toEqual(r102Fixture);
  });
  it.each([
    { status: 'NO_ANOMALY' }, { rule_version: 'unknown' }, { priority: 'urgent' }, { actions: [] },
    { provenance: { ...r102Fixture.provenance, synthetic: false } },
    { evidence: { ...r102Fixture.evidence, target_measurement_id: 99 } },
    { evidence: { ...r102Fixture.evidence, reference_ids: [99] } },
    { evidence: { ...r102Fixture.evidence, statistics: { mean: 99 } } },
  ])('rejects misleading R102 %j', changes => {
    expect(() => parseP101Response({ ...computed, synthetic: true,
      recommendation: { ...r102Fixture, ...changes } }, 12, 30)).toThrow();
  });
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
