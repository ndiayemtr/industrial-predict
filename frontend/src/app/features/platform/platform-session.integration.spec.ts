import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { HttpBackend, HttpClient, HttpErrorResponse } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideLocationMocks } from '@angular/common/testing';
import { inject } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { vi } from 'vitest';
import { appConfig } from '../../app.config';
import { AUTH_DEPLOYMENT } from '../auth/auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from '../auth/isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from '../auth/fastapi-professional-auth.service';
import { PROFESSIONAL_AUTH_WINDOW } from '../auth/professional-auth.model';
import { PlatformAuthService } from './platform-auth.service';
import { PlatformLoginComponent } from './platform-login.component';
const ORIGIN = 'https://127.0.0.1:4443',
  ROOT = ORIGIN + '/api/v1/platform/';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
function profile() {
  return {
    userId: 4,
    companyIds: [2],
    capabilities: ['directory:read', 'admins:read', 'permissions:read', 'permissions:write'],
    policyVersion: 'platform-administration-v1',
    reauthenticateAt: new Date(Date.now() + 600000).toISOString(),
  };
}
describe('Platform login through the real application shell and HTTP services', () => {
  let http: HttpTestingController,
    platform: PlatformAuthService,
    router: Router,
    harness: RouterTestingHarness;
  beforeEach(() => {
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    TestBed.configureTestingModule({
      providers: [
        ...appConfig.providers,
        provideHttpClientTesting(),
        provideLocationMocks(),
        { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
        { provide: PROFESSIONAL_AUTH_WINDOW, useValue: window },
        { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
      ],
    });
    // Window location in jsdom is not the DEV origin; a structural browser port contains no session.
    TestBed.overrideProvider(PROFESSIONAL_AUTH_WINDOW, {
      useValue: {
        location: { origin: ORIGIN },
        open: vi.fn(),
        setTimeout: window.setTimeout.bind(window),
        clearTimeout: window.clearTimeout.bind(window),
        setInterval: window.setInterval.bind(window),
        clearInterval: window.clearInterval.bind(window),
      },
    });
    http = TestBed.inject(HttpTestingController);
    platform = TestBed.inject(PlatformAuthService);
    router = TestBed.inject(Router);
  });
  afterEach(() => {
    harness?.fixture.destroy();
    platform.clear();
    for (const req of http.match(() => true)) {
      if (!req.cancelled)
        req.flush({ detail: 'test teardown' }, { status: 503, statusText: 'Unavailable' });
    }
    http.verify();
    vi.restoreAllMocks();
  });
  async function turn() {
    harness?.detectChanges();
    TestBed.tick();
    await new Promise<void>((resolve) => setTimeout(resolve, 0));
    harness?.detectChanges();
  }
  async function enter() {
    harness = await RouterTestingHarness.create('/administration/connexion');
    http
      .expectOne(ROOT + 'readiness')
      .flush({ profile: 'platform-admin', status: 'ready' }, { headers: HEADERS });
    const component = harness.routeDebugElement?.componentInstance;
    expect(component instanceof PlatformLoginComponent).toBe(true);
    const navigation = vi.spyOn(router, 'navigateByUrl');
    component.form.setValue({
      email: 'platform@example.invalid',
      password: 'synthetic-isolated-password',
    });
    component.login();
    http
      .expectOne(ROOT + 'auth/login')
      .flush(
        {
          token_type: 'Bearer',
          session_token: 'A'.repeat(43),
          absolute_expires_at: new Date(Date.now() + 3600000).toISOString(),
        },
        { headers: HEADERS },
      );
    http.expectOne(ROOT + 'profile').flush(profile(), { headers: HEADERS });
    await turn();
    http.expectOne(ROOT + 'profile').flush(profile(), { headers: HEADERS });
    expect(navigation.mock.calls[0][0]).toBe('/administration');
    await navigation.mock.results[0].value;
    await turn();
  }
  it('keeps the platform session through Shell and authorized directory without professional readiness', async () => {
    await enter();
    expect(router.url).toBe('/administration');
    const companyRead = http.expectOne(ROOT + 'companies?page=1');
    expect(companyRead.cancelled).toBe(false);
    expect(companyRead.request.headers.get('Authorization')).toBe('Bearer ' + 'A'.repeat(43));
    expect(companyRead.request.headers.has('X-Company-ID')).toBe(false);
    companyRead.flush(
      { items: [{ id: 2, name: 'Authorized client', code: 'C2' }], page: 1, hasMore: false },
      { headers: HEADERS },
    );
    await turn();
    expect(router.url).toBe('/administration');
    expect(platform.authenticated()).toBe(true);
    expect(harness.routeNativeElement?.textContent).toContain('Authorized client');
    http.expectNone((r) => r.url.includes('/api/v1/auth/'));
  });
  it.each([403, 503])(
    'shows directory error %s without expiring or redirecting the administrative session',
    async (status) => {
      await enter();
      http
        .expectOne(ROOT + 'companies?page=1')
        .flush(
          { detail: 'Scoped or technical refusal' },
          { status, statusText: 'Refused', headers: HEADERS },
        );
      await turn();
      expect(router.url).toBe('/administration');
      expect(platform.authenticated()).toBe(true);
      expect(harness.routeNativeElement?.querySelector('[role="alert"]')).not.toBeNull();
      http.expectNone((r) => r.url.includes('/api/v1/auth/'));
    },
  );
  it.each([401, 428])(
    'redirects confirmed administrative session expiry %s to the administrative login only',
    async (status) => {
      await enter();
      http
        .expectOne(ROOT + 'companies?page=1')
        .flush(
          {
            detail:
              status === 401 ? 'AUTHENTICATION_REQUIRED' : 'PLATFORM_REAUTHENTICATION_REQUIRED',
          },
          { status, statusText: 'Authentication required', headers: HEADERS },
        );
      await turn();
      await turn();
      expect(platform.authenticated()).toBe(false);
      expect(router.url).toBe('/administration/connexion');
      http
        .expectOne(ROOT + 'readiness')
        .flush({ profile: 'platform-admin', status: 'ready' }, { headers: HEADERS });
      http.expectNone((r) => r.url.includes('/api/v1/auth/'));
    },
  );
  it('keeps technical profile refresh failures distinct from expiry and blocks the guarded navigation', async () => {
    await enter();
    http
      .expectOne(ROOT + 'companies?page=1')
      .flush({ items: [], page: 1, hasMore: false }, { headers: HEADERS });
    await turn();
    let error: unknown;
    platform.refresh().subscribe({ error: (e) => (error = e) });
    http
      .expectOne(ROOT + 'profile')
      .flush(
        { detail: 'Unavailable' },
        { status: 503, statusText: 'Unavailable', headers: HEADERS },
      );
    await turn();
    expect(error instanceof HttpErrorResponse).toBe(true);
    expect(platform.authenticated()).toBe(true);
    expect(router.url).toBe('/administration');
    http.expectNone((r) => r.url.includes('/api/v1/auth/'));
  });
  it('does not put a platform bearer on an unauthorized industrial request', async () => {
    await enter();
    http
      .expectOne(ROOT + 'companies?page=1')
      .flush({ items: [], page: 1, hasMore: false }, { headers: HEADERS });
    await turn();
    let failure: unknown;
    TestBed.inject(HttpClient)
      .get(ORIGIN + '/api/v1/equipments/4')
      .subscribe({ error: (e) => (failure = e) });
    expect(failure instanceof HttpErrorResponse).toBe(true);
    http.expectNone(ORIGIN + '/api/v1/equipments/4');
    for (const request of http.match((r) => r.url.includes('/api/v1/auth/'))) {
      expect(request.request.headers.has('Authorization')).toBe(false);
      if (request.request.url.endsWith('/local/readiness'))
        request.flush(
          {
            status: 'ready',
            profile: 'local-auth',
            bridgeVersion: 'industrial-predict:b2b-session:v1',
          },
          { headers: HEADERS },
        );
      else
        request.flush(
          { detail: 'B2B_RUNTIME_UNAVAILABLE' },
          { status: 503, statusText: 'Google disabled', headers: HEADERS },
        );
    }
    expect(platform.authenticated()).toBe(true);
    expect(router.url).toBe('/administration');
  });

  it('keeps concurrent sessions separate and retains the professional expiry redirect for an enterprise route', async () => {
    await enter();
    http
      .expectOne(ROOT + 'companies?page=1')
      .flush({ items: [], page: 1, hasMore: false }, { headers: HEADERS });
    await turn();
    const companyAuth = TestBed.inject(ProfessionalAuthService);
    companyAuth.initialize();
    http
      .expectOne(ORIGIN + '/api/v1/auth/readiness')
      .flush(
        { detail: 'B2B_RUNTIME_UNAVAILABLE' },
        { status: 503, statusText: 'Google disabled', headers: HEADERS },
      );
    http
      .expectOne(ORIGIN + '/api/v1/auth/local/readiness')
      .flush(
        {
          status: 'ready',
          profile: 'local-auth',
          bridgeVersion: 'industrial-predict:b2b-session:v1',
        },
        { headers: HEADERS },
      );
    await turn();
    companyAuth.loginLocal('company@example.invalid', 'synthetic-business-password');
    http
      .expectOne(ORIGIN + '/api/v1/auth/local/login')
      .flush(
        {
          token_type: 'Bearer',
          session_token: 'B'.repeat(42) + 'A',
          absolute_expires_at: new Date(Date.now() + 3600000).toISOString(),
        },
        { headers: HEADERS },
      );
    http
      .expectOne(ORIGIN + '/api/v1/auth/me')
      .flush(
        {
          userId: 1,
          displayName: null,
          companies: [
            { companyId: 2, displayName: null, permissions: ['companies:read', 'assets:read', 'measurements:read'] },
          ],
        },
        { headers: HEADERS },
      );
    await turn();
    expect(companyAuth.authenticated()).toBe(true);
    expect(platform.authenticated()).toBe(true);
    let rejected = false;
    TestBed.inject(HttpClient)
      .get(ORIGIN + '/api/v1/equipments/4')
      .subscribe({ error: () => (rejected = true) });
    const industrial = http.expectOne(ORIGIN + '/api/v1/equipments/4');
    expect(industrial.request.headers.get('Authorization')).toBe('Bearer ' + 'B'.repeat(42) + 'A');
    industrial.flush(
      { detail: 'AUTHENTICATION_REQUIRED' },
      { status: 401, statusText: 'Expired', headers: HEADERS },
    );
    await turn();
    expect(rejected).toBe(true);
    expect(companyAuth.authenticated()).toBe(false);
    expect(platform.authenticated()).toBe(true);
    expect(router.url).toBe('/administration');
    await router.navigateByUrl('/equipments');
    await turn();
    expect(router.url).toBe('/connexion');
    expect(platform.authenticated()).toBe(true);
  });
});
