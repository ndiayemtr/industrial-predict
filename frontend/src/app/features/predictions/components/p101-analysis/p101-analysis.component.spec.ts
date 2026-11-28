import { provideHttpClient, HttpErrorResponse } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { Subject } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { P101AnalysisResponse } from '../../models/p101-analysis.model';
import { P101AnalysisComponent } from './p101-analysis.component';

const equipment = { companyId: 7, siteId: 9, id: 12, label: 'Pompe' };
const sensor = { id: 20, equipment_id: 12, sensor_type: 'temperature', unit: '°C', name: 'Thermique', code: 'T1' };
const measurement = { id: 30, sensor_id: 20, value: 70, timestamp: '2026-11-27T12:00:00.123456Z', quality: 'good' };
const base = { equipment_id: 12, target_measurement_id: 30, protocol_version: 'p101-dev-stat-v1',
  persisted: false as const, synthetic: false as const, provenance_source: 'HTTP test double' };
const computed: P101AnalysisResponse = { ...base, status: 'COMPUTED', score: 1, is_alert: true,
  reference_ids: [1,2,3,4,5,6,7,8,9,10], statistics: { mean: 65, sample_std: 1, absolute_deviation: 5, threshold: 3 } };

describe('P101 analysis panel — simulated responses only', () => {
  let f: ComponentFixture<P101AnalysisComponent>, c: P101AnalysisComponent, http: HttpTestingController;
  let response: Subject<P101AnalysisResponse>;
  const authorized = signal(true), state = signal({ status: 'authenticated' });
  const analyze = vi.fn();
  const root = () => f.nativeElement as HTMLElement;
  beforeEach(() => {
    authorized.set(true); state.set({ status: 'authenticated' }); response = new Subject();
    analyze.mockReset().mockReturnValue(response);
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(),
      { provide: ProfessionalAuthService, useValue: { state, canAnalyzeP101: (company: number) => authorized() && company === 7, analyzeP101: analyze } },
    ] });
    http = TestBed.inject(HttpTestingController);
    f = TestBed.createComponent(P101AnalysisComponent); c = f.componentInstance;
    f.componentRef.setInput('equipment', equipment); f.detectChanges();
  });
  afterEach(() => { f.destroy(); http.verify(); });
  function sensors(items = [sensor], pages = 1) {
    const request = http.expectOne(r => r.url === '/api/v1/sensors');
    expect(request.request.params.get('equipment_id')).toBe('12');
    request.flush({ items, page: 1, page_size: 50, total: items.length, pages }); f.detectChanges();
  }
  function ready() {
    sensors(); c.sensor.setValue(20);
    const request = http.expectOne(r => r.url === '/api/v1/measurements');
    expect(request.request.params.get('sensor_id')).toBe('20');
    expect(request.request.params.has('quality')).toBe(false);
    request.flush({ items: [measurement], total: 1, page: 1, page_size: 50, pages: 1 });
    c.target.setValue(30); c.cutoff.setValue('2026-11-27T12:00:00.123456Z'); f.detectChanges();
  }
  it('selects only thermal sensors, retaining existing measurements and microseconds', () => {
    sensors([sensor, { ...sensor, id: 21, sensor_type: 'vibration' }]);
    expect(c.sensors().map(s => s.id)).toEqual([20]);
    c.sensor.setValue(20);
    http.expectOne(r => r.url === '/api/v1/measurements').flush({ items: [{ ...measurement, quality: 'bad' }], total: 1, page: 1, page_size: 50, pages: 1 });
    c.target.setValue(30); c.cutoff.setValue('2026-11-27T12:00:00.123456Z'); c.submit();
    expect(analyze).toHaveBeenCalledExactlyOnceWith(12, { company_id: 7, site_id: 9, sensor_id: 20,
      target_measurement_id: 30, cutoff_utc: '2026-11-27T12:00:00.123456Z' });
  });
  it.each([
    [computed, 'Anomalie thermique détectée'],
    [{ ...computed, score: 0, is_alert: false }, 'Aucune anomalie thermique détectée'],
    [{ ...base, status: 'ABSTAINED', reason: 'INSUFFICIENT_HISTORY', reference_count: 2 }, 'Analyse non calculée'],
    [{ ...base, status: 'REJECTED', reason: 'INVALID_INPUT', field: 'target' }, 'Entrée rejetée'],
  ])('renders the business outcome and never writes history: %j', (outcome, text) => {
    ready(); c.submit(); c.submit(); expect(analyze).toHaveBeenCalledTimes(1);
    response.next(outcome as P101AnalysisResponse); response.complete(); f.detectChanges();
    expect(root().textContent).toContain(text); expect(root().textContent).toContain('Résultat non enregistré');
    expect(root().textContent).toContain('n’est pas une probabilité de panne future');
    http.expectNone(() => true);
  });
  it.each([401, 403, 422, 503])('shows HTTP %s independently from business outcomes', status => {
    ready(); c.submit(); response.error(new HttpErrorResponse({ status })); f.detectChanges();
    expect(root().querySelector('[role="alert"]')?.textContent).toContain('HTTP ' + status);
    expect(c.result()).toBeNull(); expect(c.running()).toBe(false);
  });
  it('retains the 401 explanation when the real auth service expires the session', () => {
    ready(); c.submit(); response.error(new HttpErrorResponse({ status: 401 }));
    authorized.set(false); state.set({ status: 'expired' }); f.detectChanges();
    expect(root().querySelector('[role="alert"]')?.textContent).toContain('HTTP 401');
    expect(c.measurements()).toEqual([]); expect(c.result()).toBeNull();
  });
  it('rejects foreign equipment sensors before allowing measurement selection', () => {
    sensors([{ ...sensor, equipment_id: 999 }]);
    expect(c.sensors()).toEqual([]); expect(c.message()).toContain('invalide');
    c.sensor.setValue(20); http.expectNone(() => true);
  });
  it.each(['2026-11-27T12:00:00', '2026-11-27T12:00:00+01:00', '2026-02-30T12:00:00Z'])('rejects invalid UTC cutoff %s without a request', cutoff => {
    ready(); c.cutoff.setValue(cutoff); c.submit(); expect(analyze).not.toHaveBeenCalled();
    expect(c.message()).toContain('cutoff');
  });
  it('rejects a target outside the loaded sensor measurements', () => {
    ready(); c.target.setValue(999); c.submit(); expect(analyze).not.toHaveBeenCalled();
  });
  it('cancels an analysis when the target changes', () => {
    ready(); c.submit(); c.target.setValue(null); response.next(computed);
    expect(c.result()).toBeNull(); expect(c.running()).toBe(false);
  });
  it.each(['equipment', 'logout', 'company'])('discards late results after %s changes', change => {
    ready(); c.submit();
    if (change === 'equipment') f.componentRef.setInput('equipment', null);
    else { authorized.set(false); state.set({ status: change }); }
    f.detectChanges(); response.next(computed); f.detectChanges();
    expect(c.result()).toBeNull(); expect(c.measurements()).toEqual([]); expect(c.running()).toBe(false);
    expect(root().querySelector<HTMLFieldSetElement>('fieldset')!.disabled).toBe(true);
  });
  it('cancels old sensor measurement reads and rejects foreign catalogue rows', () => {
    sensors([sensor, { ...sensor, id: 21 }]); c.sensor.setValue(20);
    const pending = http.expectOne(r => r.url === '/api/v1/measurements');
    c.sensor.setValue(21); expect(pending.cancelled).toBe(true);
    http.expectOne(r => r.url === '/api/v1/measurements').flush({ items: [{ ...measurement, sensor_id: 20 }], total: 1, page: 1, page_size: 50, pages: 1 });
    expect(c.measurements()).toEqual([]); expect(c.message()).toContain('invalide');
  });
  it('loads later sensor and measurement pages explicitly', () => {
    sensors([], 2); c.loadSensors();
    const second = http.expectOne(r => r.url === '/api/v1/sensors' && r.params.get('page') === '2');
    second.flush({ items: [sensor], total: 51, page: 2, page_size: 50, pages: 2 });
    c.sensor.setValue(20);
    http.expectOne(r => r.url === '/api/v1/measurements').flush({ items: [], total: 51, page: 1, page_size: 50, pages: 2 });
    c.loadMeasurements();
    http.expectOne(r => r.url === '/api/v1/measurements' && r.params.get('page') === '2')
      .flush({ items: [measurement], total: 51, page: 2, page_size: 50, pages: 2 });
    expect(c.measurements().map(m => m.id)).toEqual([30]);
  });
});
