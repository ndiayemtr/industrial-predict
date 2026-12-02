import { provideHttpClient, HttpErrorResponse } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { Subject } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { P101AnalysisResponse } from '../../models/p101-analysis.model';
import { r102Fixture } from '../../models/r102-recommendation.fixture';
import { P101AnalysisComponent } from './p101-analysis.component';

const equipment = { companyId: 7, siteId: 9, id: 12, label: 'Pompe' };
const sensor = { id: 20, equipment_id: 12, sensor_type: 'temperature', unit: '°C', name: 'Thermique', code: 'T1' };
const measurement = { id: 30, sensor_id: 20, value: 70, timestamp: '2026-11-27T12:00:00.123456Z', quality: 'good' as const };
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
    c.target.setValue(30); f.detectChanges();
  }
  it('renders R102 actions, limits, provenance and evidence in the real panel', () => {
    ready(); c.submit();
    response.next({ ...computed, synthetic: true, recommendation: r102Fixture }); f.detectChanges();
    const panel = root().querySelector('.recommendation')!;
    expect(panel.textContent).toContain('Vérifier la mesure');
    expect(panel.textContent).toContain('Confirmer la mesure');
    expect(panel.textContent).toContain('Aucun diagnostic de panne');
    expect(panel.textContent).toContain('données synthétiques de recette');
    expect(panel.textContent).toContain('cible #30');
    expect(panel.textContent).toContain('test-manifest');
    expect(panel.textContent).toContain('1.0.0');
  });
  it.each(['NO_ANOMALY', 'UNAVAILABLE'] as const)('shows %s without proposed actions', status => {
    ready(); c.submit(); response.next({ ...computed, recommendation: { ...r102Fixture, status, actions: [] } }); f.detectChanges();
    expect(root().querySelector('.recommendation ol')).toBeNull();
    expect(root().querySelector('.recommendation')!.textContent).toContain(status === 'NO_ANOMALY' ? 'Aucune action thermique' : 'Données insuffisantes');
  });
  it('clears R102 when the selection changes and shows no advice on error', () => {
    ready(); c.submit(); response.next({ ...computed, recommendation: r102Fixture }); f.detectChanges();
    c.target.setValue(null); f.detectChanges();
    expect(root().querySelector('.recommendation')).toBeNull();
    c.target.setValue(30); response = new Subject(); analyze.mockReturnValue(response); c.submit();
    response.error(new HttpErrorResponse({ status: 503 })); f.detectChanges();
    expect(root().querySelector('.recommendation')).toBeNull();
    expect(root().textContent).toContain('HTTP 503');
  });
  it('selects only thermal sensors, retaining existing measurements and microseconds', () => {
    sensors([sensor, { ...sensor, id: 21, sensor_type: 'vibration' }]);
    expect(c.sensors().map(s => s.id)).toEqual([20]);
    c.sensor.setValue(20);
    http.expectOne(r => r.url === '/api/v1/measurements').flush({ items: [{ ...measurement, quality: 'bad' }], total: 1, page: 1, page_size: 50, pages: 1 });
    c.target.setValue(30); c.submit();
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
  it('labels a synthetic recipe without claiming physical acquisition', () => {
    ready(); c.submit(); response.next({ ...computed, synthetic: true }); response.complete(); f.detectChanges();
    expect(root().textContent).toContain('Données synthétiques de recette');
    expect(root().textContent).toContain('ne provient pas d’une acquisition physique');
    expect(root().textContent).toContain('n’est pas une probabilité de panne future');
  });
  it('announces loading and connects every visible field to its label', () => {
    expect(root().querySelector('section')?.getAttribute('aria-busy')).toBe('true');
    expect(root().querySelector('[role="status"]')?.textContent).toContain('Chargement');
    ready(); c.submit(); f.detectChanges();
    expect(root().querySelector('section')?.getAttribute('aria-busy')).toBe('true');
    expect(root().querySelector('[role="status"]')?.textContent).toContain('Analyse statistique');
    for (const label of root().querySelectorAll<HTMLLabelElement>('label[for]')) {
      expect(root().querySelector('#'+label.htmlFor)).not.toBeNull();
    }
    response.next(computed); response.complete(); f.detectChanges();
    expect(root().querySelector('section')?.getAttribute('aria-busy')).toBe('false');
    expect(root().querySelector('.analysis-result')?.getAttribute('data-outcome')).toBe('COMPUTED');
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
  it.each([
    { date: '2026-02-30' }, { date: '' }, { time: '' }, { time: '25:00' },
    { time: '12:60' }, { time: '12:00+01:00' }, { fraction: '1234567' },
  ])('rejects invalid date/time %j without a request', cutoff => {
    ready(); c.cutoff.patchValue(cutoff); c.submit(); expect(analyze).not.toHaveBeenCalled();
    expect(c.message()).toContain('UTC'); expect(c.cutoffUtc()).toBe('');
  });
  it('prefills the date and UTC time from the target, preserving microseconds', () => {
    ready();
    expect(c.cutoff.getRawValue()).toEqual({date:'2026-11-27',time:'12:00:00',fraction:'123456'});
    expect(c.cutoffUtc()).toBe(measurement.timestamp);
    expect(root().querySelector<HTMLInputElement>('#p101-cutoff-date')!.type).toBe('date');
    expect(root().querySelector<HTMLInputElement>('#p101-cutoff-time')!.type).toBe('time');
  });
  it.each([
    ['2026-01-01T00:15:42.000001+01:00','2025-12-31','23:15:42','000001','2025-12-31T23:15:42.000001Z'],
    ['2025-12-31T23:15:00-02:00','2026-01-01','01:15:00','','2026-01-01T01:15:00Z'],
  ])('normalizes the target offset to UTC without rounding: %s', (stamp,date,time,fraction,expected) => {
    sensors(); c.sensor.setValue(20);
    http.expectOne(r => r.url === '/api/v1/measurements').flush({items:[{...measurement,timestamp:stamp}],total:1,page:1,page_size:50,pages:1});
    c.target.setValue(30); f.detectChanges();
    expect(c.cutoff.getRawValue()).toEqual({date,time,fraction}); expect(c.cutoffUtc()).toBe(expected);
    c.submit(); expect(analyze.mock.calls[0][1].cutoff_utc).toBe(expected);
  });
  it('serializes calendar and manual UTC time input and preserves the user choice for another target', () => {
    ready();
    const date=root().querySelector<HTMLInputElement>('#p101-cutoff-date')!;
    const time=root().querySelector<HTMLInputElement>('#p101-cutoff-time')!;
    date.value='2026-11-29'; date.dispatchEvent(new Event('input',{bubbles:true}));
    time.value='14:05'; time.dispatchEvent(new Event('input',{bubbles:true})); f.detectChanges();
    c.measurements.update(rows=>[...rows,{...measurement,id:31,timestamp:'2026-11-28T08:00:00Z'}]);
    c.target.setValue(31); f.detectChanges();
    expect(c.cutoffUtc()).toBe('2026-11-29T14:05:00.123456Z');
    c.submit(); expect(analyze.mock.calls[0][1].cutoff_utc).toBe('2026-11-29T14:05:00.123456Z');
  });
  it('updates an untouched suggestion on target change without moving keyboard focus', () => {
    ready();
    const date=root().querySelector<HTMLInputElement>('#p101-cutoff-date')!; date.focus();
    c.measurements.update(rows=>[...rows,{...measurement,id:31,timestamp:'2026-11-28T08:00:00Z'}]);
    c.target.setValue(31); f.detectChanges();
    expect(c.cutoffUtc()).toBe('2026-11-28T08:00:00Z'); expect(document.activeElement).toBe(date);
  });
  it('keeps an explicitly cleared calendar empty when a new target is selected', () => {
    ready();
    const date=root().querySelector<HTMLInputElement>('#p101-cutoff-date')!;
    date.value=''; date.dispatchEvent(new Event('input',{bubbles:true}));
    c.measurements.update(rows=>[...rows,{...measurement,id:31,timestamp:'2026-11-28T08:00:00Z'}]);
    c.target.setValue(31); f.detectChanges();
    expect(c.cutoff.controls.date.value).toBe(''); expect(c.cutoffUtc()).toBe('');
    expect(date.getAttribute('aria-invalid')).toBe('true');
    expect(root().querySelector<HTMLButtonElement>('button[type="submit"]')!.disabled).toBe(true);
  });
  it('does not invent a date for a target without a valid timestamp', () => {
    ready(); c.target.setValue(null);
    c.measurements.set([{...measurement,timestamp:'2026-02-30T08:00:00Z'}]);
    c.target.setValue(30); f.detectChanges();
    expect(c.cutoffUtc()).toBe(''); expect(c.cutoffError()).toContain('invalide');
    expect(root().querySelector<HTMLButtonElement>('button[type="submit"]')!.disabled).toBe(true);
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
