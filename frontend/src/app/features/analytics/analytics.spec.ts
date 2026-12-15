import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { importProvidersFrom, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { Router, RouterOutlet, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { NbSidebarModule, NbThemeModule } from '@nebular/theme';
import { PREPARATION_ROUTES } from '../../app.routes';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PlatformAuthService } from '../platform/platform-auth.service';
import { AnalyticsComponent } from './analytics.component';
import { AnalyticsApiService } from './analytics-api.service';
import { analyticsPermissions, parseAnalytics } from './analytics.model';
import { analyticsFixture } from './analytics.fixture';

const period = 'company_id=1&start_time=2026-12-12T00:00:00Z&end_time=2026-12-13T00:00:00Z';
function payload(params: Record<string, string>) {
  const value = structuredClone(analyticsFixture);
  value.scope = {
    company_id: Number(params['company_id'] ?? 1),
    site_id: params['site_id'] ? Number(params['site_id']) : null,
    equipment_id: params['equipment_id'] ? Number(params['equipment_id']) : null,
  };
  value.period = {
    start_time: params['start_time'],
    end_time: params['end_time'],
    calculated_at: new Date().toISOString(),
  };
  const days: string[] = [],
    day = new Date(params['start_time']);
  day.setUTCHours(0, 0, 0, 0);
  while (day.getTime() < Date.parse(params['end_time'])) {
    days.push(day.toISOString().slice(0, 10));
    day.setUTCDate(day.getUTCDate() + 1);
  }
  value.alerts.daily = days.map((date, i) => ({ date, count: i ? 0 : value.alerts.total }));
  value.maintenance.daily = days.map((date, i) => ({
    date,
    count: i ? 0 : value.maintenance.completed.total,
  }));
  return value;
}

describe('AN-01 real guarded Angular page, isolated HTTP fixtures', () => {
  let http: HttpTestingController, h: RouterTestingHarness, auth: any;
  const root = () => h.routeNativeElement!;
  const active = () =>
    h.routeDebugElement!.query(By.directive(RouterOutlet)).injector.get(RouterOutlet)
      .component as AnalyticsComponent;
  const request = () => http.expectOne((r) => r.url === '/api/v1/analytics');
  async function settle() {
    h.fixture.detectChanges();
    TestBed.tick();
    await h.fixture.whenStable();
    h.fixture.detectChanges();
  }
  async function open(path = '/analytics?' + period) {
    h = await RouterTestingHarness.create(path);
    await settle();
  }
  async function flush() {
    const r = request();
    const p = Object.fromEntries(r.request.params.keys().map((k) => [k, r.request.params.get(k)!]));
    r.flush(payload(p));
    await settle();
    return p;
  }
  beforeEach(() => {
    const company = {
      companyId: 1,
      displayName: 'Entreprise de qualification',
      permissions: [...analyticsPermissions],
    };
    auth = {
      activeCompany: signal(company),
      dashboardCompanies: () => [auth.activeCompany()],
      accessCompany: () => auth.activeCompany(),
      selectCompany: vi.fn((id: number) => id === 1),
      localEnabled: () => true,
      backendReady: () => true,
      authenticated: () => true,
      canViewCompanyUsers: () => false,
      logout: vi.fn(),
    };
    TestBed.configureTestingModule({
      providers: [
        provideRouter(PREPARATION_ROUTES),
        provideHttpClient(),
        provideHttpClientTesting(),
        provideNoopAnimations(),
        importProvidersFrom(NbThemeModule.forRoot({ name: 'default' }), NbSidebarModule.forRoot()),
        { provide: ProfessionalAuthService, useValue: auth },
        { provide: PlatformAuthService, useValue: { authenticated: () => false } },
      ],
    });
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => {
    http.expectNone((r) => r.method !== 'GET');
    http.verify();
    vi.restoreAllMocks();
  });
  it('activates the lazy real component and menu and renders all six business dimensions', async () => {
    await open();
    expect(active()).toBeInstanceOf(AnalyticsComponent);
    expect(root().textContent).toContain('Chargement');
    await flush();
    expect(root().querySelector('app-not-found')).toBeNull();
    expect(root().querySelector('app-sidebar a.is-active')?.getAttribute('href')).toBe(
      '/analytics',
    );
    for (const section of ['a', 'b', 'c', 'd', 'e', 'f'])
      expect(root().querySelector('#analytics-' + section)).not.toBeNull();
    expect(root().textContent).toContain('Entreprise de qualification');
    expect(root().querySelectorAll('app-daily-volume-chart')).toHaveLength(2);
    expect(root().textContent).toContain('Aucun total monétaire');
    expect(root().textContent).toContain('Sans évaluation');
    expect(root().querySelector('#analytics-d')?.textContent).toContain(
      'Aucune évaluation enregistrée',
    );
  });
  it('defaults to 30 days and supports 7, 90 days and refresh without widening the query', async () => {
    await open('/analytics?company_id=1');
    let p = await flush();
    expect(Date.parse(p['end_time']) - Date.parse(p['start_time'])).toBe(30 * 86400000);
    for (const days of [7, 90]) {
      active().preset(days);
      await settle();
      p = await flush();
      expect(Date.parse(p['end_time']) - Date.parse(p['start_time'])).toBe(days * 86400000);
    }
    active().retry();
    await settle();
    const r = request();
    expect(r.request.params.get('start_time')).toBe(p['start_time']);
    r.flush(payload(p));
    await settle();
  });
  it('preserves exact offsets/fractions and applies site/equipment before resetting', async () => {
    await open(
      '/analytics?company_id=1&start_time=2026-12-12T01:00:00.123456%2B01:00&end_time=2026-12-13T00:00:00Z',
    );
    await flush();
    active().filters = { site_id: '1', equipment_id: '1' };
    active().apply();
    await settle();
    const r = request();
    expect(r.request.params.get('start_time')).toBe('2026-12-12T01:00:00.123456+01:00');
    expect(r.request.params.get('equipment_id')).toBe('1');
    r.flush(
      payload(
        Object.fromEntries(r.request.params.keys().map((k) => [k, r.request.params.get(k)!])),
      ),
    );
    await settle();
    active().reset();
    await settle();
    const p = await flush();
    expect(p['site_id']).toBeUndefined();
    expect(p['equipment_id']).toBeUndefined();
  });
  it('rejects missing hours, reversed periods, >365 days and future bounds before HTTP', async () => {
    await open();
    await flush();
    const c = active();
    c.start.controls.time.setValue('');
    c.apply();
    await settle();
    expect(c.validation()).toContain('invalide');
    c.start.setValue({ date: '2020-01-01', time: '00:00:00', fraction: '' });
    c.apply();
    await settle();
    expect(c.validation()).toContain('365');
    c.start.setValue({ date: '2026-12-12', time: '00:00:00', fraction: '' });
    c.end.setValue({ date: '2099-01-01', time: '00:00:00', fraction: '' });
    c.apply();
    await settle();
    expect(c.validation()).toContain('futur');
    c.end.setValue({ date: '2026-12-11', time: '00:00:00', fraction: '' });
    c.apply();
    await settle();
    expect(c.validation()).toContain('strictement');
    http.expectNone((r) => r.url === '/api/v1/analytics');
  });
  it('renders errors and retries, unavailable ratios, ranking links and limited scope', async () => {
    await open();
    request().flush({}, { status: 503, statusText: 'Unavailable' });
    await settle();
    expect(root().textContent).toContain('indisponible');
    active().retry();
    await settle();
    await flush();
    expect(root().querySelector('#analytics-d')?.textContent).toContain('—');
    const links = [...root().querySelectorAll<HTMLAnchorElement>('#analytics-c tbody a')].map((a) =>
      a.getAttribute('href'),
    );
    expect(links.some((v) => v?.startsWith('/equipment-monitoring/1?company_id=1'))).toBe(true);
    expect(
      links.some(
        (v) =>
          v?.startsWith('/alerts?') && v.includes('equipment_id=1') && v.includes('start_time='),
      ),
    ).toBe(true);
    const maintenance = root().querySelector<HTMLAnchorElement>('a[routerlink="/maintenance"]');
    expect(maintenance?.href).not.toContain('start_time');
  });
  it.each(['a', 'b', 'c', 'd', 'e', 'f'])(
    'scrolls locally to %s without losing URL or fetching again',
    async (key) => {
      await open('/analytics?' + period + '&site_id=1&equipment_id=1');
      await flush();
      const router = TestBed.inject(Router),
        url = router.url;
      const section = root().querySelector<HTMLElement>('#analytics-' + key)!;
      section.scrollIntoView = vi.fn();
      const focus = vi.spyOn(section, 'focus');
      const button = root().querySelector<HTMLButtonElement>(
        '[aria-controls="analytics-' + key + '"]',
      )!;
      expect(button.tagName).toBe('BUTTON');
      expect(button.type).toBe('button');
      button.focus();
      expect(document.activeElement).toBe(button);
      button.click();
      await settle();
      expect(focus).toHaveBeenCalledWith({ preventScroll: true });
      expect(section.scrollIntoView).toHaveBeenCalledWith({
        behavior: 'auto',
        block: 'start',
        inline: 'nearest',
      });
      expect(router.url).toBe(url);
      http.expectNone((r) => r.url === '/api/v1/analytics');
    },
  );
  it('shows dates only for custom periods and highlights the applied quick period', async () => {
    await open('/analytics?company_id=1');
    await flush();
    expect(root().querySelector('.periods')).toBeNull();
    expect(root().querySelector('.presets button[aria-pressed="true"]')?.textContent).toContain(
      '30 jours',
    );
    const buttons = root().querySelectorAll<HTMLButtonElement>('.presets button');
    buttons[3].click();
    await settle();
    expect(root().querySelectorAll('.period-bound')).toHaveLength(2);
    http.expectNone((r) => r.url === '/api/v1/analytics');
    active().apply();
    await settle();
    await flush();
    expect(active().customPeriod()).toBe(true);
    expect(TestBed.inject(Router).url).toContain('period_mode=custom');
    buttons[0].click();
    await settle();
    await flush();
    expect(root().querySelector('.periods')).toBeNull();
    expect(root().querySelector('.presets button[aria-pressed="true"]')?.textContent).toContain(
      '7 jours',
    );
  });
  it.each(['', '&site_id=1', '&site_id=1&equipment_id=1'])(
    'transfers only validated applied scope to Maintenance (%s)',
    async (scope) => {
      await open('/analytics?' + period + scope);
      await flush();
      active().filters = { site_id: '99', equipment_id: '99' };
      await settle();
      const query = TestBed.inject(Router).parseUrl(
        root()
          .querySelector<HTMLAnchorElement>('a[routerlink="/maintenance"]')!
          .getAttribute('href')!,
      ).queryParams;
      expect(query).toEqual({
        company_id: '1',
        ...(scope ? { site_id: '1' } : {}),
        ...(scope.includes('equipment_id') ? { equipment_id: '1' } : {}),
      });
      expect(query['start_time']).toBeUndefined();
      expect(query['end_time']).toBeUndefined();
    },
  );
  it('completes the verified parent site for an equipment selected across all sites', async () => {
    await open('/analytics?' + period + '&equipment_id=1');
    await flush();
    const query = TestBed.inject(Router).parseUrl(
      root()
        .querySelector<HTMLAnchorElement>('a[routerlink="/maintenance"]')!
        .getAttribute('href')!,
    ).queryParams;
    expect(query).toEqual({ company_id: '1', site_id: '1', equipment_id: '1' });
  });
  it('makes the active period explicit with a visible mark, medium native buttons and loading state', async () => {
    await open('/analytics?company_id=1');
    await flush();
    const buttons = [...root().querySelectorAll<HTMLButtonElement>('.presets button')];
    for (const button of buttons) {
      expect(button.type).toBe('button');
      expect(button.getAttribute('size')).toBe('medium');
    }
    expect(buttons[1].getAttribute('aria-pressed')).toBe('true');
    expect(buttons[1].querySelector('.selection-mark')?.textContent).toContain('✓');
    expect(buttons[0].getAttribute('aria-pressed')).toBe('false');
    expect(getComputedStyle(buttons[1]).backgroundColor).not.toBe(
      getComputedStyle(buttons[0]).backgroundColor,
    );
    expect(parseFloat(getComputedStyle(buttons[1]).minHeight)).toBeGreaterThan(0);
    buttons[0].click();
    await settle();
    expect(buttons.every((b) => b.disabled)).toBe(true);
    expect(root().querySelector('.presets [role="group"]')?.getAttribute('aria-busy')).toBe('true');
    await flush();
    expect(buttons[0].getAttribute('aria-pressed')).toBe('true');
    expect(buttons[0].disabled).toBe(false);
    expect(root().querySelector('.periods')).toBeNull();
  });
  it.each([
    ['EFFECTIVE', 'success'],
    ['PARTIALLY_EFFECTIVE', 'warning'],
    ['INEFFECTIVE', 'danger'],
    ['INSUFFICIENT_DATA', 'neutral'],
    ['preventive', 'info'],
    ['corrective', 'warning'],
  ])('maps the non-DEV category %s to %s without changing its count', async (value, tone) => {
    await open();
    await flush();
    expect(active().distribution([{ value, count: 2 }])).toEqual([
      { label: expect.any(String), count: 2, tone },
    ]);
    http.expectNone((r) => r.url === '/api/v1/analytics');
  });
  it('keeps the exact validated G301 context in the Maintenance URL without Analytics dates', async () => {
    await open();
    await flush();
    const data = structuredClone(analyticsFixture);
    data.scope = { company_id: 2, site_id: 3, equipment_id: 4 };
    const query = active().maintenanceContext(data);
    expect(
      TestBed.inject(Router).serializeUrl(
        TestBed.inject(Router).createUrlTree(['/maintenance'], { queryParams: query }),
      ),
    ).toBe('/maintenance?company_id=2&site_id=3&equipment_id=4');
    expect(query).not.toHaveProperty('start_time');
    expect(query).not.toHaveProperty('end_time');
  });
  it('preserves applied company/site/equipment through the real Maintenance route', async () => {
    await open();
    await flush();
    const site = root().querySelector<HTMLSelectElement>('#analytics-site')!;
    site.value = '1';
    site.dispatchEvent(new Event('change'));
    await settle();
    const equipment = root().querySelector<HTMLSelectElement>('#analytics-equipment')!;
    equipment.value = '1';
    equipment.dispatchEvent(new Event('change'));
    await settle();
    root().querySelector<HTMLButtonElement>('button[type="submit"]')!.click();
    await settle();
    await flush();
    const link = root().querySelector<HTMLAnchorElement>('a[routerlink="/maintenance"]')!;
    expect(TestBed.inject(Router).parseUrl(link.getAttribute('href')!).queryParams).toEqual({
      company_id: '1',
      site_id: '1',
      equipment_id: '1',
    });
    link.click();
    await settle();
    const company = {
      id: 1,
      name: 'Company',
      code: 'C',
      description: null,
      created_at: '',
      updated_at: '',
    };
    http
      .expectOne('/api/v1/companies?page=1&page_size=50')
      .flush({ items: [company], total: 1, page: 1, page_size: 50, pages: 1 });
    http.expectOne('/api/v1/equipments/1').flush({
      ...company,
      site_id: 1,
      equipment_type: 'pump',
      status: 'operational',
      criticality: 'high',
    });
    http.expectOne('/api/v1/sites/1').flush({ ...company, company_id: 1 });
    http.expectOne('/api/v1/companies/1').flush(company);
    await settle();
    for (const r of http.match((r) => r.url === '/api/v1/sites' || r.url === '/api/v1/equipments'))
      r.flush({ items: [], total: 0, page: 1, page_size: 50, pages: 0 });
    const list = http.expectOne((r) => r.url === '/api/v1/maintenance');
    expect(list.request.params.get('equipment_id')).toBe('1');
    list.flush({ items: [], total: 0, page: 1, page_size: 20, pages: 0 });
    await settle();
    for (const id of ['company', 'site', 'equipment'])
      expect(
        root().querySelector<HTMLSelectElement>('#maintenance-' + id)?.selectedOptions[0]
          .textContent,
      ).toContain('Company');
  });
  it.each(analyticsPermissions)(
    'rejects the actual route without %s before any business request',
    async (missing) => {
      auth.activeCompany.set({
        ...auth.activeCompany(),
        permissions: analyticsPermissions.filter((p) => p !== missing),
      });
      await open();
      expect(TestBed.inject(Router).url).toBe('/acces-refuse');
      http.expectNone((r) => r.url.startsWith('/api/v1/analytics'));
    },
  );
  it('cancels old company reads and does not retain foreign values', async () => {
    await open();
    const old = request();
    auth.activeCompany.set({
      companyId: 2,
      displayName: 'Other',
      permissions: [...analyticsPermissions],
    });
    await settle();
    expect(old.cancelled).toBe(true);
    http.expectNone((r) => r.url === '/api/v1/analytics');
    expect(root().textContent).not.toContain('Pump 1');
  });
});

describe('AN-01 DTO scope and business consistency', () => {
  const query = { start_time: '2026-12-12T00:00:00Z', end_time: '2026-12-13T00:00:00Z' };
  it('accepts the exact isolated backend contract without rounding its values', () => {
    const value = structuredClone(analyticsFixture);
    expect(parseAnalytics(value, 1, query)).toBe(value);
  });
  it.each(['scope', 'ratio', 'daily', 'outcome', 'mean'])(
    'rejects incoherent %s responses',
    (field) => {
      const v = structuredClone(analyticsFixture);
      if (field === 'scope') v.scope.company_id = 2;
      if (field === 'ratio') v.alerts.acknowledgement_ratio.percentage = 75;
      if (field === 'daily') v.alerts.daily = [];
      if (field === 'outcome') v.effectiveness.outcomes[0].count = 1;
      if (field === 'mean') v.maintenance.duration.value = NaN;
      expect(() => parseAnalytics(v, 1, query)).toThrow();
    },
  );
});
