import { HttpBackend, HttpClient } from '@angular/common/http';
import { NbToastrService } from '@nebular/theme';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, UrlTree, ActivatedRouteSnapshot, RouterStateSnapshot } from '@angular/router';
import { inject } from '@angular/core';
import { professionalWorkspaceGuard } from './professional-workspace.guard';
import { professionalDashboardGuard } from './professional-dashboard.guard';
import { PREPARATION_ROUTES, routes } from '../../app.routes';
import { ShellComponent } from '../../layout/shell/shell.component';
import { DashboardComponent } from '../dashboard/pages/dashboard/dashboard.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { DashboardFiltersComponent } from '../dashboard/components/dashboard-filters/dashboard-filters.component';
import { emptyDashboardResponse } from '../dashboard/testing/dashboard-testing';
import { By } from '@angular/platform-browser';
import { SidebarComponent } from '../../layout/sidebar/sidebar.component';
import { RouterTestingHarness } from '@angular/router/testing';
import { vi } from 'vitest';
import { appConfig } from '../../app.config';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalAuthService } from './professional-auth.service';
import { ProfessionalLoginComponent } from './pages/professional-login/professional-login.component';

const ORIGIN = 'https://127.0.0.1:4443';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
const PROFILE = { userId: 17, displayName: null, companies: [
  { companyId: 101, displayName: null, permissions: ['companies:read', 'assets:read', 'measurements:read'] },
] };

describe('Local password in the existing professional Angular application', () => {
  let http: HttpTestingController;
  let auth: ProfessionalAuthService;
  let browser: Window;
  let password: string;
  let token: string;
  beforeEach(() => {
    vi.useFakeTimers();
    password = crypto.randomUUID();
    token = btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(32))))
      .replace(/=/g, '').replace(/\+/g, '-').replace(/\//g, '_');
    browser = { location: { origin: ORIGIN }, open: vi.fn(() => null),
      setTimeout: window.setTimeout.bind(window), clearTimeout: window.clearTimeout.bind(window),
      setInterval: window.setInterval.bind(window), clearInterval: window.clearInterval.bind(window),
    } as unknown as Window;
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: browser },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
      { provide: NbToastrService, useValue: { success: vi.fn() } },
    ] });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    http = TestBed.inject(HttpTestingController);
    auth = TestBed.inject(ProfessionalAuthService);
  });
  afterEach(() => { auth.reset(); http.verify(); vi.restoreAllMocks(); vi.useRealTimers(); });
  function ready(): void {
    auth.initialize();
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Google unavailable' });
    const req = http.expectOne(ORIGIN + '/api/v1/auth/local/readiness');
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({ status: 'ready', profile: 'local-auth', bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS });
    TestBed.tick();
  }
  function issued(value: Record<string, unknown> = { token_type: 'Bearer', session_token: token,
    absolute_expires_at: new Date(Date.now() + 3600_000).toISOString() }): void {
    const req = http.expectOne(ORIGIN + '/api/v1/auth/local/login');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ email: 'pilot@example.invalid', password });
    expect(req.request.headers.has('Authorization')).toBe(false);
    expect(req.request.credentials).toBe('omit'); expect(req.request.redirect).toBe('error');
    expect(req.request.cache).toBe('no-store'); expect(req.request.transferCache).toBe(false);
    req.flush(value, { headers: HEADERS });
  }
  function me(profile = PROFILE): void {
    const req = http.expectOne(ORIGIN + '/api/v1/auth/me');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + token);
    req.flush(profile, { headers: HEADERS }); TestBed.tick();
  }
  it('requires the explicit grant and scopes PATCH transport to the active company', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    expect(auth.canUpdateCompany(101)).toBe(false);
    let status = 0;
    TestBed.inject(HttpClient).patch('/api/v1/companies/101', { name: 'Denied' }).subscribe({ error: e => status = e.status });
    expect(status).toBe(403); http.expectNone(r => r.method === 'PATCH');
    expect(workspace('/companies/101/edit') instanceof UrlTree).toBe(true);
    expect(workspace('/companies/new') instanceof UrlTree).toBe(true);
    auth.refreshProfile();
    me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], permissions: [...PROFILE.companies[0].permissions, 'companies:update'] }] });
    expect(auth.canUpdateCompany(101)).toBe(true);
    expect(auth.canUpdateCompany(102)).toBe(false);
    expect(workspace('/companies/101/edit')).toBe(true);
    expect(workspace('/companies/102/edit') instanceof UrlTree).toBe(true);
    expect(workspace('/companies/new') instanceof UrlTree).toBe(true);
    TestBed.inject(HttpClient).patch('/api/v1/companies/102', {}).subscribe({ error: e => status = e.status });
    expect(status).toBe(403); http.expectNone(r => r.method === 'PATCH');
    TestBed.inject(HttpClient).patch('/api/v1/companies/101', { name: 'Changed' }).subscribe();
    const req = http.expectOne(ORIGIN + '/api/v1/companies/101');
    expect(req.request.method).toBe('PATCH'); expect(req.request.body).toEqual({ name: 'Changed' });
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + token);
    expect(req.request.headers.get('X-Company-ID')).toBe('101');
    expect(req.request.credentials).toBe('omit'); expect(req.request.redirect).toBe('error');
    req.flush({ id: 101, name: 'Changed' }, { headers: HEADERS });
  });

  it.each([403, 409, 422, 401])('preserves a PATCH refusal %s and expires a rejected session', status => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], permissions: [...PROFILE.companies[0].permissions, 'companies:update'] }] });
    let result = 0;
    TestBed.inject(HttpClient).patch('/api/v1/companies/101', { name: 'Changed' }).subscribe({ error: e => result = e.status });
    http.expectOne(ORIGIN + '/api/v1/companies/101').flush({}, { status, statusText: 'Refused' });
    expect(result).toBe(status);
    expect(auth.state().status).toBe(status === 401 ? 'expired' : 'authenticated');
  });
  it('submits the real login form, erases its password, loads server permissions and uses existing logout', () => {
    vi.useRealTimers();
    const writes = vi.spyOn(Storage.prototype, 'setItem');
    const fixture = TestBed.createComponent(ProfessionalLoginComponent);
    fixture.detectChanges(); ready(); fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.querySelector('#local-password')?.getAttribute('autocomplete')).toBe('current-password');
    expect(root.textContent).toContain('Continuer avec Google');
    fixture.componentInstance.email.setValue('pilot@example.invalid');
    fixture.componentInstance.password.setValue(password); fixture.detectChanges();
    root.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
    expect(auth.message()).toBe('Vérification de vos identifiants…');
    expect(fixture.componentInstance.password.value).toBe('');
    issued(); expect(auth.authenticated()).toBe(false); me();
    expect(auth.profile()?.companies[0].companyId).toBe(101);
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/entreprises', 101, 'dashboard']);
    expect(browser.open).not.toHaveBeenCalled(); expect(writes).not.toHaveBeenCalled();
    auth.logout(); expect(auth.profile()).toBeNull();
    const logout = http.expectOne(ORIGIN + '/api/v1/auth/logout');
    expect(logout.request.headers.get('Authorization')).toBe('Bearer ' + token);
    logout.flush(null, { status: 204, statusText: 'No Content', headers: HEADERS });
    expect(auth.state()).toEqual({ status: 'anonymous', reason: 'signed-out' });
    fixture.destroy();
  });
  it.each([401, 403, 429, 503])('keeps the session closed on login refusal %s', status => {
    ready(); auth.loginLocal('pilot@example.invalid', password);
    http.expectOne(ORIGIN + '/api/v1/auth/local/login').flush({ privateDetail: password }, { status, statusText: 'Denied' });
    expect(auth.authenticated()).toBe(false); expect(auth.profile()).toBeNull();
    expect(auth.message()).not.toContain(password);
    expect(auth.state().status).toBe(status === 429 || status === 503 ? 'error' : 'denied');
    http.expectNone(ORIGIN + '/api/v1/auth/me');
  });
  it('rejects a DEV credential instead of passing it to professional /me', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password);
    issued({ token_type: 'Bearer', session_token: 'dev-users-v1.' + token,
      absolute_expires_at: new Date(Date.now() + 3600_000).toISOString() });
    expect(auth.state()).toEqual({ status: 'error', reason: 'invalid-response' });
    http.expectNone(ORIGIN + '/api/v1/auth/me');
  });
  it('uses existing expiry and clears the profile after a local login', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    vi.advanceTimersByTime(3600_001);
    expect(auth.state()).toEqual({ status: 'expired' }); expect(auth.profile()).toBeNull();
  });
  it('cancels an in-flight local login without accepting a late session', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password);
    const req = http.expectOne(ORIGIN + '/api/v1/auth/local/login');
    auth.cancelLogin(); expect(req.cancelled).toBe(true); expect(auth.profile()).toBeNull();
  });
  it('does not enable local login before server qualification', () => {
    auth.initialize();
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Google unavailable' });
    auth.loginLocal('pilot@example.invalid', password);
    http.expectNone(ORIGIN + '/api/v1/auth/local/login');
    http.expectOne(ORIGIN + '/api/v1/auth/local/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    TestBed.tick(); expect(auth.canStartLocal()).toBe(false);
  });
  it('keeps Google available independently when local qualification fails', () => {
    auth.initialize();
    http.expectOne(ORIGIN + '/api/v1/auth/local/readiness').flush({}, { status: 503, statusText: 'Local unavailable' });
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({ status: 'ready', profile: 'professional-dashboard', bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS });
    TestBed.tick();
    expect(auth.canStart()).toBe(true); expect(auth.canStartLocal()).toBe(false);
  });

  it('reuses the original shell and feature route objects around the authenticated Dashboard', async () => {
    ready();
    const shell = PREPARATION_ROUTES[1];
    expect(await (shell.loadComponent! as () => Promise<unknown>)()).toBe(ShellComponent);
    for (const path of ['companies', 'sites', 'equipments', 'sensors', 'measurements', 'maintenance']) {
      expect(shell.children!.find(r => r.path === path)?.loadChildren).toBe(routes[0].children!.find(r => r.path === path)?.loadChildren);
      expect(shell.children!.find(r => r.path === path)?.runGuardsAndResolvers).toBe('paramsOrQueryParamsChange');
    }
    expect(shell.canActivateChild).toEqual([professionalWorkspaceGuard]);
    expect(await (shell.children![0].loadComponent! as () => Promise<unknown>)()).toBe(DashboardComponent);
    expect(shell.children![0].canActivate).toEqual([professionalDashboardGuard]);
  });
  function workspace(url: string, data = {}) {
    return TestBed.runInInjectionContext(() => professionalWorkspaceGuard({ data } as ActivatedRouteSnapshot,
      { url } as RouterStateSnapshot));
  }
  it('guards anonymous and write URLs and builds navigation from company permissions', () => {
    ready(); expect(workspace('/equipments') instanceof UrlTree).toBe(true);
    auth.loginLocal('pilot@example.invalid', password); issued(); me();
    expect(auth.activeCompany()?.companyId).toBe(101);
    expect(auth.selectCompany(102)).toBe(false);
    expect(TestBed.inject(Router).serializeUrl(workspace('/equipments') as UrlTree)).toBe('/equipments?company_id=101');
    expect(workspace('/equipments/7')).toBe(true);
    expect(workspace('/equipments/new') instanceof UrlTree).toBe(true);
    expect(workspace('/equipments/7/edit') instanceof UrlTree).toBe(true);
    const sidebar = TestBed.runInInjectionContext(() => new SidebarComponent());
    expect(sidebar.items().find(i => i.id === 'dashboard')).toMatchObject({ path: '/entreprises/101/dashboard' });
    expect(sidebar.items().find(i => i.id === 'equipments')?.status).toBe('available');
    auth.reset(); expect(workspace('/equipments') instanceof UrlTree).toBe(true);
  });
  it('routes existing business HTTP through request-local authenticated transport and closes on expiry', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    let items: unknown;
    TestBed.inject(HttpClient).get('/api/v1/equipments', { params: { company_id: 101 } }).subscribe(value => items = value);
    const req = http.expectOne(ORIGIN + '/api/v1/equipments?company_id=101');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + token);
    expect(req.request.headers.get('X-Company-ID')).toBe('101');
    expect(req.request.credentials).toBe('omit'); expect(req.request.redirect).toBe('error');
    req.flush({ items: [] }, { headers: HEADERS }); expect(items).toEqual({ items: [] });
    let status = 0;
    TestBed.inject(HttpClient).post('/api/v1/equipments', {}).subscribe({ error: e => status = e.status });
    expect(status).toBe(403); http.expectNone('/api/v1/equipments');
    TestBed.inject(HttpClient).get('/api/v1/companies').subscribe({ error: e => status = e.status });
    http.expectOne(ORIGIN + '/api/v1/companies').flush({}, { status: 401, statusText: 'Expired' });
    expect(status).toBe(401); expect(auth.state().status).toBe('expired'); expect(auth.activeCompany()).toBeNull();
  });
  it('never attaches a session to external or unrelated HTTP requests', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    TestBed.inject(HttpClient).get('https://elsewhere.invalid/api/v1/companies').subscribe();
    const req = http.expectOne('https://elsewhere.invalid/api/v1/companies');
    expect(req.request.headers.has('Authorization')).toBe(false); expect(req.request.headers.has('X-Company-ID')).toBe(false);
    req.flush({});
  });

  it('opens the original Dashboard with its filters, six KPIs and existing professional transport', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    const fixture = TestBed.createComponent(DashboardComponent);
    fixture.detectChanges();
    const page = (items: unknown[]) => ({ items, total: items.length, page: 1, page_size: 50, pages: items.length ? 1 : 0 });
    http.expectOne(r => new URL(r.url).pathname === '/api/v1/companies').flush(page([
      { id: 101, name: 'Entreprise autorisée', code: 'C101' },
    ]), { headers: HEADERS });
    fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    http.expectOne(r => new URL(r.url).pathname === '/api/v1/sites').flush(page([
      { id: 5, company_id: 101, name: 'Site autorisé', code: 'S5' },
    ]), { headers: HEADERS });
    fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    const req = http.expectOne(r => r.url.startsWith(ORIGIN + '/api/v1/dashboard?'));
    expect(new URL(req.request.url).searchParams.get('company_id')).toBe('101');
    expect(req.request.headers.get('X-Company-ID')).toBe('101');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + token);
    const response = emptyDashboardResponse(); response.scope.company_id = 101; response.assets.sites = 1;
    req.flush(response, { headers: HEADERS }); fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.querySelectorAll('app-dashboard-filters')).toHaveLength(1);
    expect(root.querySelectorAll('.results-ready .kpi-grid app-dashboard-kpi-card')).toHaveLength(6);
    expect(root.querySelector('.result-metadata')?.textContent).toContain('Entreprise autorisée');
    expect(root.querySelector('.professional-page')).toBeNull();
    expect((root.querySelector('.page-header-actions') as HTMLElement).hidden).toBe(false);
    const filters = fixture.debugElement.query(By.directive(DashboardFiltersComponent)).componentInstance as DashboardFiltersComponent;
    expect(filters.form.controls.company_id.value).toBe(101);
    fixture.destroy();
  });

  it('reuses the header profile slot and preserves a logout action in the mobile session group', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    const fixture = TestBed.createComponent(HeaderComponent);
    fixture.componentRef.setInput('sidebarState', 'expanded');
    fixture.componentRef.setInput('sidebarTag', 'main');
    fixture.componentRef.setInput('sidebarId', 'shell-sidebar');
    fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.querySelector('.header-actions.has-session')).not.toBeNull();
    expect(root.textContent).toContain('Entreprise nº101');
    expect(root.textContent).not.toContain('Profil utilisateur');
    const logout = [...root.querySelectorAll('button')].find(button => button.textContent?.includes('Se déconnecter'))!;
    logout.click();
    expect(auth.authenticated()).toBe(false);
    http.expectOne(ORIGIN + '/api/v1/auth/logout').flush(null, { status: 204, statusText: 'No Content', headers: HEADERS });
    fixture.destroy();
  });

  it('preserves detail query parameters and fragments and explicitly refuses foreign scope', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    for (const module of ['equipments', 'sensors', 'measurements']) {
      expect(workspace(`/${module}/13?company_id=101&site_id=9&equipment_id=12&page=2&search=groupe#results`)).toBe(true);
      const denied = workspace(`/${module}/13?company_id=102&site_id=9`) as UrlTree;
      expect(TestBed.inject(Router).serializeUrl(denied)).toBe('/acces-refuse');
    }
    for (const module of ['sites', 'equipments', 'sensors', 'measurements', 'maintenance']) {
      const preset = workspace(`/${module}?page=2&search=groupe#results`) as UrlTree;
      expect(preset.queryParams).toEqual({ page: '2', search: 'groupe', company_id: 101 });
      expect(preset.fragment).toBe('results');
      expect(workspace(`/${module}?company_id=101&page=2&search=groupe#results`)).toBe(true);
    }
    expect(workspace('/inconnu', { isNotFound: true })).toBe(true);
    expect(workspace('/acces-refuse', { accessDenied: true })).toBe(true);
    http.expectNone(r => r.url.includes('/equipments'));
  });

  it('offers only companies from authenticated memberships and switches on an explicit company query', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    me({ ...PROFILE, companies: [PROFILE.companies[0], { ...PROFILE.companies[0], companyId: 102 }] });
    expect(auth.selectCompany(101)).toBe(true);
    let page: any;
    TestBed.inject(HttpClient).get('/api/v1/companies', { params: { page: 1, page_size: 50 } }).subscribe(body => page = body);
    const requests = http.match(r => new URL(r.url).pathname === '/api/v1/companies');
    expect(requests).toHaveLength(2);
    for (const req of requests) {
      const id = Number(req.request.headers.get('X-Company-ID'));
      expect([101, 102]).toContain(id);
      req.flush({ items: [{ id, name: 'Company ' + id, code: 'C' + id }], total: 1, page: 1, page_size: 1, pages: 1 }, { headers: HEADERS });
    }
    expect(page.items.map((company: any) => company.id)).toEqual([101, 102]);
    expect(workspace('/sites?company_id=102&page=1')).toBe(true);
    expect(auth.activeCompany()?.companyId).toBe(102);
    TestBed.inject(HttpClient).get('/api/v1/sites', { params: { company_id: 102 } }).subscribe();
    const sites = http.expectOne(ORIGIN + '/api/v1/sites?company_id=102');
    expect(sites.request.headers.get('X-Company-ID')).toBe('102');
    sites.flush({ items: [], total: 0, page: 1, page_size: 20, pages: 0 }, { headers: HEADERS });
    expect(TestBed.inject(Router).serializeUrl(workspace('/sites?company_id=103') as UrlTree)).toBe('/acces-refuse');
    expect(auth.activeCompany()?.companyId).toBe(102);
  });

  it.each([
    ['equipments', 12, 'equipment', 'company_id=2&site_id=9&page=1&page_size=20&search=groupe'],
    ['sensors', 17, 'sensor', 'company_id=2&site_id=9&equipment_id=12&page=1&page_size=20&search=temperature'],
    ['measurements', 13, 'measurement', 'company_id=2&site_id=9&equipment_id=12&sensor_id=17&page=1&page_size=20&quality=good'],
  ])('restores authenticated %s list → existing detail → return with the original context', async (module, id, singular, query) => {
    vi.useRealTimers();
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], companyId: 2 }] });
    vi.mocked(TestBed.inject(Router).navigate).mockRestore();
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const common = { description: null, created_at: '2026-01-01T00:00:00', updated_at: '2026-01-01T00:00:00' };
    const company = { ...common, id: 2, name: 'Company 2', code: 'C2' };
    const site = { ...common, id: 9, company_id: 2, name: 'Site', code: 'S9' };
    const equipment = { ...common, id: 12, site_id: 9, name: 'Groupe', code: 'E12', equipment_type: 'generator', status: 'operational', criticality: 'low' };
    const sensor = { ...common, id: 17, equipment_id: 12, name: 'Temperature', code: 'T17', sensor_type: 'temperature', unit: 'C', status: 'active' };
    const measurement = { id: 13, sensor_id: 17, timestamp: '2026-10-01T08:00:00Z', value: 72, quality: 'good' };
    const rows: Record<string, any> = { companies: company, sites: site, equipments: equipment, sensors: sensor, measurements: measurement };
    const router = TestBed.inject(Router);
    const harness = await RouterTestingHarness.create('/' + module + '?' + query);
    async function flushReads() {
      for (let attempt = 0; attempt < 16; attempt++) {
        harness.fixture.detectChanges(); TestBed.tick();
        const requests = http.match(r => r.url.startsWith(ORIGIN + '/api/v1/'));
        if (!requests.length) break;
        for (const req of requests) {
          const url = new URL(req.request.url);
          const parts = url.pathname.split('/').filter(Boolean);
          const row = rows[parts[2]];
          expect(row).toBeDefined();
          expect(req.request.headers.get('X-Company-ID')).toBe('2');
          if (parts.length === 4) req.flush(row, { headers: HEADERS });
          else req.flush({ items: [row], total: 1, pages: 1, page: Number(url.searchParams.get('page') ?? 1),
            page_size: Number(url.searchParams.get('page_size') ?? 20) }, { headers: HEADERS });
        }
      }
      harness.fixture.detectChanges();
      await harness.fixture.whenStable();
    }
    await flushReads();
    const listUrl = router.url;
    const link = harness.routeNativeElement!.querySelector<HTMLAnchorElement>(`a[href^="/${module}/${id}?"]`)!;
    expect(link).not.toBeNull();
    await harness.navigateByUrl(link.getAttribute('href')!); await flushReads();
    expect(harness.routeNativeElement!.querySelector(`app-${singular}-detail`)).not.toBeNull();
    expect(router.url).toContain('/' + module + '/' + id + '?');
    const back = harness.routeNativeElement!.querySelector<HTMLAnchorElement>('.' + singular + '-back')!;
    expect(back.closest('[inert]')).toBeNull();
    expect(back.getAttribute('href')).toBe(listUrl);
    if (singular === 'company') expect(harness.routeNativeElement!.querySelector<HTMLButtonElement>('button.company-edit')?.disabled).toBe(true);
    else if (singular !== 'measurement') expect(harness.routeNativeElement!.querySelector('.' + singular + '-edit')?.closest('[inert]')).not.toBeNull();
    await harness.navigateByUrl(back.getAttribute('href')!); await flushReads();
    expect(router.url).toBe(listUrl);
  }, 15_000);

  it('renders the existing error page for unknown routes and denied operations without a Dashboard redirect', async () => {
    vi.useRealTimers(); ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    vi.mocked(TestBed.inject(Router).navigate).mockRestore();
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const harness = await RouterTestingHarness.create('/route-inconnue');
    expect(TestBed.inject(Router).url).toBe('/route-inconnue');
    expect(harness.routeNativeElement!.textContent).toContain('404');
    await harness.navigateByUrl('/equipments/new');
    expect(TestBed.inject(Router).url).toBe('/acces-refuse');
    expect(harness.routeNativeElement!.textContent).toContain('403');
    http.expectNone(r => r.url.includes('/equipments'));
  }, 10_000);

  it('keeps the existing detail error on a scoped 404 without clearing the valid session', async () => {
    vi.useRealTimers(); ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    vi.mocked(TestBed.inject(Router).navigate).mockRestore();
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const harness = await RouterTestingHarness.create('/equipments/999?company_id=101&site_id=9&search=groupe');
    const req = http.expectOne(ORIGIN + '/api/v1/equipments/999');
    expect(req.request.headers.get('X-Company-ID')).toBe('101');
    req.flush({ privateDetail: 'must not be reflected' }, { status: 404, statusText: 'Not Found' });
    harness.fixture.detectChanges(); TestBed.tick();
    expect(TestBed.inject(Router).url).toBe('/equipments/999?company_id=101&site_id=9&search=groupe');
    expect(auth.authenticated()).toBe(true);
    expect(auth.backendReady()).toBe(true);
    expect(harness.routeNativeElement!.querySelector('app-error-state')).not.toBeNull();
    expect(harness.routeNativeElement!.textContent).not.toContain('must not be reflected');
  }, 10_000);

});
