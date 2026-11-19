import { HttpClient, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { AUTH_DEPLOYMENT } from './auth-deployment.b2b-dashboard';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { FastApiAuthReadinessVerifier } from './fastapi-auth-readiness.service';
import { FastApiProfessionalAuthBackend, PROFESSIONAL_AUTH_CONFIGURATION, PROFESSIONAL_AUTH_HTTP,
  PROFESSIONAL_AUTH_READINESS_VERIFIER } from './fastapi-professional-auth.service';
import { emptyDashboardResponse } from '../dashboard/testing/dashboard-testing';

const ORIGIN = 'https://localhost:4443';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };

describe('Professional Dashboard transport, HTTP fixtures only', () => {
  let http: HttpTestingController;
  let adapter: FastApiProfessionalAuthBackend;
  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useExisting: HttpClient },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin: ORIGIN } } },
      { provide: PROFESSIONAL_AUTH_CONFIGURATION, useValue: { origin: ORIGIN, bridgeVersion: B2B_BROWSER_BRIDGE } },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
      { provide: PROFESSIONAL_AUTH_READINESS_VERIFIER, useExisting: FastApiAuthReadinessVerifier },
    ] });
    http = TestBed.inject(HttpTestingController);
    adapter = TestBed.inject(FastApiProfessionalAuthBackend);
  });
  afterEach(() => http.verify());
  function readiness(profile: string): void {
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({ status: 'ready', profile,
      bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS });
  }
  it.each(['auth-only', 'google-identity-integration'])('refuses readiness for %s', profile => {
    readiness(profile); expect(adapter.ready()).toBe(false);
  });
  it('sends a request-local bearer only to the dedicated same-origin read endpoint', () => {
    readiness('professional-dashboard');
    let company = 0;
    adapter.loadDashboard('A'.repeat(43), 2, '2026-01-01T00:00:00Z', '2026-01-02T00:00:00Z')
      .subscribe(value => company = value.scope.company_id);
    const req = http.expectOne(r => r.url.startsWith(ORIGIN + '/api/v1/professional/dashboard?'));
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + 'A'.repeat(43));
    expect(new URL(req.request.url).searchParams.get('company_id')).toBe('2');
    expect(req.request.credentials).toBe('omit'); expect(req.request.redirect).toBe('error');
    expect(req.request.mode).toBe('same-origin'); expect(req.request.cache).toBe('no-store');
    expect(req.request.transferCache).toBe(false);
    const response = emptyDashboardResponse(); response.scope.company_id = 2;
    req.flush(response, { headers: HEADERS });
    expect(company).toBe(2);
    TestBed.inject(HttpClient).get('/unrelated').subscribe();
    const unrelated = http.expectOne('/unrelated');
    expect(unrelated.request.headers.has('Authorization')).toBe(false); unrelated.flush({});
  });
  it('rejects a response for a different company and closes the adapter', () => {
    readiness('professional-dashboard');
    let status = 0;
    adapter.loadDashboard('A'.repeat(43), 2, 'start', 'end').subscribe({ error: e => status = e.status });
    http.expectOne(r => r.url.includes('/professional/dashboard?')).flush(emptyDashboardResponse(), { headers: HEADERS });
    expect(status).toBe(503); expect(adapter.ready()).toBe(false);
  });
});
