import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { ActivatedRouteSnapshot, provideRouter, Router, RouterStateSnapshot, UrlTree } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { Subject } from 'rxjs';
import { vi } from 'vitest';
import { AUTH_DEPLOYMENT } from './auth-deployment.b2b-dashboard';
import { dashboardDeployment, ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { B2B_BROWSER_BRIDGE, DASHBOARD_PERMISSIONS, PROFESSIONAL_AUTH_BACKEND, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalAuthService } from './professional-auth.service';
import { professionalDashboardGuard } from './professional-dashboard.guard';
import { ProfessionalLoginComponent } from './pages/professional-login/professional-login.component';
import { ProfessionalDashboardComponent } from '../dashboard/pages/professional-dashboard.component';
import { DashboardRead } from '../dashboard/models/dashboard.model';
import { emptyDashboardResponse } from '../dashboard/testing/dashboard-testing';

const TOKEN = 'A'.repeat(43); // Automated test fixture exclusively.
const ORIGIN = 'https://localhost:4443';

describe('Professional Dashboard, synthetic OIDC delivery and server profile only', () => {
  let auth: ProfessionalAuthService;
  let profile: Subject<unknown>;
  let dashboard: Subject<DashboardRead>;
  let ready: ReturnType<typeof signal<boolean>>;
  let backend: { loadProfile: ReturnType<typeof vi.fn>; loadDashboard: ReturnType<typeof vi.fn>; revokeSession: ReturnType<typeof vi.fn> };
  let listeners: Set<(event: MessageEvent) => void>;
  let popup: Window;

  beforeEach(() => {
    ready = signal(true);
    profile = new Subject(); dashboard = new Subject(); listeners = new Set();
    popup = { closed: false, close: vi.fn() } as unknown as Window;
    backend = { loadProfile: vi.fn(() => profile), loadDashboard: vi.fn(() => dashboard), revokeSession: vi.fn(() => new Subject()) };
    const browser = { location: { origin: ORIGIN }, open: vi.fn(() => popup),
      addEventListener: (_: string, fn: (event: MessageEvent) => void) => listeners.add(fn),
      removeEventListener: (_: string, fn: (event: MessageEvent) => void) => listeners.delete(fn),
      setTimeout: window.setTimeout.bind(window), clearTimeout: window.clearTimeout.bind(window),
      setInterval: window.setInterval.bind(window), clearInterval: window.clearInterval.bind(window),
    };
    TestBed.configureTestingModule({ providers: [
      provideRouter([{ path: 'entreprises/:companyId/dashboard', component: ProfessionalDashboardComponent,
        canActivate: [professionalDashboardGuard] }, { path: 'connexion', children: [] }]),
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: browser },
      { provide: PROFESSIONAL_AUTH_BACKEND, useValue: { ...backend, bridgeVersion: B2B_BROWSER_BRIDGE, ready } },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
    ] });
    auth = TestBed.inject(ProfessionalAuthService);
    auth.initialize();
  });
  afterEach(() => { auth.reset(); vi.restoreAllMocks(); });

  function delivery(): void {
    auth.login();
    const event = { origin: ORIGIN, source: popup, ports: [], data: { kind: B2B_BROWSER_BRIDGE,
      token_type: 'Bearer', session_token: TOKEN, absolute_expires_at: new Date(Date.now() + 3600_000).toISOString() } } as unknown as MessageEvent;
    [...listeners].forEach(fn => fn(event));
  }
  function authenticated(permissions: readonly string[] = DASHBOARD_PERMISSIONS): void {
    delivery();
    profile.next({ userId: 17, displayName: null, companies: [{ companyId: 2, displayName: null, permissions }] });
  }
  function allowed(id: string): boolean | UrlTree {
    return TestBed.runInInjectionContext(() => professionalDashboardGuard({
      paramMap: { get: () => id },
    } as unknown as ActivatedRouteSnapshot, {} as RouterStateSnapshot)) as boolean | UrlTree;
  }

  it('does not grant access from the popup delivery alone', () => {
    delivery();
    expect(auth.authenticated()).toBe(false);
    expect(allowed('2')).toBeInstanceOf(UrlTree);
    expect(backend.loadDashboard).not.toHaveBeenCalled();
  });
  it('opens the only authorized Dashboard after /me, never from the callback alone', () => {
    const navigation = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    TestBed.runInInjectionContext(() => new ProfessionalLoginComponent());
    delivery(); TestBed.tick();
    expect(navigation).not.toHaveBeenCalled();
    profile.next({ userId: 17, displayName: null, companies: [{ companyId: 2, displayName: null,
      permissions: [...DASHBOARD_PERMISSIONS] }] });
    TestBed.tick();
    expect(navigation).toHaveBeenCalledExactlyOnceWith(['/entreprises', 2, 'dashboard'], { replaceUrl: true });
  });
  it('requires every stored read grant and refuses foreign companies', () => {
    authenticated();
    expect(allowed('2')).toBe(true);
    for (const id of ['3', '0', '-2', '02', '9007199254740992']) expect(allowed(id)).toBeInstanceOf(UrlTree);
    let code = 0;
    auth.loadDashboard(3, 'start', 'end').subscribe({ error: e => code = e.status });
    expect(code).toBe(403); expect(backend.loadDashboard).not.toHaveBeenCalled();
  });
  it('denies a reader without all required explicit grants', () => {
    authenticated(['companies:read', 'assets:read']);
    expect(allowed('2')).toBeInstanceOf(UrlTree);
  });
  it.each([401, 403])('refuses an unknown or suspended identity (%s)', status => {
    delivery(); profile.error(new HttpErrorResponse({ status }));
    expect(auth.profile()).toBeNull(); expect(allowed('2')).toBeInstanceOf(UrlTree);
  });
  it('clears access immediately after a server revocation response', () => {
    authenticated();
    auth.loadDashboard(2, 'start', 'end').subscribe({ error: () => {} });
    dashboard.error(new HttpErrorResponse({ status: 403 }));
    expect(auth.profile()).toBeNull(); expect(allowed('2')).toBeInstanceOf(UrlTree);
  });
  it('renders only the authorized Dashboard, cancels and clears it on logout', async () => {
    authenticated();
    const harness = await RouterTestingHarness.create('/entreprises/2/dashboard');
    harness.detectChanges();
    expect(backend.loadDashboard).toHaveBeenCalledOnce();
    const response = emptyDashboardResponse(); response.scope.company_id = 2;
    dashboard.next(response); harness.detectChanges();
    expect(harness.routeNativeElement?.textContent).toContain('Entreprise nº2');
    expect(harness.routeNativeElement?.querySelector('app-dashboard-filters')).toBeNull();
    expect(harness.routeNativeElement?.querySelectorAll('app-dashboard-kpi-card').length).toBeGreaterThan(3);
    auth.logout(); TestBed.tick(); await harness.fixture.whenStable();
    expect(TestBed.inject(Router).url).toBe('/connexion');
    expect(dashboard.observed).toBe(false);
    expect(harness.routeNativeElement?.textContent ?? '').not.toContain('Entreprise nº2');
  });
  it('does not mistake identity-test or auth-only configuration for a professional deployment', () => {
    expect(dashboardDeployment(AUTH_DEPLOYMENT, ORIGIN)).toBe(true);
    for (const value of [null, { profile: 'google-identity-test' }, { profile: 'oidc-isolated', origin: ORIGIN,
      callbackUrl: ORIGIN + '/auth/oidc/google/callback' }]) expect(dashboardDeployment(value, ORIGIN)).toBe(false);
    expect(dashboardDeployment(AUTH_DEPLOYMENT, 'http://localhost:4201')).toBe(false);
  });
});
