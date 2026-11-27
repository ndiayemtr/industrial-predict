import { HttpBackend, HttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { inject } from '@angular/core';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree } from '@angular/router';
import { vi } from 'vitest';
import { appConfig } from '../../app.config';
import { PREPARATION_ROUTES } from '../../app.routes';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalAuthService } from './professional-auth.service';
import { professionalWorkspaceGuard } from './professional-workspace.guard';
import { MyAccessComponent } from './pages/my-access/my-access.component';
import { SidebarComponent } from '../../layout/sidebar/sidebar.component';
import { parseProfessionalAccess } from './professional-access.model';
import { captureRbac03Preview } from './testing/rbac03-ui-preview';

const ORIGIN = 'https://127.0.0.1:4443';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
const PROFILE = { userId: 17, displayName: null, companies: [
  { companyId: 101, displayName: null, permissions: ['companies:read', 'assets:read', 'measurements:read'] },
] };
const ACCESS = { userId: 17, companyId: 101, role: 'company_admin', permissions: ['companies:read'],
  scope: { companyId: 101, siteIds: null } };

describe('Mes accès in the existing professional application', () => {
  let http: HttpTestingController;
  let auth: ProfessionalAuthService;
  const token = 'A'.repeat(43);
  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin: ORIGIN }, open: vi.fn(),
        setTimeout: window.setTimeout.bind(window), clearTimeout: window.clearTimeout.bind(window),
        setInterval: window.setInterval.bind(window), clearInterval: window.clearInterval.bind(window) } },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
    ] });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    http = TestBed.inject(HttpTestingController); auth = TestBed.inject(ProfessionalAuthService);
    auth.initialize();
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    http.expectOne(ORIGIN + '/api/v1/auth/local/readiness').flush({ status: 'ready', profile: 'local-auth',
      bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS });
    TestBed.tick();
  });
  afterEach(() => { auth.reset(); http.verify(); vi.restoreAllMocks(); });
  function login(permissions = PROFILE.companies[0].permissions): void {
    auth.loginLocal('test@example.invalid', 'synthetic-password');
    http.expectOne(ORIGIN + '/api/v1/auth/local/login').flush({ token_type: 'Bearer', session_token: token,
      absolute_expires_at: new Date(Date.now() + 3600_000).toISOString() }, { headers: HEADERS });
    http.expectOne(ORIGIN + '/api/v1/auth/me').flush({ ...PROFILE,
      companies: [{ ...PROFILE.companies[0], permissions }] }, { headers: HEADERS });
    TestBed.tick();
  }
  function guard(url = '/mes-acces') {
    return TestBed.runInInjectionContext(() => professionalWorkspaceGuard({ data: {} } as ActivatedRouteSnapshot,
      { url } as RouterStateSnapshot));
  }
  it('uses the professional transport, bearer, selected company and exact received grants', () => {
    login();
    let result: unknown;
    auth.loadAccess().subscribe(value => result = value);
    const req = http.expectOne(ORIGIN + '/api/v1/auth/access');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + token);
    expect(req.request.headers.get('X-Company-ID')).toBe('101');
    expect(req.request.credentials).toBe('omit'); expect(req.request.cache).toBe('no-store');
    expect(req.request.redirect).toBe('error'); expect(req.request.transferCache).toBe(false);
    req.flush(ACCESS, { headers: HEADERS });
    expect(result).toEqual(ACCESS);
    expect((result as typeof ACCESS).permissions).not.toContain('companies:update');
  });
  it('renders loading, actual role, exact permission list and unknown site assignments', () => {
    login(); const fixture = TestBed.createComponent(MyAccessComponent); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Chargement de vos accès');
    http.expectOne(ORIGIN + '/api/v1/auth/access').flush(ACCESS, { headers: HEADERS }); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('company_admin');
    expect(fixture.nativeElement.textContent).toContain('Utilisateur nº 17');
    expect(fixture.nativeElement.textContent).toContain('Affectations de site non disponibles');
    expect([...fixture.nativeElement.querySelectorAll('[data-permission-code]')].map((n: HTMLElement) => n.textContent?.trim())).toEqual(['companies:read']);
    expect(fixture.nativeElement.textContent).toContain('Consulter les entreprises');
    expect(fixture.nativeElement.textContent).not.toContain('companies:update');
  });
  it('shows no implicit rights for a company admin with an empty effective grant list', () => {
    login(); const fixture = TestBed.createComponent(MyAccessComponent); fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/auth/access').flush({ ...ACCESS, permissions: [] }, { headers: HEADERS });
    fixture.detectChanges(); expect(fixture.nativeElement.textContent).toContain('Aucune permission accordée');
  });
  it.each([403, 503])('shows an access error and supports retry for %s', status => {
    login(); const fixture = TestBed.createComponent(MyAccessComponent); fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/auth/access').flush({}, { status, statusText: 'Refused' }); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain(status === 403 ? 'Vous ne pouvez pas' : 'indisponibles');
    fixture.componentInstance.refresh(); fixture.detectChanges();
    // A service error closes the qualified backend; a forbidden membership can be retried directly.
    if (status === 403) http.expectOne(ORIGIN + '/api/v1/auth/access').flush(ACCESS, { headers: HEADERS });
    fixture.detectChanges();
  });
  it('protects the route and rejects a foreign company without issuing an access request', () => {
    expect(guard() instanceof UrlTree).toBe(true);
    login(['companies:read']);
    expect(auth.activeCompany()).toBeNull();
    expect(guard()).toBe(true); // Consultation of one's own access does not require dashboard grants.
    expect(guard('/mes-acces?company_id=102') instanceof UrlTree).toBe(true);
    expect(guard('/mes-acces?company_id=101&company_id=101') instanceof UrlTree).toBe(true);
    http.expectNone(ORIGIN + '/api/v1/auth/access');
  });
  it('renders Mes accès for a session whose company has no grants', () => {
    login([]);
    expect(auth.authenticated()).toBe(true);
    expect(guard()).toBe(true);
    const fixture = TestBed.createComponent(MyAccessComponent); fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/auth/access')
      .flush({ ...ACCESS, role: 'reader', permissions: [] }, { headers: HEADERS });
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('reader');
    expect(fixture.nativeElement.querySelectorAll('[data-permission-code]')).toHaveLength(0);
    expect(guard('/equipments') instanceof UrlTree).toBe(true);
    expect(guard('/measurements') instanceof UrlTree).toBe(true);
    expect(guard('/utilisateurs') instanceof UrlTree).toBe(true);
    captureRbac03Preview('my-access-zero-permissions', fixture.nativeElement, true);
  });
  it('reuses the protected shell and exposes the Mes accès sidebar link', async () => {
    login();
    const shell = PREPARATION_ROUTES.find(route => route.path === '')!;
    expect(shell.canActivateChild).toEqual([professionalWorkspaceGuard]);
    const route = shell.children!.find(route => route.path === 'mes-acces')!;
    expect(await (route.loadComponent! as () => Promise<unknown>)()).toBe(MyAccessComponent);
    const fixture = TestBed.createComponent(SidebarComponent); fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('a[href="/mes-acces"]')?.textContent).toContain('Mes accès');
  }, 15000);
  it.each([{ ...ACCESS, userId: 18 }, { ...ACCESS, companyId: 102 },
    { ...ACCESS, role: '' }, { ...ACCESS, permissions: [''] },
    { ...ACCESS, scope: { companyId: 101, siteIds: [5] } }])('rejects an unverified response %o', value => {
    expect(() => parseProfessionalAccess(value, 17, 101)).toThrow();
  });
  it('expires the existing session on 401', () => {
    login(); auth.loadAccess().subscribe({ error: () => {} });
    http.expectOne(ORIGIN + '/api/v1/auth/access').flush({}, { status: 401, statusText: 'Expired' });
    expect(auth.state().status).toBe('expired');
  });
  it('displays all five granted permissions with French labels and technical identifiers', () => {
    login(); const fixture = TestBed.createComponent(MyAccessComponent); fixture.detectChanges();
    const permissions = ['assets:read', 'companies:read', 'companies:update', 'measurements:read', 'memberships:manage'];
    http.expectOne(ORIGIN + '/api/v1/auth/access').flush({ ...ACCESS, permissions }, { headers: HEADERS });
    fixture.detectChanges();
    expect([...fixture.nativeElement.querySelectorAll('[data-permission-code]')].map((n: HTMLElement) => n.textContent?.trim())).toEqual(permissions);
    for (const label of ['Consulter le parc industriel', 'Consulter les entreprises', 'Modifier les informations de l’entreprise',
      'Consulter les mesures', 'Gérer les appartenances à l’entreprise']) expect(fixture.nativeElement.textContent).toContain(label);
    expect(fixture.nativeElement.querySelectorAll('h2')).toHaveLength(6);
    expect(auth.canUpdateCompany(101)).toBe(false);
  });
  it('preserves an unknown role and permission as text without inventing a business label', () => {
    login(); const fixture = TestBed.createComponent(MyAccessComponent); fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/auth/access').flush({ ...ACCESS, role: 'future_role',
      permissions: ['companies:read', 'future:permission'] }, { headers: HEADERS }); fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[data-role-code]').textContent).toBe('future_role');
    expect(fixture.nativeElement.textContent).toContain('Rôle non référencé');
    expect([...fixture.nativeElement.querySelectorAll('[data-permission-code]')].map((n: HTMLElement) => n.textContent?.trim()))
      .toEqual(['companies:read', 'future:permission']);
    expect(fixture.nativeElement.textContent).toContain('Libellé non disponible');
    expect(auth.profile()?.companies[0].permissions).not.toContain('future:permission');
  });
  it('uses the existing company navigation when an authorized company is selected', () => {
    login(); const fixture = TestBed.createComponent(MyAccessComponent); fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/auth/access').flush(ACCESS, { headers: HEADERS }); fixture.detectChanges();
    fixture.componentInstance.selectCompany({ target: { value: '101' } } as unknown as Event);
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/mes-acces'], { queryParams: { company_id: 101 } });
    expect(guard('/mes-acces?company_id=101')).toBe(true);
  });
  it('refuses a late response after selecting a different authorized company', () => {
    login(); auth.refreshProfile();
    http.expectOne(ORIGIN + '/api/v1/auth/me').flush({ ...PROFILE, companies: [PROFILE.companies[0],
      { ...PROFILE.companies[0], companyId: 102 }] }, { headers: HEADERS });
    TestBed.tick(); expect(auth.selectAccessCompany(101)).toBe(true);
    let status = 0;
    auth.loadAccess().subscribe({ error: error => status = error.status });
    const pending = http.expectOne(ORIGIN + '/api/v1/auth/access');
    expect(auth.selectAccessCompany(102)).toBe(true);
    pending.flush(ACCESS, { headers: HEADERS });
    expect(status).toBe(403);
  });
});
