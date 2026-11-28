import { HttpBackend, HttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { inject } from '@angular/core';
import { defer, of } from 'rxjs';
import { vi } from 'vitest';
import { appConfig } from '../../app.config';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalAuthService } from './professional-auth.service';
import { CompanyUsersComponent } from './pages/company-users/company-users.component';
import { parseCompanyUserAccess } from './company-user-access.model';

const ORIGIN = 'https://127.0.0.1:4443';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
const GRANTS = ['companies:read', 'assets:read', 'measurements:read', 'memberships:manage'];
function detail(userId = 17, companyId = 101) {
  const action = (module: string, name: string, status: string, permissionStatus: string, availability = 'ACTIVE') => ({
    module, action: name, label: name, requiredPermissions: [], roleCompatible: true, permissionStatus, availability, status,
    reason: status === 'FORBIDDEN' ? 'MISSING_PERMISSION' : status === 'UNAVAILABLE' ? 'FEATURE_FUTURE'
      : status === 'PRECONDITION_REQUIRED' ? 'P101_DATA_AND_PROVENANCE_REQUIRED' : 'GENERAL_ACCESS_ALLOWED',
  });
  return { catalogVersion: 'auth-mvp-capabilities-v1', userId, companyId, membershipId: 51,
    role: 'company_admin', accountState: 'active', membershipState: 'active', assignedPermissions: [...GRANTS, 'predictions:analyze'],
    effectivePermissions: [...GRANTS, 'predictions:analyze'], incompatibilities: [], scope: { companyId, level: 'COMPANY', siteIds: null, equipmentIds: null },
    resourceAuthorization: 'NOT_EVALUATED', capabilities: [
      action('dashboard', 'Consulter', 'AUTHORIZED', 'ALLOW'),
      action('predictions', 'Historique', 'FORBIDDEN', 'DENY'),
      action('predictions', 'Analyser P101', 'PRECONDITION_REQUIRED', 'ALLOW'),
      action('reports', 'Exporter', 'UNAVAILABLE', 'NOT_DEFINED', 'FUTURE'),
    ] };
}

describe('RBAC-04.1 collaborator access — real auth transport, simulated responses', () => {
  let http: HttpTestingController, auth: ProfessionalAuthService;
  beforeEach(() => {
    const browser = { location: { origin: ORIGIN }, setTimeout: window.setTimeout.bind(window),
      clearTimeout: window.clearTimeout.bind(window) } as unknown as Window;
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: browser }, { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
    ] });
    http = TestBed.inject(HttpTestingController); auth = TestBed.inject(ProfessionalAuthService);
    vi.spyOn(auth, 'invitation').mockImplementation(() => defer(() => of({ companyId: auth.accessCompany()?.companyId,
      available: false, roles: [] })));
    auth.initialize();
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    http.expectOne(ORIGIN + '/api/v1/auth/local/readiness').flush({ status: 'ready', profile: 'local-auth', bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS });
    TestBed.tick();
  });
  afterEach(() => { auth.reset(); http.verify(); vi.restoreAllMocks(); });
  function login(grants = GRANTS, two = false) {
    auth.loginLocal('fixture@example.invalid', 'test-only-password');
    http.expectOne(ORIGIN + '/api/v1/auth/local/login').flush({ token_type: 'Bearer', session_token: 'A'.repeat(43),
      absolute_expires_at: new Date(Date.now() + 3600_000).toISOString() }, { headers: HEADERS });
    const company = { companyId: 101, displayName: null, permissions: grants };
    http.expectOne(ORIGIN + '/api/v1/auth/me').flush({ userId: 17, displayName: null,
      companies: two ? [company, { ...company, companyId: 102 }] : [company] }, { headers: HEADERS });
    if (two) auth.selectAccessCompany(101);
    TestBed.tick();
  }
  const accessRequest = (id = 17) => http.expectOne(ORIGIN + `/api/v1/professional/users/${id}/access`);

  it('opens Utilisateurs → Collaborateur → Détail des accès without a write or invitation change', () => {
    login(); const f = TestBed.createComponent(CompanyUsersComponent); f.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/professional/users?page=1&page_size=20').flush({ companyId: 101,
      items: [{ userId: 17, role: 'company_admin', accountState: 'active', membershipState: 'active' }], total: 1, page: 1, page_size: 20, pages: 1 }, { headers: HEADERS });
    f.detectChanges();
    f.nativeElement.querySelector('button[aria-controls="collaborator-access-panel"]').click(); f.detectChanges();
    const request = accessRequest();
    expect(request.request.method).toBe('GET'); expect(request.request.headers.get('Authorization')).toBe('Bearer ' + 'A'.repeat(43));
    expect(request.request.headers.get('X-Company-ID')).toBe('101'); expect(request.request.mode).toBe('same-origin');
    expect(request.request.redirect).toBe('error'); expect(request.request.cache).toBe('no-store');
    request.flush(detail(), { headers: HEADERS }); f.detectChanges();
    const panel = f.nativeElement.querySelector('#collaborator-access-panel');
    for (const text of ['company_admin', 'Entreprise entière nº 101', 'AUTHORIZED', 'FORBIDDEN', 'UNAVAILABLE',
      'PRECONDITION_REQUIRED', 'Fonctionnalité future', 'provenance vérifiée', 'Consultation uniquement']) expect(panel.textContent).toContain(text);
    expect(panel.querySelector('input, select, textarea, form')).toBeNull();
    expect(panel.textContent).not.toContain('test-only-password');
    expect(auth.invitation).toHaveBeenCalledTimes(1); http.expectNone(() => true); f.destroy();
  });
  it('requires an authenticated administrative grant, never the role alone', () => {
    let status = 0;
    auth.loadCompanyUserAccess(17).subscribe({ error: e => status = e.status }); expect(status).toBe(401);
    login(GRANTS.filter(p => p !== 'memberships:manage'));
    auth.loadCompanyUserAccess(17).subscribe({ error: e => status = e.status }); expect(status).toBe(403);
    http.expectNone(() => true);
  });
  it('cancels a previous collaborator read and shows only the newly selected detail', () => {
    login(); const f = TestBed.createComponent(CompanyUsersComponent); f.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/professional/users?page=1&page_size=20').flush({ companyId: 101,
      items: [17, 20].map(userId => ({ userId, role: 'reader', accountState: 'active', membershipState: 'active' })),
      total: 2, page: 1, page_size: 20, pages: 1 }, { headers: HEADERS }); f.detectChanges();
    const buttons = f.nativeElement.querySelectorAll('button[aria-controls="collaborator-access-panel"]');
    buttons[0].click(); f.detectChanges(); const old = accessRequest(17);
    buttons[1].click(); f.detectChanges(); expect(old.cancelled).toBe(true);
    accessRequest(20).flush(detail(20), { headers: HEADERS }); f.detectChanges();
    const panel = f.nativeElement.querySelector('#collaborator-access-panel');
    expect(panel.textContent).toContain('utilisateur nº 20'); expect(panel.textContent).not.toContain('utilisateur nº 17');
    buttons[1].click(); f.detectChanges(); expect(f.nativeElement.querySelector('#collaborator-access-panel')).toBeNull(); f.destroy();
  });
  it('clears the open details and cancels its pending read on logout', () => {
    login(); const f = TestBed.createComponent(CompanyUsersComponent); f.detectChanges();
    http.expectOne(ORIGIN + '/api/v1/professional/users?page=1&page_size=20').flush({ companyId: 101,
      items: [{ userId: 17, role: 'company_admin', accountState: 'active', membershipState: 'active' }],
      total: 1, page: 1, page_size: 20, pages: 1 }, { headers: HEADERS }); f.detectChanges();
    f.nativeElement.querySelector('button[aria-controls="collaborator-access-panel"]').click(); f.detectChanges(); const pending = accessRequest();
    auth.reset(); f.detectChanges(); expect(pending.cancelled).toBe(true);
    expect(f.nativeElement.querySelector('#collaborator-access-panel')).toBeNull(); f.destroy();
  });
  it.each([401, 403, 404, 503])('preserves HTTP %s and discards private server data', status => {
    login(); let failure: unknown;
    auth.loadCompanyUserAccess(17).subscribe({ error: error => failure = error });
    accessRequest().flush({ private: 'hidden diagnostic' }, { status, statusText: 'Failure' });
    expect((failure as { status: number }).status).toBe(status);
    expect(JSON.stringify(failure)).not.toContain('hidden diagnostic');
  });
  it.each(['logout', 'company', 'company-return'])('rejects late details after %s', change => {
    login(GRANTS, true); let value: unknown, status = 0;
    auth.loadCompanyUserAccess(17).subscribe({ next: v => value = v, error: e => status = e.status });
    const pending = accessRequest();
    if (change === 'logout') auth.reset(); else { auth.selectAccessCompany(102); if (change === 'company-return') auth.selectAccessCompany(101); }
    pending.flush(detail(), { headers: HEADERS }); expect(value).toBeUndefined(); expect(status).toBe(403);
  });
  it('refuses an expired session response even if the browser expiry timer has not fired', () => {
    login(); let status = 0;
    auth.loadCompanyUserAccess(17).subscribe({ error: e => status = e.status }); const pending = accessRequest();
    const expiredNow = Date.now() + 3601_000; vi.spyOn(Date, 'now').mockReturnValue(expiredNow);
    pending.flush(detail(), { headers: HEADERS }); expect(status).toBe(401); expect(auth.authenticated()).toBe(false);
  });
  it('never sends the bearer through generic HTTP or to another origin', () => {
    login();
    for (const path of ['/api/v1/professional/users/17/access', 'https://foreign.invalid/api/v1/professional/users/17/access']) {
      TestBed.inject(HttpClient).get(path).subscribe();
      const request = http.expectOne(path); expect(request.request.headers.has('Authorization')).toBe(false); request.flush({});
    }
  });
});

describe('RBAC-04.1 response contract', () => {
  it('accepts the current company-only consultation projection', () => {
    expect(parseCompanyUserAccess(detail(), 17, 101).resourceAuthorization).toBe('NOT_EVALUATED');
  });
  it.each([{ userId: 18 }, { companyId: 102 }, { scope: { companyId: 101, level: 'SITE', siteIds: [1], equipmentIds: null } },
    { resourceAuthorization: 'AUTHORIZED' }, { accountState: 'suspended' }, { assignedPermissions: [] }, { sessionToken: 'private' }])
  ('rejects mismatched identities, fake fine scopes and sensitive extra fields %j', changes => {
    expect(() => parseCompanyUserAccess({ ...detail(), ...changes }, 17, 101)).toThrow();
  });
  it('rejects incoherent status or availability instead of treating the UI as an authorizer', () => {
    const value = detail(); value.capabilities[0].availability = 'FUTURE';
    expect(() => parseCompanyUserAccess(value, 17, 101)).toThrow();
  });
});
