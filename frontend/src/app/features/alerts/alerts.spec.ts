import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { importProvidersFrom, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { provideRouter, Router, ActivatedRouteSnapshot, RouterStateSnapshot, UrlTree } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { NbThemeModule } from '@nebular/theme';
import { Subject } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { professionalWorkspaceGuard } from '../auth/professional-workspace.guard';
import { AlertsApiService } from './alerts-api.service';
import { AlertsListComponent } from './alerts-list.component';
import { AlertDetailComponent } from './alert-detail.component';
import { AlertDetail, AlertPage, parseAlert, parseDetail, severityLabel } from './alerts.model';
import { ALERT_ROUTES } from './alerts.routes';

const item: AlertDetail = { id: 40, company_id: 2, site_id: 3, site_name: 'Site énergétique', equipment_id: 4, equipment_name: 'G301', equipment_code: 'GEN', sensor_id: 5, sensor_name: 'Température', unit: '°C', measured_at: '2026-12-01T08:00:00.123456Z', observed_value: 65, detected_at: '2026-12-07T14:00:00Z', severity: null, source_kind: 'R102', source_id: 4, witness_count: 1, status: 'NEW', acknowledged_at: null, acknowledged_by: null, acknowledged_by_label: null, witnesses: [{ source: 'R102', id: 4, recorded_at: '2026-12-07T14:00:00Z', evidence: { synthetic: true, statistics: { mean: 40 }, recommendation: { explanation: 'Écart observé' } } }], witness_limit: 100, acknowledgement_source: null };
const indicators = { total: 21, new: 21, acknowledged: 0, critical_new: null };
const page: AlertPage = { items: [item], indicators, total: 21, page: 1, page_size: 20, pages: 2, sites: [{ id: 3, name: 'Site énergétique' }], equipments: [{ id: 4, name: 'G301', site_id: 3 }], severities: [] };
const ack: AlertDetail = { ...item, status: 'ACKNOWLEDGED', acknowledged_at: '2026-12-13T09:00:00Z', acknowledged_by: 1, acknowledged_by_label: 'Opérateur autorisé', acknowledgement_source: { source: 'R102', id: 4 } };

describe('AL-01 API and contracts', () => {
  let http: HttpTestingController;
  beforeEach(() => { TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(), { provide: ProfessionalAuthService, useValue: {} }] }); http = TestBed.inject(HttpTestingController); });
  afterEach(() => http.verify());
  it('sends GET filters and pagination without losing precision', () => {
    TestBed.inject(AlertsApiService).list(2, { page: '2', start_time: item.measured_at, status: 'NEW', sort: 'new_first' }).subscribe();
    const r = http.expectOne(q => q.url === '/api/v1/alerts');
    expect(r.request.method).toBe('GET'); expect(r.request.params.get('company_id')).toBe('2');
    expect(r.request.params.get('start_time')).toBe(item.measured_at); r.flush(page);
  });
  it('rejects a foreign response scope and inconsistent acknowledgement', () => {
    expect(() => parseAlert({ ...item, company_id: 8 }, 2)).toThrow();
    expect(() => parseAlert({ ...ack, acknowledged_at: null }, 2)).toThrow();
    expect(() => parseDetail({ ...ack, acknowledgement_source: null }, 2, 40)).toThrow();
    expect(parseDetail(ack, 2, 40).acknowledged_by).toBe(1);
  });
  it('never invents source severity or upgrades high into critical', () => {
    expect(severityLabel(null)).toBe('Non renseignée'); expect(severityLabel('high')).toBe('Haute'); expect(severityLabel('unknown-code')).toBe('unknown-code');
  });
  it('rejects a successful HTTP acknowledgement with NEW receipt', () => {
    const receipt = new Subject<unknown>();
    TestBed.inject(ProfessionalAuthService).acknowledgeAlert = vi.fn(() => receipt);
    let rejected = false;
    TestBed.inject(AlertsApiService).acknowledge(2, 40).subscribe({ error: () => rejected = true }); receipt.next(item);
    expect(rejected).toBe(true);
  });
});

describe('AL-01 Angular views (isolated HTTP fixtures)', () => {
  let http: HttpTestingController, harness: RouterTestingHarness, auth: any, receipt: Subject<unknown>;
  const root = () => harness.routeNativeElement!;
  const getList = () => http.expectOne(r => r.url === '/api/v1/alerts');
  async function settle() { harness.fixture.detectChanges(); TestBed.tick(); await harness.fixture.whenStable(); harness.fixture.detectChanges(); }
  async function open(path = '/alerts?company_id=2') { harness = await RouterTestingHarness.create(path); await settle(); }
  async function flushDetail(value = item) {
    http.expectOne('/api/v1/alerts/40?company_id=2').flush(value);
    http.expectNone(r => r.url === '/api/v1/alerts/indicators'); await settle();
  }
  beforeEach(() => {
    receipt = new Subject<unknown>();
    auth = { activeCompany: signal({ companyId: 2, displayName: null, permissions: ['assets:read', 'measurements:read', 'predictions:read', 'maintenance:write'] }), acknowledgeAlert: vi.fn(() => receipt) };
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(), provideNoopAnimations(), importProvidersFrom(NbThemeModule.forRoot({ name: 'default' })), provideRouter([{ path: 'alerts', children: ALERT_ROUTES }]), { provide: ProfessionalAuthService, useValue: auth }] });
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => { http.expectNone(r => r.method !== 'GET'); http.verify(); });
  it('renders loading, company fallback, four server KPIs and direct detail links', async () => {
    await open(); expect(root().textContent).toContain('Chargement'); getList().flush(page); await settle();
    expect(root().textContent).toContain('Entreprise nº2'); expect(root().querySelectorAll('app-dashboard-kpi-card')).toHaveLength(4);
    expect(root().textContent).toContain('Non renseignée'); expect(root().textContent).toContain('Nouvelle');
    expect(root().querySelector('tbody a')?.getAttribute('href')).toContain('/alerts/40?');
  });
  it('applies all server filters, pagination, reset and page size', async () => {
    await open(); getList().flush(page); await settle();
    const c = harness.routeDebugElement!.componentInstance as AlertsListComponent;
    c.filters = { search: 'G301', site_id: '3', equipment_id: '4', status: 'NEW', severity: 'UNAVAILABLE', sort: 'new_first', page_size: '10' }; c.apply(); await settle();
    const r = getList(); expect(r.request.params.get('page_size')).toBe('10'); expect(r.request.params.get('equipment_id')).toBe('4'); r.flush({ ...page, page_size: 10, pages: 3 }); await settle();
    c.page(2); await settle(); const next = getList(); expect(next.request.params.get('page')).toBe('2'); next.flush({ ...page, page: 2, page_size: 10, pages: 3 }); await settle();
    c.reset(); await settle(); const reset = getList(); expect(reset.request.params.has('search')).toBe(false); reset.flush(page); await settle();
  });
  it('uses native date/time controls and preserves precise URL offsets and the exclusive end verbatim', async () => {
    const start = '2026-12-07T16:15:42.123456+02:00', end = '2026-12-07T14:15:42.123457Z';
    await open('/alerts?company_id=2&start_time=' + encodeURIComponent(start) + '&end_time=' + encodeURIComponent(end));
    getList().flush(page); await settle();
    const c = harness.routeDebugElement!.componentInstance as AlertsListComponent;
    expect(c.start.getRawValue()).toEqual({ date: '2026-12-07', time: '14:15:42', fraction: '123456' });
    expect(root().querySelectorAll('input[type="date"]')).toHaveLength(2);
    expect(root().querySelectorAll('input[type="time"]')).toHaveLength(2);
    c.filters['search'] = 'G301'; c.apply(); await settle(); const r = getList();
    expect(r.request.params.get('start_time')).toBe(start); expect(r.request.params.get('end_time')).toBe(end); r.flush(page); await settle();
    c.reset(); await settle(); const reset = getList(); expect(reset.request.params.has('start_time')).toBe(false); expect(reset.request.params.has('end_time')).toBe(false); reset.flush(page); await settle();
    expect(c.start.controls.fraction.value).toBe('');
  });
  it('rejects incomplete, impossible and incoherent periods before navigation or HTTP', async () => {
    await open(); getList().flush(page); await settle();
    const c = harness.routeDebugElement!.componentInstance as AlertsListComponent;
    c.start.controls.date.setValue('2026-12-07'); c.apply(); await settle();
    expect(c.periodError()).toContain('invalide'); http.expectNone(r => r.url === '/api/v1/alerts');
    c.start.setValue({ date: '2026-02-30', time: '14:00:00', fraction: '' }); c.apply(); await settle(); expect(c.periodError()).toContain('invalide');
    c.start.setValue({ date: '2026-12-07', time: '14:00:00', fraction: '123457' });
    c.end.setValue({ date: '2026-12-07', time: '14:00:00', fraction: '123456' }); c.apply(); await settle(); expect(c.periodError()).toContain('strictement');
    c.end.controls.fraction.setValue('123458'); c.apply(); await settle(); const r = getList();
    expect(r.request.params.get('start_time')).toBe('2026-12-07T14:00:00.123457Z');
    expect(r.request.params.get('end_time')).toBe('2026-12-07T14:00:00.123458Z'); r.flush(page); await settle();
  });
  it('keeps an invalid temporal URL invalid until explicitly repaired or reset', async () => {
    await open('/alerts?company_id=2&start_time=invalid'); getList().flush({}, { status: 422, statusText: 'Invalid' }); await settle();
    const c = harness.routeDebugElement!.componentInstance as AlertsListComponent; c.apply(); await settle();
    expect(c.periodError()).toContain('invalide'); http.expectNone(r => r.url === '/api/v1/alerts');
    c.reset(); await settle(); getList().flush(page); await settle();
  });
  it('renders unavailable critical severity as a dash with an explanation, never zero', async () => {
    await open(); getList().flush(page); await settle();
    const critical = root().querySelectorAll('app-dashboard-kpi-card')[2];
    expect(critical.querySelector('.kpi-value')?.textContent?.trim()).toBe('—');
    expect(critical.textContent).toContain('ne peut pas être déterminée');
  });
  it('renders empty and read failures with retry', async () => {
    await open(); getList().flush({}, { status: 403, statusText: 'Forbidden' }); await settle(); expect(root().textContent).toContain('Accès refusé');
    (harness.routeDebugElement!.componentInstance as AlertsListComponent).retry(); await settle(); getList().flush({ ...page, items: [], total: 0, pages: 0, indicators: { total: 0, new: 0, acknowledged: 0, critical_new: null } }); await settle();
    expect(root().textContent).toContain('Aucune alerte dans ce périmètre');
  });
  it('shows evidence, provenance, source links and asks for explicit acknowledgement confirmation', async () => {
    await open('/alerts/40?company_id=2'); await flushDetail();
    expect(root().textContent).toContain('65 °C'); expect(root().textContent).toContain('Données synthétiques'); expect(root().textContent).toContain('Écart observé');
    expect([...root().querySelectorAll('a')].some(a => a.getAttribute('href')?.includes('r102_id=4'))).toBe(true);
    const c = harness.routeDebugElement!.componentInstance as AlertDetailComponent;
    c.acknowledge(); expect(auth.acknowledgeAlert).not.toHaveBeenCalled();
    c.confirmation.set(true); c.acknowledge(); c.acknowledge(); expect(auth.acknowledgeAlert).toHaveBeenCalledTimes(1);
    receipt.next(ack); receipt.complete(); await settle(); await flushDetail(ack);
    expect(root().textContent).toContain('Opérateur autorisé'); expect(root().textContent).toContain('Acquittement enregistré');
  });
  it('keeps all proofs collapsed, preserves exact JSON and dates, and fetches no global indicators in detail', async () => {
    const evidence = { synthetic: true, statistics: { mean: 40, threshold: 4.47213595499958 }, extra: { raw: 'preserved' } };
    const record = { ...item, measured_at: '2026-12-01T08:00:00.123456Z', witnesses: [ { ...item.witnesses[0], evidence, recorded_at: '2026-12-07T14:15:42.215006Z' }, { ...item.witnesses[0], id: 5, evidence } ], witness_count: 2 };
    await open('/alerts/40?company_id=2&search=G301'); await flushDetail(record);
    expect(root().querySelectorAll('app-dashboard-kpi-card')).toHaveLength(0);
    expect(root().querySelectorAll('details.witness')).toHaveLength(2);
    for (const proof of root().querySelectorAll<HTMLDetailsElement>('details.witness')) {
      expect(proof.open).toBe(false); expect(proof.querySelector<HTMLDetailsElement>('details')!.open).toBe(false);
      expect(JSON.parse(proof.querySelector('pre')!.textContent!)).toEqual(evidence);
      proof.querySelector('summary')!.click(); await settle(); expect(proof.open).toBe(true);
    }
    expect(root().textContent).toContain('07/12/2026 à 14:15:42 UTC');
    expect(root().textContent).toContain('4,47 (unité non disponible)');
    expect(root().textContent).toContain('plusieurs anomalies physiques distinctes');
    expect(root().querySelector('a[routerlink="/alerts"]')?.getAttribute('href')).toContain('search=G301');
  });
  it('reloads list indicators on return after acknowledgement and retains the navigation context', async () => {
    await open('/alerts/40?company_id=2&search=G301&page_size=10'); await flushDetail();
    const c = harness.routeDebugElement!.componentInstance as AlertDetailComponent;
    c.confirmation.set(true); c.acknowledge(); receipt.next(ack); receipt.complete(); await settle(); await flushDetail(ack);
    expect(root().textContent).toContain('La liste sera actualisée');
    await harness.navigateByUrl('/alerts?company_id=2&search=G301&page_size=10'); await settle();
    const r = getList(); expect(r.request.params.get('search')).toBe('G301');
    r.flush({ ...page, items: [ack], indicators: { total: 1, new: 0, acknowledged: 1, critical_new: null } }); await settle();
    expect(root().textContent).toContain('Acquittée');
  });
  it('disables acknowledgement for read-only users', async () => {
    auth.activeCompany.set({ companyId: 2, permissions: ['assets:read', 'measurements:read', 'predictions:read'] });
    await open('/alerts/40?company_id=2'); await flushDetail();
    expect(root().textContent).toContain('Consultation seule');
    const c = harness.routeDebugElement!.componentInstance as AlertDetailComponent; c.confirmation.set(true); c.acknowledge(); expect(auth.acknowledgeAlert).not.toHaveBeenCalled();
  });
  it('shows acknowledgement failure without false success or mutating state', async () => {
    await open('/alerts/40?company_id=2'); await flushDetail();
    const c = harness.routeDebugElement!.componentInstance as AlertDetailComponent; c.confirmation.set(true); c.acknowledge(); receipt.error({ status: 403 }); await settle();
    expect(root().textContent).toContain('Acquittement refusé'); expect(root().textContent).not.toContain('Acquittement enregistré'); expect(c.busy()).toBe(false);
  });
  it('cancels stale company reads and refuses invalid detail IDs', async () => {
    await open(); const previous = getList(); auth.activeCompany.set({ companyId: 3, permissions: [] }); await settle(); expect(previous.cancelled).toBe(true);
    http.expectOne(r => r.url === '/api/v1/alerts' && r.params.get('company_id') === '3').flush({ ...page, items: [] }); await settle();
    await harness.navigateByUrl('/alerts/invalid?company_id=3'); await settle(); expect(root().textContent).toContain('Alerte ou entreprise invalide');
  });
});

describe('AL-01 route permissions', () => {
  it.each(['assets:read', 'measurements:read', 'predictions:read'])('requires %s even before HTTP', missing => {
    TestBed.configureTestingModule({ providers: [provideRouter([]), { provide: ProfessionalAuthService, useValue: { localEnabled: () => true, authenticated: () => true, backendReady: () => true, selectCompany: () => true, activeCompany: () => ({ companyId: 2, permissions: ['assets:read', 'measurements:read', 'predictions:read'].filter(p => p !== missing) }) } }] });
    const r = TestBed.runInInjectionContext(() => professionalWorkspaceGuard({ data: {} } as ActivatedRouteSnapshot, { url: '/alerts?company_id=2' } as RouterStateSnapshot));
    expect(TestBed.inject(Router).serializeUrl(r as UrlTree)).toBe('/acces-refuse');
  });
});
