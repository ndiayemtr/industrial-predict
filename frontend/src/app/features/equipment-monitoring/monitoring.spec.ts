import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { importProvidersFrom, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { provideRouter, Router, ActivatedRouteSnapshot, RouterStateSnapshot, UrlTree } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { NbThemeModule } from '@nebular/theme';
import { HttpResponse } from '@angular/common/http';
import { of } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PROFESSIONAL_AUTH_WINDOW } from '../auth/professional-auth.model';
import { professionalBusinessInterceptor } from '../auth/professional-business.interceptor';
import { professionalWorkspaceGuard } from '../auth/professional-workspace.guard';
import { MonitoringApiService } from './monitoring-api.service';
import { MonitoringListComponent } from './monitoring-list.component';
import { MonitoringDetailComponent } from './monitoring-detail.component';
import { measurementChart } from './measurement-history-chart.component';
import { MONITORING_ROUTES } from './monitoring.routes';
import { MonitoringPage, MonitoringDetail, MonitoringEquipment } from './monitoring.model';

const equipment: MonitoringEquipment = { id: 12, name: 'Pompe principale', code: 'P12', site_id: 9,
  site_name: 'Usine', sensor_count: 1, analyzed_sensor_count: 1, anomaly_count: 1, action_required: true,
  analysis_state: 'ANOMALY', last_measurement_id: 11, last_sensor_name: 'Température', last_value: 80,
  last_unit: '°C', last_measured_at: '2026-12-01T08:00:00Z', last_analyzed_at: '2026-12-01T09:00:00Z' };
const page: MonitoringPage = { company_id: 7, items: [equipment], kpis: { total: 21, anomaly: 1,
  action_required: 1, insufficient_data: 20 }, sites: [{ id: 9, name: 'Usine' }], total: 21, page: 1, page_size: 20, pages: 2 };
const detail: MonitoringDetail = { company_id: 7, equipment, sensors: [{ id: 17, name: 'Température', code: 'T17', unit: '°C', status: 'active',
  readings: [{ id: 11, timestamp: '2026-12-01T08:00:00Z', value: 80, quality: 'good' },
    { id: 10, timestamp: '2026-12-01T07:00:00Z', value: 20, quality: 'good' }] }],
  analyses: [{ source: 'R102', id: 3, sensor_id: 17, measurement_id: 11, measured_at: '2026-12-01T08:00:00Z',
    analyzed_at: '2026-12-01T09:00:00Z', is_alert: true, synthetic: true, explanation: 'Écart thermique observé', statistics: { mean: 20 } }],
  recommendations: [{ id: 3, sensor_id: 17, target_measurement_id: 11, recorded_at: '2026-12-01T09:00:00Z',
    title: 'Inspecter', explanation: 'Écart thermique', status: 'ACTION_REQUIRED', synthetic: true, maintenance_id: 8 }],
  interventions: [{ id: 8, title: 'Inspection', status: 'completed', priority: 'medium' }],
  analysis_total: 1, recommendation_total: 1, intervention_total: 1, readings_per_sensor_limit: 100 };

const maintenance = { id: 8, equipment_id: 12, maintenance_type: 'preventive', status: 'completed', priority: 'medium', title: 'Inspection',
  description: null, failure_code: null, root_cause: null, action_taken: null, technician: null, planned_at: null, started_at: null,
  completed_at: null, downtime_minutes: null, cost: null, created_at: '2026-12-01T10:00:00', updated_at: '2026-12-01T10:00:00' };

describe('EM-01 read service', () => {
  let http: HttpTestingController;
  beforeEach(() => { TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] }); http = TestBed.inject(HttpTestingController); });
  afterEach(() => http.verify());
  it('serializes filters and pagination to the verified GET', () => {
    TestBed.inject(MonitoringApiService).list({ company_id: 7, page: 2, page_size: 20, site_id: 9, search: 'Pompe é', signal: 'ANOMALY' }).subscribe();
    const req = http.expectOne(r => r.url === '/api/v1/equipment-monitoring');
    expect(req.request.method).toBe('GET');
    expect(Object.fromEntries(req.request.params.keys().map(k => [k, req.request.params.get(k)])))
      .toEqual({ company_id: '7', page: '2', page_size: '20', site_id: '9', search: 'Pompe é', signal: 'ANOMALY' });
    req.flush(page);
  });
  it('uses a scoped detail GET and propagates read errors', () => {
    let status = 0;
    TestBed.inject(MonitoringApiService).detail(7, 12).subscribe({ error: e => status = e.status });
    const req = http.expectOne('/api/v1/equipment-monitoring/12?company_id=7');
    req.flush({}, { status: 403, statusText: 'Forbidden' }); expect(status).toBe(403);
  });
  it('refuses mismatched detail scope before requesting optional metadata', () => {
    let failed = false;
    TestBed.inject(MonitoringApiService).detailView(7, 12).subscribe({ error: () => failed = true });
    http.expectOne('/api/v1/equipment-monitoring/12?company_id=7').flush({ ...detail, company_id: 8 });
    expect(failed).toBe(true); http.expectNone(r => r.url === '/api/v1/sensors' || r.url === '/api/v1/maintenance');
  });
  it('degrades optional metadata safely when a sensor is outside the equipment', () => {
    let result: any;
    TestBed.inject(MonitoringApiService).detailView(7, 12).subscribe(d => result = d);
    http.expectOne('/api/v1/equipment-monitoring/12?company_id=7').flush({ ...detail, interventions: [] });
    http.expectOne('/api/v1/sensors?equipment_id=12&page=1&page_size=100').flush({ items: [{ id: 17, equipment_id: 99, sensor_type: 'wrong' }], page: 1, pages: 1 });
    expect(result.sensor_types).toEqual({}); expect(result.metadata_warnings).toHaveLength(1);
    expect(result.sensors).toEqual(detail.sensors);
  });
});

describe('EM-01 real Angular views with HTTP fixtures only', () => {
  let http: HttpTestingController;
  let harness: RouterTestingHarness;
  let auth: { activeCompany: ReturnType<typeof signal<any>> };
  const req = () => http.expectOne(r => r.url.startsWith('/api/v1/equipment-monitoring'));
  const root = () => harness.routeNativeElement!;
  beforeEach(() => {
    auth = { activeCompany: signal({ companyId: 7, displayName: 'Entreprise test', permissions: ['assets:read', 'measurements:read', 'predictions:read'] }) };
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(), provideNoopAnimations(),
      importProvidersFrom(NbThemeModule.forRoot({ name: 'default' })),
      { provide: ProfessionalAuthService, useValue: auth },
      provideRouter([{ path: 'equipment-monitoring', children: MONITORING_ROUTES }])] });
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => { http.expectNone(r => r.method !== 'GET'); http.verify(); });
  async function settle() { harness.fixture.detectChanges(); TestBed.tick(); await harness.fixture.whenStable(); harness.fixture.detectChanges(); }
  async function open(path = '/equipment-monitoring?company_id=7') { harness = await RouterTestingHarness.create(path); await settle(); }
  async function flushDetail(value: MonitoringDetail = detail, failMetadata = false) {
    req().flush(value);
    if (value.sensors.length) {
      const sensors = http.expectOne('/api/v1/sensors?equipment_id=12&page=1&page_size=100');
      if (failMetadata) sensors.flush({}, { status: 503, statusText: 'Unavailable' });
      else sensors.flush({ items: value.sensors.map(s => ({ ...s, equipment_id: 12, sensor_type: 'temperature' })), total: value.sensors.length, page: 1, page_size: 100, pages: 1 });
    }
    if (value.interventions.length) http.expectOne('/api/v1/maintenance?equipment_id=12&page=1&page_size=20')
      .flush({ items: [maintenance], total: 1, page: 1, page_size: 20, pages: 1 });
    await settle();
  }
  async function tab(id: string) {
    (root().querySelector(`[data-tab-id="${id}"]`) as HTMLElement).click(); await settle();
    return root().querySelector(`#monitoring-panel-${id}`)!;
  }
  it('shows loading, KPIs, dated readings and the equipment link', async () => {
    await open(); expect(root().textContent).toContain('Chargement'); req().flush(page); await settle();
    expect(root().querySelectorAll('app-dashboard-kpi-card')).toHaveLength(4);
    expect(root().textContent).toContain('01/12/2026 à 08:00:00 UTC');
    expect(root().querySelector('tbody a')?.getAttribute('href')).toBe('/equipment-monitoring/12?company_id=7');
  });
  it('applies filters with page reset and supports pagination', async () => {
    await open(); req().flush(page); await settle();
    const component = harness.routeDebugElement!.componentInstance as MonitoringListComponent;
    component.search = 'pompe'; component.site = '9'; component.signal = 'ANOMALY'; component.apply(); await settle();
    const filtered = req(); expect(filtered.request.params.get('page')).toBe('1'); expect(filtered.request.params.get('signal')).toBe('ANOMALY');
    filtered.flush(page); await settle(); component.page(2); await settle(); const second = req();
    expect(second.request.params.get('page')).toBe('2'); expect(second.request.params.get('search')).toBe('pompe'); second.flush({ ...page, page: 2 }); await settle();
    component.reset(); await settle(); const reset = req(); expect(reset.request.params.has('search')).toBe(false); reset.flush(page); await settle();
  });
  it('renders an empty filtered scope', async () => {
    await open(); req().flush({ ...page, items: [], total: 0, pages: 0 }); await settle();
    expect(root().textContent).toContain('Aucun équipement ne correspond');
  });
  it('renders denied reads and supports retry', async () => {
    await open(); req().flush({}, { status: 403, statusText: 'Forbidden' }); await settle();
    expect(root().textContent).toContain('Accès refusé');
    (harness.routeDebugElement!.componentInstance as MonitoringListComponent).retry(); await settle(); req().flush(page); await settle();
    expect(root().textContent).toContain('Pompe principale');
  });
  it('cancels stale reads when the active company changes', async () => {
    await open(); const old = req(); auth.activeCompany.set({ companyId: 8, displayName: 'Autre entreprise', permissions: [] }); await settle();
    expect(old.cancelled).toBe(true); const next = req(); expect(next.request.params.get('company_id')).toBe('8');
    next.flush({ ...page, company_id: 8, items: [] }); await settle(); expect(root().textContent).not.toContain('Pompe principale');
  });
  it('renders detail, chart, synthetic evidence and direct business links', async () => {
    await open('/equipment-monitoring/12?company_id=7');
    await flushDetail(); await tab('sensors');
    expect(root().querySelectorAll('svg[role="img"]')).toHaveLength(1);
    expect(root().textContent).toContain('Actif'); expect(root().textContent).toContain('Bonne');
    await tab('analyses');
    expect(root().textContent).toContain('Données synthétiques'); expect(root().textContent).toContain('Écart thermique observé');
    await tab('recommendations'); await tab('interventions');
    const links = [...root().querySelectorAll('a')].map(a => a.getAttribute('href'));
    expect(links).toContain('/predictions?company_id=7&site_id=9&equipment_id=12&page=1&page_size=20&r102_id=3');
    expect(links).toContain('/maintenance/8?company_id=7&site_id=9&equipment_id=12&page=1&page_size=20');
    expect(links.some(href => href?.startsWith('/measurements/11?'))).toBe(true);
    expect(root().textContent).toContain('Terminée'); expect(root().textContent).toContain('Moyenne');
    expect(root().textContent).toContain('Fuseau non fourni');
    http.expectNone(r => r.url.startsWith('/api/'));
  });
  it('distinguishes absent sensors, evidence and interventions', async () => {
    await open('/equipment-monitoring/12?company_id=7'); await flushDetail({ ...detail, sensors: [], analyses: [], recommendations: [], interventions: [] });
    for (const [id, text] of [['sensors', 'Aucun capteur associé'], ['analyses', 'Aucun témoin d’analyse enregistré'], ['recommendations', 'Aucune recommandation enregistrée'], ['interventions', 'Aucune intervention enregistrée']]) {
      expect((await tab(id)).textContent).toContain(text);
    }
  });
  it('uses the official company name or a dynamic identifier fallback', async () => {
    auth.activeCompany.set({ companyId: 7, displayName: null, permissions: [] });
    await open(); req().flush(page); await settle(); expect(root().textContent).toContain('Entreprise nº7');
    auth.activeCompany.set({ companyId: 7, displayName: 'Société nommée', permissions: [] }); await settle();
    req().flush(page); await settle(); expect(root().textContent).toContain('Société nommée');
  });
  it('supports accessible keyboard tabs without extra reads', async () => {
    await open('/equipment-monitoring/12?company_id=7'); await flushDetail();
    expect(root().querySelectorAll('[role="tab"]')).toHaveLength(5);
    const first = root().querySelector('[role="tab"]') as HTMLElement;
    expect(first.getAttribute('aria-selected')).toBe('true'); first.focus();
    first.dispatchEvent(new KeyboardEvent('keydown', { key: 'End', bubbles: true })); await settle();
    const last = root().querySelector('#monitoring-tab-interventions')!;
    expect(last.getAttribute('aria-selected')).toBe('true'); expect(document.activeElement).toBe(last);
    last.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); await settle();
    expect(first.getAttribute('aria-selected')).toBe('true');
    expect(root().querySelectorAll('[role="tab"][tabindex="0"]')).toHaveLength(1);
    http.expectNone(r => r.url.startsWith('/api/'));
  });
  it('groups repeated witnesses while preserving every source and missing statistics', async () => {
    await open('/equipment-monitoring/12?company_id=7');
    await flushDetail({ ...detail, analyses: Array.from({ length: 6 }, (_, i) => ({ ...detail.analyses[0], id: i + 1 })), analysis_total: 6 });
    const panel = await tab('analyses');
    expect(panel.querySelectorAll('.observation-group')).toHaveLength(1);
    expect(panel.querySelectorAll('.witness')).toHaveLength(6);
    expect(panel.textContent).toContain('80 °C'); expect(panel.textContent).toContain('Non fourni');
    expect(panel.textContent).toContain('Z-score'); expect(panel.querySelectorAll('a[href*="r102_id="]')).toHaveLength(6);
  });
  it('keeps observations available when optional metadata fails', async () => {
    await open('/equipment-monitoring/12?company_id=7'); await flushDetail(detail, true);
    expect(root().textContent).toContain('Les types des capteurs sont indisponibles');
    expect((await tab('sensors')).textContent).toContain('80');
  });
  it('shows a missing equipment error', async () => {
    await open('/equipment-monitoring/12?company_id=7'); req().flush({}, { status: 404, statusText: 'Not found' }); await settle();
    expect(root().textContent).toContain('indisponible dans l’entreprise active');
  });
  it('refuses invalid detail identifiers without HTTP', async () => {
    await open('/equipment-monitoring/invalid?company_id=7'); expect(root().textContent).toContain('Équipement ou entreprise invalide');
  });
});

describe('EM-01 chart and authorization', () => {
  it('plots actual observation times and keeps the source unchanged', () => {
    const readings = detail.sensors[0].readings;
    expect(measurementChart([])).toBeNull(); expect(measurementChart([readings[0]])?.points).toHaveLength(1);
    expect(measurementChart(readings)?.points.map(p => p.value)).toEqual([20, 80]); expect(readings[0].id).toBe(11);
  });
  it.each(['assets:read', 'measurements:read', 'predictions:read'])('requires %s before navigation', missing => {
    const company = { companyId: 7, permissions: ['assets:read', 'measurements:read', 'predictions:read'].filter(p => p !== missing) };
    TestBed.configureTestingModule({ providers: [provideRouter([]), { provide: ProfessionalAuthService, useValue: {
      localEnabled: () => true, backendReady: () => true, authenticated: () => true, selectCompany: () => true, activeCompany: () => company } }] });
    const result = TestBed.runInInjectionContext(() => professionalWorkspaceGuard({ data: {} } as ActivatedRouteSnapshot,
      { url: '/equipment-monitoring?company_id=7' } as RouterStateSnapshot));
    expect(TestBed.inject(Router).serializeUrl(result as UrlTree)).toBe('/acces-refuse');
  });
  it('routes monitoring HTTP through the existing professional session adapter', () => {
    const readBusiness = vi.fn(() => of(new HttpResponse({ body: page })));
    TestBed.configureTestingModule({ providers: [provideHttpClient(withInterceptors([professionalBusinessInterceptor])), provideHttpClientTesting(),
      { provide: ProfessionalAuthService, useValue: { localEnabled: () => true, readBusiness } },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin: 'https://127.0.0.1:4443' } } }] });
    TestBed.inject(MonitoringApiService).detail(7, 12).subscribe();
    expect(readBusiness).toHaveBeenCalledWith('/api/v1/equipment-monitoring/12?company_id=7');
    TestBed.inject(HttpTestingController).verify();
  });
});
