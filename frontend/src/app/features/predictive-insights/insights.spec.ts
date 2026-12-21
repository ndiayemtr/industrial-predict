import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router, RouterOutlet } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { EMPTY, of, throwError } from 'rxjs';
import { SensorsApiService } from '../sensors/data-access/sensors-api.service';
import { ReferenceDataApiService } from '../../core/api/reference-data-api.service';
import { vi } from 'vitest';
import { PREPARATION_ROUTES } from '../../app.routes';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { professionalWorkspaceGuard } from '../auth/professional-workspace.guard';
import { InsightDetail, InsightPage, InsightsApiService } from './insights-api.service';
import { INSIGHTS_ROUTES } from './insights.routes';

@Component({ imports: [RouterOutlet], template: '<router-outlet />' })
class TestShell {}

const rights = ['assets:read', 'measurements:read', 'predictions:read'];
const asset = {
  id: 23, name: 'Pompe', code: 'P23', site_id: 9, site_name: 'Atelier', action_required: true,
  condition: 'STATISTICAL_DEVIATION', sensors_total: 2, sensors_with_measurement: 1,
  sensors_currently_analyzed: 1, coverage_gap: true,
} as const;
const capabilities = {
  failure_risk: { status: 'NOT_QUALIFIED', reason: 'PI_ML_06_OPERATIONAL_NO_GO' },
  health_score: { status: 'DESCRIPTIVE_ONLY', reason: 'PI_ML_07_OBSERVABLE_CONDITION_ONLY' },
  rul: { status: 'NOT_QUALIFIED', reason: 'PI_ML_08_PREDICTIVE_AND_OPERATIONAL_NO_GO' },
} as const;
const now = '2026-12-19T12:00:00Z';
const page: InsightPage = {
  company_id: 2, capabilities, items: [asset], sites: [{ id: 9, name: 'Atelier' }], evaluated_at: now,
  indicators: { total: 23, action_required: 1, statistical_deviation: 1, coverage_gap: 2 }, page: 1, page_size: 20, pages: 2,
};
const coverage = { numerator: 1, denominator: 2, ratio: .5 };
const detail: InsightDetail = {
  company_id: 2, capabilities, equipment: asset, recommendations: [],
  interventions: [{ id: 8, title: 'Inspection', status: 'planned', priority: 'medium' }],
  observations: [{ measurement_id: 4, sensor_id: 7, alert_id: 4 }],
  actions: { maintenance_ids: [8], recommendation_ids: [], truncated: false },
  observable_condition: {
    evaluated_at: now, rules_version: 'pi-ml-07-a-v1', witnesses_per_sensor_limit: 20,
    data_coverage: {
      operational_freshness: 'NOT_QUALIFIED', supported_sensors: coverage, sensors_with_measurement: coverage,
      sensors_with_analysis: coverage, latest_measurements_analyzed: { numerator: 1, denominator: 1, ratio: 1 },
      latest_measurement_quality_counts: { good: 1 },
    },
    maintenance_context: { action_required: true, recommendation_total: 0, intervention_total: 1 },
    sensors: [{
      sensor_id: 7, unit: '°C', supported: true, condition: 'STATISTICAL_DEVIATION', reasons: [],
      latest_measurement: { id: 4, measured_at: now, age_seconds: 0, quality: 'good', finite_value: true },
      latest_analyzed_measurement: { id: 4, measured_at: now, age_seconds: 0, quality: 'good', finite_value: true },
      evidence: { availability: 'LATEST_MEASUREMENT_ANALYZED', contradictory: false, operational_eligible: false,
        witness_total: 1, alert_witness_total: 1, older_witness_total: 0,
        witnesses: [{ id: 10, source: 'R102', protocol_version: 'p101-dev-stat-v1', predicted_at: null,
          recorded_at: now, is_alert: true, provenance: 'SYNTHETIC', operational_exclusions: ['SYNTHETIC_SOURCE'] }],
      },
    }],
  },
};

describe('Predictive Insights', () => {
  const path = '/api/v1/predictive-insights';
  const company = signal({ companyId: 2, displayName: 'Entreprise 2', permissions: rights });
  let http: HttpTestingController;

  beforeEach(() => {
    company.set({ companyId: 2, displayName: 'Entreprise 2', permissions: [...rights] });
    const professional = PREPARATION_ROUTES.find(route => route.canActivateChild?.includes(professionalWorkspaceGuard));
    expect(professional?.children?.some(route => route.path === 'predictive-insights')).toBe(true);
    TestBed.configureTestingModule({ providers: [
      provideHttpClient(), provideHttpClientTesting(),
      { provide: SensorsApiService, useValue: { list: () => of({ items: [{ id: 7, name: 'Température palier', sensor_type: 'temperature', equipment_id: 23 }], page: 1, pages: 1 }) } },
      { provide: ReferenceDataApiService, useValue: { getSites: () => of({ items: [{ id: 9, company_id: 2 }], page: 1, pages: 1 }), getEquipments: () => of({ items: [{ id: 23, name: 'Pompe', site_id: 9 }], page: 1, pages: 1 }) } },
      provideRouter([
        { path: '', component: TestShell, canActivateChild: [professionalWorkspaceGuard],
          children: [{ path: 'predictive-insights', children: INSIGHTS_ROUTES }] },
        { path: 'acces-refuse', component: TestShell },
      ]),
      { provide: ProfessionalAuthService, useValue: {
        activeCompany: company, dashboardCompanies: () => [company()],
        localEnabled: () => true, backendReady: () => true, authenticated: () => true,
        selectCompany: (id: number) => id === company().companyId,
      } },
    ] });
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => http.verify());

  it('loads every site and equipment page independently of table pagination and filters the selected site', async () => {
    const references = TestBed.runInInjectionContext(() => new ReferenceDataApiService());
    vi.spyOn(TestBed.inject(ReferenceDataApiService), 'getSites').mockImplementation(references.getSites.bind(references));
    vi.spyOn(TestBed.inject(ReferenceDataApiService), 'getEquipments').mockImplementation(references.getEquipments.bind(references));
    const h = await RouterTestingHarness.create('/predictive-insights?company_id=2');
    http.expectOne(r => r.url === path).flush(page);
    h.detectChanges(); TestBed.tick();
    const sites = (p: string) => http.expectOne(r => r.url === '/api/v1/sites' && r.params.get('page') === p);
    const equipments = (site: string, p: string) => http.expectOne(r => r.url === '/api/v1/equipments' && r.params.get('site_id') === site && r.params.get('page') === p);
    const first = sites('1');
    expect(first.request.params.get('company_id')).toBe('2');
    first.flush({ items: [{ id: 9, company_id: 2 }], page: 1, pages: 2 });
    sites('2').flush({ items: [{ id: 10, company_id: 2 }, { id: 99, company_id: 3 }], page: 2, pages: 2 });
    equipments('9', '1').flush({ items: [{ id: 23, name: 'Pompe', site_id: 9 }], page: 1, pages: 2 });
    equipments('9', '2').flush({ items: [{ id: 24, name: 'Moteur hors page', site_id: 9 }], page: 2, pages: 2 });
    equipments('10', '1').flush({ items: [{ id: 25, name: 'Autre atelier', site_id: 10 }, { id: 99, name: 'Étranger', site_id: 99 }], page: 1, pages: 1 });
    h.detectChanges();
    const options = () => [...h.routeNativeElement!.querySelectorAll('#pi-equipment option')].map(o => o.textContent);
    expect(options()).toEqual(['Tous les équipements', 'Pompe', 'Moteur hors page', 'Autre atelier']);
    await h.navigateByUrl('/predictive-insights?company_id=2&page=2');
    http.expectOne(r => r.url === path).flush({ ...page, page: 2, items: [] });
    h.detectChanges();
    expect(options()).toContain('Moteur hors page');
    http.expectNone(r => r.url === '/api/v1/sites' || r.url === '/api/v1/equipments');
    const select = h.routeNativeElement!.querySelector<HTMLSelectElement>('#pi-site')!;
    select.value = '9'; select.dispatchEvent(new Event('change')); h.detectChanges(); TestBed.tick();
    sites('1').flush({ items: [{ id: 9, company_id: 2 }, { id: 10, company_id: 2 }], page: 1, pages: 1 });
    equipments('9', '1').flush({ items: [{ id: 23, name: 'Pompe', site_id: 9 }], page: 1, pages: 1 });
    h.detectChanges();
    expect(options()).toEqual(['Tous les équipements', 'Pompe']);
    http.expectNone(r => r.params.get('site_id') === '10');
  });

  it('cancels selector reads on company mismatch and exposes metadata failure without page fallback', async () => {
    const references = TestBed.runInInjectionContext(() => new ReferenceDataApiService());
    vi.spyOn(TestBed.inject(ReferenceDataApiService), 'getSites').mockImplementation(references.getSites.bind(references));
    vi.spyOn(TestBed.inject(ReferenceDataApiService), 'getEquipments').mockImplementation(references.getEquipments.bind(references));
    const h = await RouterTestingHarness.create('/predictive-insights?company_id=2');
    http.expectOne(r => r.url === path).flush(page);
    h.detectChanges(); TestBed.tick();
    const pending = http.expectOne(r => r.url === '/api/v1/sites');
    company.set({ companyId: 3, displayName: 'Entreprise 3', permissions: [...rights] });
    h.detectChanges(); TestBed.tick();
    expect(pending.cancelled).toBe(true);
    expect(h.routeNativeElement!.querySelectorAll('#pi-equipment option')).toHaveLength(1);
    http.expectNone(r => r.url === '/api/v1/equipments');
    company.set({ companyId: 2, displayName: 'Entreprise 2', permissions: [...rights] });
    h.detectChanges(); TestBed.tick();
    http.expectOne(r => r.url === path).flush(page);
    http.expectOne(r => r.url === '/api/v1/sites').flush({}, { status: 503, statusText: 'Unavailable' });
    h.detectChanges();
    expect(h.routeNativeElement?.textContent).toContain('Liste des équipements indisponible');
    expect(h.routeNativeElement!.querySelectorAll('#pi-equipment option')).toHaveLength(1);
    expect(h.routeNativeElement?.querySelector('app-loading-state')).toBeNull();
  });

  it('loads contextual filters and replaces obsolete pagination requests', async () => {
    const h = await RouterTestingHarness.create('/predictive-insights?company_id=2&site_id=9&equipment_id=23');
    const first = http.expectOne(r => r.url === path && r.params.get('page') === '1');
    expect(first.request.params.get('equipment_id')).toBe('23');
    expect(first.request.params.get('site_id')).toBe('9');
    await h.navigateByUrl('/predictive-insights?company_id=2&site_id=9&equipment_id=23&page=2');
    expect(first.cancelled).toBe(true);
    http.expectOne(r => r.url === path && r.params.get('page') === '2').flush({ ...page, page: 2 });
    h.detectChanges();
    expect(h.routeNativeElement?.textContent).toContain('Page 2 / 2');
    expect(h.routeNativeElement?.textContent).toContain('Couverture incomplète');
  });

  it('shows observed evidence and contextual links without unqualified durations or scores', async () => {
    const h = await RouterTestingHarness.create('/predictive-insights/23?company_id=2');
    http.expectOne(path + '/23?company_id=2').flush({ ...detail, rul_hours: 87654, score: 98765 });
    h.detectChanges();
    const dom = h.routeNativeElement!;
    expect(dom.textContent).toContain('Source synthétique');
    expect(dom.textContent).toContain('Abstention opérationnelle');
    expect(dom.textContent).not.toMatch(/87654|98765/);
    const links = [...dom.querySelectorAll('a')].map(a => a.getAttribute('href'));
    expect(links).toContain('/equipment-monitoring/23?company_id=2');
    expect(links).toContain('/predictions?company_id=2&site_id=9&equipment_id=23');
    expect(links).toContain('/alerts/4?company_id=2&site_id=9&equipment_id=23');
    expect(links).toContain('/maintenance/8?company_id=2&site_id=9&equipment_id=23');
  });

  it('groups identical exclusions with individual traceability and handles zero coverage', async () => {
    const h = await RouterTestingHarness.create('/predictive-insights/23?company_id=2');
    const data = structuredClone(detail);
    const evidence = data.observable_condition.sensors[0].evidence;
    evidence.witnesses.push({ ...evidence.witnesses[0], id: 11 });
    evidence.witness_total = 2;
    data.observable_condition.data_coverage.supported_sensors = { numerator: 0, denominator: 0, ratio: null };
    http.expectOne(path + '/23?company_id=2').flush(data);
    h.detectChanges();
    const dom = h.routeNativeElement!;
    expect(dom.textContent).toContain('R102 nº10, R102 nº11');
    expect(dom.querySelector('.technical-evidence')?.textContent?.match(/Source synthétique/g)).toHaveLength(1);
    expect(dom.textContent).toContain('Non applicable');
    expect(dom.querySelectorAll('progress')).toHaveLength(3);
  });

  it('keeps observations accessible when sensor metadata fails', async () => {
    vi.spyOn(TestBed.inject(SensorsApiService), 'list').mockReturnValue(throwError(() => new Error('Unavailable')));
    const h = await RouterTestingHarness.create('/predictive-insights/23?company_id=2');
    http.expectOne(path + '/23?company_id=2').flush(detail);
    await vi.waitFor(() => { h.detectChanges(); expect(h.routeNativeElement?.textContent).toContain('Noms et types des capteurs indisponibles'); });
    expect(h.routeNativeElement?.textContent).toContain('Capteur nº7');
    expect(h.routeNativeElement?.querySelector('app-loading-state')).toBeNull();
  });

  it('handles service failure and retries into the empty state', async () => {
    const h = await RouterTestingHarness.create('/predictive-insights?company_id=2');
    http.expectOne(r => r.url === path).flush({}, { status: 503, statusText: 'Unavailable' });
    h.detectChanges();
    expect(h.routeNativeElement?.textContent).toContain('Predictive Insights indisponible');
    (h.routeNativeElement?.querySelector('app-page-header button') as HTMLButtonElement).click();
    http.expectOne(r => r.url === path).flush({ ...page, items: [], pages: 0 });
    h.detectChanges();
    expect(h.routeNativeElement?.textContent).toContain('Aucun équipement');
  });

  it('leaves loading when the route no longer matches the active company and never reads another tenant', async () => {
    const h = await RouterTestingHarness.create('/predictive-insights?company_id=2');
    const pending = http.expectOne(r => r.url === path && r.params.get('company_id') === '2');
    company.set({ companyId: 3, displayName: 'Entreprise 3', permissions: [...rights] });
    h.detectChanges();
    expect(pending.cancelled).toBe(true);
    http.expectNone(r => r.url === path);
    expect(h.routeNativeElement?.querySelector('app-loading-state')).toBeNull();
    expect(h.routeNativeElement?.textContent).toContain('L’entreprise active ne correspond pas');
    company.set({ companyId: 2, displayName: 'Entreprise 2', permissions: [...rights] });
    h.detectChanges();
    http.expectOne(r => r.url === path && r.params.get('company_id') === '2').flush(page);
    h.detectChanges();
    expect(h.routeNativeElement?.textContent).toContain('Pompe');
  });

  it('shows an error when the read completes without a response', async () => {
    const read = vi.spyOn(TestBed.inject(InsightsApiService), 'list').mockReturnValueOnce(EMPTY);
    const h = await RouterTestingHarness.create('/predictive-insights?company_id=2');
    expect(read).toHaveBeenCalledTimes(1);
    expect(h.routeNativeElement?.querySelector('app-loading-state')).toBeNull();
    expect(h.routeNativeElement?.textContent).toContain('Aucune réponse de Predictive Insights');
  });

  it.each(rights)('rejects a missing %s grant before any GET', async missing => {
    company.update(c => ({ ...c, permissions: rights.filter(p => p !== missing) }));
    await RouterTestingHarness.create('/predictive-insights/23?company_id=2');
    expect(TestBed.inject(Router).url).toBe('/acces-refuse');
    http.expectNone(r => r.url.startsWith(path));
  });
});
