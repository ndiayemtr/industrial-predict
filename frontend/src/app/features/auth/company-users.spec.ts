import { HttpBackend, HttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { inject } from '@angular/core';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree } from '@angular/router';
import { vi } from 'vitest';
import { defer, of } from 'rxjs';
import { appConfig } from '../../app.config';
import { PREPARATION_ROUTES } from '../../app.routes';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalAuthService } from './professional-auth.service';
import { CompanyUsersComponent } from './pages/company-users/company-users.component';
import { SidebarComponent } from '../../layout/sidebar/sidebar.component';
import { professionalWorkspaceGuard } from './professional-workspace.guard';
import { parseCompanyUsers } from './company-users.model';

const ORIGIN = 'https://127.0.0.1:4443';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
const URL = ORIGIN + '/api/v1/professional/users?page=1&page_size=20';
const GRANTS = ['companies:read', 'assets:read', 'measurements:read', 'memberships:manage'];
const PAGE = { companyId: 101, items: [{ userId: 17, role: 'company_admin', accountState: 'active', membershipState: 'active' },
  { userId: 19, role: 'future_role', accountState: 'suspended', membershipState: 'inactive' }], total: 2, page: 1, page_size: 20, pages: 1 };

describe('Company users in the existing professional shell', () => {
  let http: HttpTestingController;
  let auth: ProfessionalAuthService;
  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin: ORIGIN }, open: vi.fn(),
        setTimeout: window.setTimeout.bind(window), clearTimeout: window.clearTimeout.bind(window),
        setInterval: window.setInterval.bind(window), clearInterval: window.clearInterval.bind(window) } },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
    ] });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    http = TestBed.inject(HttpTestingController); auth = TestBed.inject(ProfessionalAuthService); auth.initialize();
    // RBAC-02 cases keep invitation capability closed; dedicated invitation
    // tests exercise its transport, form and state changes separately.
    vi.spyOn(auth, 'invitation').mockImplementation(() => defer(() => of({
      companyId: auth.accessCompany()?.companyId ?? 101, available: false, roles: [],
    })));
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    http.expectOne(ORIGIN + '/api/v1/auth/local/readiness').flush({ status: 'ready', profile: 'local-auth',
      bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS }); TestBed.tick();
  });
  afterEach(() => { auth.reset(); http.verify(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
  function profile(permissions = GRANTS, two = false) {
    const company = { companyId: 101, displayName: null, permissions };
    http.expectOne(ORIGIN + '/api/v1/auth/me').flush({ userId: 17, displayName: null,
      companies: two ? [company, { ...company, companyId: 102 }] : [company] }, { headers: HEADERS }); TestBed.tick();
  }
  function login(permissions = GRANTS) {
    auth.loginLocal('fixture@example.invalid', 'synthetic-password');
    http.expectOne(ORIGIN + '/api/v1/auth/local/login').flush({ token_type: 'Bearer', session_token: 'A'.repeat(43),
      absolute_expires_at: new Date(Date.now() + 3600_000).toISOString() }, { headers: HEADERS }); profile(permissions);
  }
  function guard(url = '/utilisateurs') { return TestBed.runInInjectionContext(() =>
    professionalWorkspaceGuard({ data: {} } as ActivatedRouteSnapshot, { url } as RouterStateSnapshot)); }
  it('loads real API rows using the private bearer transport and renders roles and both defined statuses', () => {
    login(); const fixture = TestBed.createComponent(CompanyUsersComponent); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Chargement des utilisateurs');
    const request = http.expectOne(URL);
    expect(request.request.headers.get('Authorization')).toBe('Bearer ' + 'A'.repeat(43));
    expect(request.request.headers.get('X-Company-ID')).toBe('101');
    expect(request.request.credentials).toBe('omit'); expect(request.request.cache).toBe('no-store');
    request.flush(PAGE, { headers: HEADERS }); fixture.detectChanges();
    const text = fixture.nativeElement.textContent;
    for (const expected of ['Utilisateur nº 17', 'Administrateur d’entreprise', 'company_admin', 'future_role', 'Suspendu', 'Inactive', '2 résultat']) expect(text).toContain(expected);
    expect(fixture.nativeElement.querySelectorAll('tbody tr')).toHaveLength(2);
    expect(text).not.toMatch(/Inviter|Supprimer|Modifier le rôle/);
    expect(fixture.nativeElement.querySelector('.table-scroll').getAttribute('tabindex')).toBe('0');
  });
  it('shows an empty list', () => {
    login(); const fixture = TestBed.createComponent(CompanyUsersComponent); fixture.detectChanges();
    http.expectOne(URL).flush({ ...PAGE, items: [], total: 0, pages: 0 }, { headers: HEADERS }); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Aucun utilisateur');
  });
  it('keeps invitations unavailable without a qualified backend and offers no false creation action', () => {
    login(); const fixture = TestBed.createComponent(CompanyUsersComponent); fixture.detectChanges();
    http.expectOne(URL).flush(PAGE, { headers: HEADERS }); fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[data-testid="invitations-unavailable"]').textContent)
      .toContain('Invitations indisponibles');
    expect(fixture.nativeElement.querySelector('form')).toBeNull();
    expect(fixture.nativeElement.textContent).not.toContain('Inviter un collaborateur');
    expect(fixture.nativeElement.textContent).not.toContain('Invitation envoyée');
  });
  it('keeps all table fields and keyboard scrolling available at a mobile viewport', () => {
    vi.stubGlobal('innerWidth', 375);
    login(); const fixture = TestBed.createComponent(CompanyUsersComponent); fixture.detectChanges();
    http.expectOne(URL).flush(PAGE, { headers: HEADERS }); fixture.detectChanges();
    const region = fixture.nativeElement.querySelector('[role="region"]');
    expect(region.getAttribute('tabindex')).toBe('0');
    expect(fixture.nativeElement.querySelectorAll('thead th')).toHaveLength(4);
    expect(fixture.nativeElement.querySelectorAll('tbody tr')).toHaveLength(2);
    expect(fixture.nativeElement.querySelector('caption').textContent).toContain('101');
  });
  it.each([401, 403, 503])('shows a safe error for %s', status => {
    login(); const fixture = TestBed.createComponent(CompanyUsersComponent); fixture.detectChanges();
    http.expectOne(URL).flush({}, { status, statusText: 'Refused' }); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Utilisateurs non disponibles');
    expect(fixture.nativeElement.querySelector('table')).toBeNull();
    if (status === 401) expect(auth.authenticated()).toBe(false);
  });
  it('requires the explicit grant for the menu, guard and transport, without relying on a role name', () => {
    expect(guard() instanceof UrlTree).toBe(true); login(GRANTS.filter(p => p !== 'memberships:manage'));
    expect(guard() instanceof UrlTree).toBe(true);
    const fixture = TestBed.createComponent(SidebarComponent); fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('a[href="/utilisateurs"]')).toBeNull();
    let status = 0; auth.loadCompanyUsers().subscribe({ error: e => status = e.status }); expect(status).toBe(403); http.expectNone(URL);
    auth.invitation('readiness').subscribe({ error: e => status = e.status });
    expect(status).toBe(403);
    http.expectNone(ORIGIN + '/api/v1/professional/invitations/readiness');
    auth.refreshProfile(); profile(); fixture.detectChanges();
    expect(guard()).toBe(true); expect(fixture.nativeElement.querySelector('a[href="/utilisateurs"]')?.textContent).toContain('Utilisateurs');
    expect(guard('/utilisateurs?company_id=999') instanceof UrlTree).toBe(true);
    expect(PREPARATION_ROUTES.find(r => r.path === '')?.children?.find(r => r.path === 'utilisateurs')?.loadComponent).toBeDefined();
  });
  it('refreshes and paginates with a bounded page size', () => {
    login(); const fixture = TestBed.createComponent(CompanyUsersComponent); fixture.detectChanges();
    http.expectOne(URL).flush({ ...PAGE, total: 21, pages: 2 }, { headers: HEADERS }); fixture.detectChanges();
    fixture.componentInstance.goPage(2); fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/professional/users?page=2&page_size=20').flush({ ...PAGE, page: 2, items: [PAGE.items[0]], total: 21, pages: 2 }, { headers: HEADERS }); fixture.detectChanges();
    fixture.componentInstance.refresh(); fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/professional/users?page=2&page_size=20').flush({ ...PAGE, page: 2, items: [PAGE.items[0]], total: 21, pages: 2 }, { headers: HEADERS }); fixture.detectChanges();
  });
  it('cancels the previous company view and scopes the next request after context changes', () => {
    login(); auth.refreshProfile(); profile(GRANTS, true); auth.selectAccessCompany(101);
    const fixture = TestBed.createComponent(CompanyUsersComponent); fixture.detectChanges();
    const previous = http.expectOne(URL); expect(auth.selectAccessCompany(102)).toBe(true); fixture.detectChanges();
    expect(previous.cancelled).toBe(true);
    const next = http.expectOne(URL); expect(next.request.headers.get('X-Company-ID')).toBe('102');
    next.flush({ ...PAGE, companyId: 102, items: [PAGE.items[0]], total: 1 }, { headers: HEADERS }); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Entreprise nº 102');
    expect(fixture.nativeElement.textContent).not.toContain('Utilisateur nº 19');
  });
  it.each([{ ...PAGE, companyId: 102 }, { ...PAGE, items: [{ ...PAGE.items[0], email: 'private@example.invalid' }] },
    { ...PAGE, items: [{ ...PAGE.items[0], accountState: 'invented' }] }])('rejects inconsistent or sensitive DTOs', value => {
    expect(() => parseCompanyUsers(value, 101, 1)).toThrow();
  });
});
