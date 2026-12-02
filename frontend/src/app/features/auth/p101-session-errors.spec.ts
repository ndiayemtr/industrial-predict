import { HttpBackend, HttpClient, HttpErrorResponse } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { inject } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { appConfig } from '../../app.config';
import { ReferenceDataApiService } from '../../core/api/reference-data-api.service';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalAuthService } from './professional-auth.service';
import { PredictionsListComponent } from '../predictions/pages/predictions-list/predictions-list.component';

const ORIGIN = 'https://127.0.0.1:4443';
const HEADERS = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' };
const PROFILE = { userId: 1, displayName: null, companies: [{ companyId: 2, displayName: null,
  permissions: ['companies:read', 'companies:update', 'assets:read', 'measurements:read',
    'memberships:manage', 'permissions:manage', 'predictions:read', 'predictions:analyze'] }] };

describe('P101 opening catalogue: session errors through the real interceptor and transport', () => {
  let http: HttpTestingController;
  let auth: ProfessionalAuthService;
  beforeEach(() => {
    vi.useFakeTimers();
    const browser = { location: { origin: ORIGIN }, setTimeout: window.setTimeout.bind(window),
      clearTimeout: window.clearTimeout.bind(window) } as unknown as Window;
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: browser },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT }] });
    http = TestBed.inject(HttpTestingController); auth = TestBed.inject(ProfessionalAuthService); auth.initialize();
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    http.expectOne(ORIGIN + '/api/v1/auth/local/readiness').flush({ status: 'ready', profile: 'local-auth',
      bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS });
    TestBed.tick();
    auth.loginLocal('synthetic@example.invalid', 'test-only-password');
    http.expectOne(ORIGIN + '/api/v1/auth/local/login').flush({ token_type: 'Bearer', session_token: 'A'.repeat(43),
      absolute_expires_at: new Date(Date.now() + 3600_000).toISOString() }, { headers: HEADERS });
    http.expectOne(ORIGIN + '/api/v1/auth/me').flush(PROFILE, { headers: HEADERS });
    auth.selectCompany(2); TestBed.tick();
    expect(auth.authenticated()).toBe(true); expect(auth.canAnalyzeP101(2)).toBe(true);
  });
  afterEach(() => { auth.reset(); http.verify(); vi.useRealTimers(); });

  it.each([403, 422, 503])('keeps a valid session after catalogue HTTP %s', status => {
    let failure: HttpErrorResponse | undefined;
    // This is the first catalogue request made by PredictionsListComponent.
    TestBed.inject(ReferenceDataApiService).getCompanies({ page: 1, page_size: 50 })
      .subscribe({ error: error => failure = error });
    const request = http.expectOne(ORIGIN + '/api/v1/companies?page=1&page_size=50');
    expect(request.request.headers.get('X-Company-ID')).toBe('2');
    request.flush({}, { status, statusText: 'Refused' }); TestBed.tick();
    expect(failure?.status).toBe(status);
    expect(auth.authenticated()).toBe(true); expect(auth.profile()?.userId).toBe(1);
    expect(auth.canAnalyzeP101(2)).toBe(true);
  });

  it('keeps the session when the catalogue transport times out, with no fabricated result', () => {
    let failure: HttpErrorResponse | undefined; let result = false;
    TestBed.inject(ReferenceDataApiService).getCompanies({ page: 1, page_size: 50 })
      .subscribe({ next: () => result = true, error: error => failure = error });
    const request = http.expectOne(ORIGIN + '/api/v1/companies?page=1&page_size=50');
    vi.advanceTimersByTime(8_001); TestBed.tick();
    expect(request.cancelled).toBe(true); expect(result).toBe(false); expect(failure?.status).toBe(503);
    expect(auth.authenticated()).toBe(true);
  });

  it('expires the session on a genuine catalogue 401', () => {
    let failure: HttpErrorResponse | undefined;
    TestBed.inject(ReferenceDataApiService).getCompanies({ page: 1, page_size: 50 })
      .subscribe({ error: error => failure = error });
    http.expectOne(ORIGIN + '/api/v1/companies?page=1&page_size=50')
      .flush({}, { status: 401, statusText: 'Unauthorized' }); TestBed.tick();
    expect(failure?.status).toBe(401); expect(auth.state().status).toBe('expired');
    expect(auth.profile()).toBeNull(); expect(auth.canAnalyzeP101(2)).toBe(false);
  });

  it('opens the existing Predictions form and keeps the session after an initial catalogue 503', () => {
    const fixture = TestBed.createComponent(PredictionsListComponent);
    fixture.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/companies?page=1&page_size=50')
      .flush({}, { status: 503, statusText: 'Unavailable' });
    TestBed.tick(); fixture.detectChanges();
    expect(auth.authenticated()).toBe(true);
    expect(fixture.nativeElement.querySelector('app-p101-analysis form')).not.toBeNull();
    expect(fixture.componentInstance.companies.state().status).toBe('error');
    fixture.destroy();
  });
});
