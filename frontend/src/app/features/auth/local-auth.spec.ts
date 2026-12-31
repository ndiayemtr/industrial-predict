import { executionPlanned,executionStarted,executionCompleted,completionBody,assigneePage } from '../maintenance/models/maintenance-execution.fixture';
import { interventionBody,withoutIntervention,withIntervention } from '../predictions/models/r102-intervention.fixture';
import { HttpBackend, HttpClient } from '@angular/common/http';
import { fastapiRecipeResponse } from '../predictions/models/p101-r102-fastapi.fixture';
import { historyRecord, historyPage, historyHash } from '../predictions/models/r102-history.fixture';
import { pendingTracking, ownedTracking, decidedTracking } from '../predictions/models/r102-tracking.fixture';
import { Location } from '@angular/common';
import { provideLocationMocks } from '@angular/common/testing';
import { NbToastrService } from '@nebular/theme';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, UrlTree, ActivatedRouteSnapshot, RouterStateSnapshot, NavigationEnd } from '@angular/router';
import { filter, firstValueFrom, NEVER } from 'rxjs';
import { FastApiProfessionalAuthBackend } from './fastapi-professional-auth.service';
import { Component, inject } from '@angular/core';
import { professionalHomeGuard, professionalWorkspaceGuard } from './professional-workspace.guard';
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
import { effectivenessFixture } from '../maintenance/models/maintenance-effectiveness.fixture';
import { ProfessionalLoginComponent } from './pages/professional-login/professional-login.component';
import { captureRbac03Preview } from './testing/rbac03-ui-preview';

const ORIGIN = 'https://127.0.0.1:4443';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
const PROFILE = { userId: 17, displayName: null, companies: [
  { companyId: 101, displayName: null, permissions: ['companies:read', 'assets:read', 'measurements:read'] },
] };

@Component({ template: 'Espace autorisé' })
class LoginDestinationStub {}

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
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(), provideLocationMocks(),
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
    expect(req.request.credentials).toBe('same-origin'); expect(req.request.redirect).toBe('error');
    expect(req.request.cache).toBe('no-store'); expect(req.request.transferCache).toBe(false);
    req.flush(value, { headers: HEADERS });
  }
  function me(profile: unknown = PROFILE): void {
    const req = http.expectOne(ORIGIN + '/api/v1/auth/me');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + token);
    req.flush(profile as object, { headers: HEADERS }); TestBed.tick();
  }
  const p101Body = { company_id: 101, site_id: 202, sensor_id: 404, target_measurement_id: 11,
    cutoff_utc: '2026-11-27T12:00:00.123456Z' };
  function r102Login(write=true,second=false,assign=false) {
    ready();auth.loginLocal('pilot@example.invalid',password);issued();
    const permissions=['companies:read','predictions:read','assets:read','measurements:read','predictions:analyze',...(write?['maintenance:write']:[]),...(assign?['maintenance:assign']:[])];
    me({...PROFILE,companies:[{...PROFILE.companies[0],companyId:2,permissions},...(second?[{...PROFILE.companies[0],companyId:3,permissions}]:[])]});
    if(second)auth.selectCompany(2);
  }
  it('restores a fresh local session before direct protected navigation and retains company context', async () => {
    vi.useRealTimers();
    let completed = false;
    auth.bootstrapSession().subscribe(() => completed = true);
    TestBed.tick();
    http.expectNone(ORIGIN + '/api/v1/auth/local/session');
    expect(completed).toBe(false);
    http.expectOne(ORIGIN + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Google unavailable' });
    http.expectOne(ORIGIN + '/api/v1/auth/local/readiness').flush({ status: 'ready', profile: 'local-auth', bridgeVersion: B2B_BROWSER_BRIDGE }, { headers: HEADERS });
    TestBed.tick();
    const restore = http.expectOne(ORIGIN + '/api/v1/auth/local/session');
    expect(restore.request.credentials).toBe('same-origin');
    expect(restore.request.headers.has('Authorization')).toBe(false);
    expect(completed).toBe(false);
    restore.flush({ token_type: 'Bearer', session_token: token,
      absolute_expires_at: new Date(Date.now() + 3600000).toISOString(),
      profile: { ...PROFILE, companies: [{ companyId: 2, displayName: 'INDUSTRIE DEMO B',
        permissions: ['companies:read', 'assets:read', 'measurements:read', 'predictions:read'] }] } }, { headers: HEADERS });
    http.expectNone(ORIGIN + '/api/v1/auth/me');
    TestBed.tick();
    expect(completed).toBe(true);
    vi.mocked(TestBed.inject(Router).navigate).mockRestore();
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const h = await RouterTestingHarness.create('/predictive-insights?company_id=2');
    expect(TestBed.inject(Router).url).toBe('/predictive-insights?company_id=2');
    http.match(r => r.url.startsWith(ORIGIN + '/api/v1/sites?')).forEach(r => r.flush({ items: [], page: 1, pages: 0 }, { headers: HEADERS }));
    http.expectOne(r => r.url.startsWith(ORIGIN + '/api/v1/predictive-insights?')).flush({ company_id: 2, evaluated_at: '2026-12-19T12:00:00Z', sites: [], items: [],
      page: 1, page_size: 20, pages: 0, indicators: { total: 0, action_required: 0, statistical_deviation: 0, coverage_gap: 0 },
      capabilities: { failure_risk: { status: 'NOT_QUALIFIED', reason: 'PI_ML_06_OPERATIONAL_NO_GO' },
        health_score: { status: 'DESCRIPTIVE_ONLY', reason: 'PI_ML_07_OBSERVABLE_CONDITION_ONLY' },
        rul: { status: 'NOT_QUALIFIED', reason: 'PI_ML_08_PREDICTIVE_AND_OPERATIONAL_NO_GO' } } }, { headers: HEADERS });
    h.detectChanges();
    expect(h.routeNativeElement?.textContent).toContain('INDUSTRIE DEMO B');
    await h.navigateByUrl('/predictive-insights?company_id=999');
    expect(TestBed.inject(Router).url).toBe('/acces-refuse');
  });

  it('exits startup when restoration never responds', () => {
    ready();
    const backend = TestBed.inject(FastApiProfessionalAuthBackend);
    vi.spyOn(backend, 'restoreLocalSession').mockReturnValue(NEVER);
    let completed = false;
    auth.bootstrapSession().subscribe(() => completed = true);
    TestBed.tick();
    vi.advanceTimersByTime(15000);
    expect(completed).toBe(true);
    expect(auth.state()).toEqual({ status: 'unavailable', reason: 'service' });
    expect(auth.authenticated()).toBe(false);
  });

  it('rejects an invalid restored profile without fetching a second profile', () => {
    ready(); auth.bootstrapSession().subscribe(); TestBed.tick();
    http.expectOne(ORIGIN + '/api/v1/auth/local/session').flush({ token_type: 'Bearer', session_token: token,
      absolute_expires_at: new Date(Date.now() + 3600000).toISOString(), profile: { userId: 0, companies: [] } }, { headers: HEADERS });
    TestBed.tick();
    expect(auth.authenticated()).toBe(false);
    expect(auth.state()).toEqual({ status: 'error', reason: 'invalid-response' });
    http.expectNone(ORIGIN + '/api/v1/auth/me');
  });

  it.each([401, 403])('refuses restoration with status %s and never loads a profile', status => {
    ready(); auth.bootstrapSession().subscribe(); TestBed.tick();
    http.expectOne(ORIGIN + '/api/v1/auth/local/session').flush({}, { status, statusText: 'Denied' });
    expect(auth.authenticated()).toBe(false);
    http.expectNone(ORIGIN + '/api/v1/auth/me');
  });

  it('shows the authorized company name for a reader with zero permissions and no null context', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    me({ ...PROFILE, companies: [{ companyId: 2, displayName: 'INDUSTRIE DEMO B', permissions: [] }] });
    const fixture = TestBed.createComponent(HeaderComponent);
    fixture.componentRef.setInput('sidebarState', 'expanded'); fixture.componentRef.setInput('sidebarTag', 'main'); fixture.componentRef.setInput('sidebarId', 'shell-sidebar');
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('INDUSTRIE DEMO B');
    expect(fixture.nativeElement.textContent).not.toMatch(/Entreprise nº|null|undefined/);
    expect(auth.activeCompany()).toBeNull();
    let denied = false;
    auth.readBusiness('/api/v1/predictive-insights?company_id=2').subscribe({ error: e => denied = [401, 403].includes(e.status) });
    expect(denied).toBe(true);
    http.expectNone(r => r.url.includes('/api/v1/predictive-insights'));
  });

  it('shows an absent company context and updates its name only after authorized selection', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    const permissions = ['companies:read', 'assets:read', 'measurements:read'];
    me({ ...PROFILE, companies: [{ companyId: 2, displayName: 'INDUSTRIE DEMO B', permissions },
      { companyId: 3, displayName: 'Autre entreprise', permissions }] });
    const fixture = TestBed.createComponent(HeaderComponent);
    fixture.componentRef.setInput('sidebarState', 'expanded'); fixture.componentRef.setInput('sidebarTag', 'main'); fixture.componentRef.setInput('sidebarId', 'shell-sidebar');
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Aucune entreprise sélectionnée');
    expect(auth.selectCompany(3)).toBe(true); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Autre entreprise');
    expect(auth.selectCompany(999)).toBe(false); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Autre entreprise');
  });

  it('transports EM-01 list and detail through the existing scoped session without writes', () => {
    r102Login(false);
    for (const path of ['/api/v1/equipment-monitoring?company_id=2&page=1', '/api/v1/equipment-monitoring/4?company_id=2']) {
      let received = false;
      auth.readBusiness(path).subscribe(() => received = true);
      const request = http.expectOne(ORIGIN + path);
      expect(request.request.method).toBe('GET');
      expect(request.request.headers.get('X-Company-ID')).toBe('2');
      expect(request.request.headers.get('Authorization')).toBe('Bearer ' + token);
      expect(request.request.credentials).toBe('omit');
      expect(request.request.cache).toBe('no-store');
      request.flush({}, { headers: HEADERS });
      expect(received).toBe(true);
    }
  });
  it.each([
    '/api/v1/analytics?company_id=2&start_time=2026-12-12T00:00:00.123456Z&end_time=2026-12-13T00:00:00Z',
    '/api/v1/predictive-insights?company_id=2&site_id=3&page=1',
    '/api/v1/predictive-insights/23?company_id=2',
  ])('transports descriptive GET %s through the same-origin session adapter', path => {
    r102Login();
    auth.readBusiness(path).subscribe();
    const r=http.expectOne(ORIGIN+path);expect(r.request.method).toBe('GET');
    expect(r.request.headers.get('X-Company-ID')).toBe('2');expect(r.request.headers.get('Authorization')).toBe('Bearer '+token);
    expect(r.request.cache).toBe('no-store');r.flush({}, {headers:HEADERS});
  });
  it('transports AL-01 reads and explicit acknowledgement with the scoped bearer', () => {
    r102Login();
    for (const path of ['/api/v1/alerts?page=1', '/api/v1/alerts/40', '/api/v1/alerts/indicators']) {
      auth.readBusiness(path).subscribe();
      const r=http.expectOne(ORIGIN+path);expect(r.request.method).toBe('GET');expect(r.request.headers.get('X-Company-ID')).toBe('2');r.flush({}, {headers:HEADERS});
    }
    auth.acknowledgeAlert(2,40).subscribe();
    const r=http.expectOne(ORIGIN+'/api/v1/alerts/40/acknowledgement');expect(r.request.method).toBe('POST');expect(r.request.body).toEqual({});
    expect(r.request.headers.get('Authorization')).toBe('Bearer '+token);expect(r.request.headers.get('X-Company-ID')).toBe('2');expect(r.request.cache).toBe('no-store');r.flush({}, {headers:HEADERS});
  });
  it('refuses AL-01 acknowledgement for read-only users before transport', () => {
    r102Login(false);let status=0;auth.acknowledgeAlert(2,40).subscribe({error:e=>status=e.status});expect(status).toBe(403);
    http.expectNone(ORIGIN+'/api/v1/alerts/40/acknowledgement');
  });
  it('rejects AL-01 acknowledgement responses after company switching', () => {
    r102Login(true,true);let status=0;auth.acknowledgeAlert(2,40).subscribe({error:e=>status=e.status});
    const r=http.expectOne(ORIGIN+'/api/v1/alerts/40/acknowledgement');auth.selectCompany(3);r.flush({}, {headers:HEADERS});expect(status).toBe(403);
  });
  it('transports R102.5 history, detail and explicit abstention with scoped session headers',()=>{
    r102Login();const url=ORIGIN+'/api/v1/maintenance/8/effectiveness';const value=effectivenessFixture('INSUFFICIENT_DATA');let result:unknown;
    auth.maintenanceEffectiveness(2,8,{kind:'history',page:1}).subscribe(v=>result=v);
    const history=http.expectOne(url+'?page=1');expect(history.request.headers.get('X-Company-ID')).toBe('2');expect(history.request.headers.get('Authorization')).toBe('Bearer '+token);history.flush({items:[value],page:1,has_more:false},{headers:HEADERS});
    expect((result as {items:unknown[]}).items).toEqual([value]);
    auth.maintenanceEffectiveness(2,8,{kind:'detail',id:1}).subscribe(v=>result=v);http.expectOne(url+'/1').flush(value,{headers:HEADERS});expect(result).toEqual(value);
    const body={expected_version:2,before_hours:72,after_hours:72};auth.maintenanceEffectiveness(2,8,{kind:'evaluate',body}).subscribe(v=>result=v);
    const post=http.expectOne(url);expect(post.request.method).toBe('POST');expect(post.request.body).toEqual(body);expect(post.request.credentials).toBe('omit');post.flush(value,{status:201,statusText:'Created',headers:HEADERS});expect(result).toEqual(value);
  });
  it('refuses R102.5 writes without existing grants and stale company responses',()=>{
    r102Login(false,true);let errors=0;const url=ORIGIN+'/api/v1/maintenance/8/effectiveness';
    auth.maintenanceEffectiveness(2,8,{kind:'evaluate',body:{expected_version:2,before_hours:72,after_hours:72}}).subscribe({error:()=>errors++});http.expectNone(url);
    auth.maintenanceEffectiveness(2,8,{kind:'history',page:1}).subscribe({error:()=>errors++});const request=http.expectOne(url+'?page=1');auth.selectCompany(3);request.flush({items:[effectivenessFixture()],page:1,has_more:false},{headers:HEADERS});expect(errors).toBe(2);
  });
  it('rejects incorrect R102.5 receipts and preserves 409 without retry',()=>{
    r102Login();let errors=0;const url=ORIGIN+'/api/v1/maintenance/8/effectiveness';const operation={kind:'evaluate' as const,body:{expected_version:2,before_hours:72,after_hours:72}};
    auth.maintenanceEffectiveness(2,8,operation).subscribe({error:()=>errors++});http.expectOne(url).flush({...effectivenessFixture(),actor_user_id:99},{status:201,statusText:'Created',headers:HEADERS});
    auth.maintenanceEffectiveness(2,8,operation).subscribe({error:e=>{expect(e.status).toBe(409);errors++;}});http.expectOne(url).flush({detail:'conflict'},{status:409,statusText:'Conflict'});expect(errors).toBe(2);http.expectNone(url);
  });
  it('rejects R102.5 invalid windows before HTTP',()=>{
    r102Login();let errors=0;auth.maintenanceEffectiveness(2,8,{kind:'evaluate',body:{expected_version:2,before_hours:0,after_hours:72}}).subscribe({error:()=>errors++});expect(errors).toBe(1);http.expectNone(r=>r.url.includes('/effectiveness'));
  });
  it('transports execution using only the professional session, validates actor and version, and keeps scope',()=>{
    r102Login(true,false,true);let result:unknown;const url=ORIGIN+'/api/v1/maintenance/8/execution';
    auth.maintenanceExecution(2,8,{kind:'read'}).subscribe(v=>result=v);http.expectOne(url).flush(executionPlanned,{headers:HEADERS});expect(result).toEqual(executionPlanned);
    auth.maintenanceExecution(2,8,{kind:'assignees',page:1}).subscribe(v=>result=v);
    http.expectOne(ORIGIN+'/api/v1/maintenance/8/execution-assignees?page=1').flush(assigneePage,{headers:HEADERS});
    auth.maintenanceExecution(2,8,{kind:'write',body:{action:'START',expected_version:0,assignee_user_id:23}}).subscribe(v=>result=v);
    const request=http.expectOne(url);expect(request.request.method).toBe('POST');expect(request.request.headers.get('X-Company-ID')).toBe('2');
    expect(request.request.headers.get('Authorization')).toBe('Bearer '+token);expect(request.request.credentials).toBe('omit');
    request.flush(executionStarted,{headers:HEADERS});expect(result).toEqual(executionStarted);
  });
  it('refuses misleading execution success without claiming the transition',()=>{
    r102Login();let errors=0;const url=ORIGIN+'/api/v1/maintenance/8/execution';
    auth.maintenanceExecution(2,8,{kind:'write',body:completionBody}).subscribe({error:()=>errors++});
    http.expectOne(url).flush(executionStarted,{headers:HEADERS});expect(errors).toBe(1);
  });
  it('refuses execution writes for readers and discards late responses after company changes',()=>{
    r102Login(false,true);let errors=0;auth.maintenanceExecution(2,8,{kind:'write',body:{action:'START',expected_version:0,assignee_user_id:23}}).subscribe({error:()=>errors++});
    http.expectNone(r=>r.url.endsWith('/execution'));auth.maintenanceExecution(2,8,{kind:'read'}).subscribe({error:()=>errors++});auth.selectCompany(3);
    http.expectOne(ORIGIN+'/api/v1/maintenance/8/execution').flush(executionPlanned,{headers:HEADERS});expect(errors).toBe(2);
  });
  it.each([409,503])('keeps professional session after execution error %s and never retries a POST',status=>{
    r102Login();let code=0;const url=ORIGIN+'/api/v1/maintenance/8/execution';
    auth.maintenanceExecution(2,8,{kind:'write',body:completionBody}).subscribe({error:e=>code=e.status});
    http.expectOne(url).flush({},{status,statusText:'Conflict',headers:HEADERS});expect(code).toBe(status);expect(auth.authenticated()).toBe(true);http.expectNone(url);
  });
  it('creates an intervention with the existing private scoped transport and validates the receipt',()=>{
    r102Login();let result:unknown;
    auth.r102Intervention(2,4,1,{kind:'create',body:interventionBody}).subscribe(v=>result=v);
    const request=http.expectOne(ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/maintenance');
    expect(request.request.method).toBe('POST');expect(request.request.body).toEqual(interventionBody);
    expect(request.request.headers.get('Authorization')).toBe('Bearer '+token);
    expect(request.request.headers.get('X-Company-ID')).toBe('2');expect(request.request.credentials).toBe('omit');
    request.flush(withIntervention,{status:201,statusText:'Created',headers:HEADERS});expect(result).toEqual(withIntervention);
  });
  it('rejects a misleading intervention success and a late read after company switch',()=>{
    r102Login(true,true);let errors=0;const url=ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/maintenance';
    auth.r102Intervention(2,4,1,{kind:'create',body:interventionBody}).subscribe({error:()=>errors++});
    http.expectOne(url).flush(withoutIntervention,{status:201,statusText:'Created',headers:HEADERS});
    auth.r102Intervention(2,4,1,{kind:'read'}).subscribe({error:()=>errors++});auth.selectCompany(3);
    http.expectOne(url).flush(withIntervention,{headers:HEADERS});expect(errors).toBe(2);
  });
  it('refuses intervention writes for readers before any HTTP request',()=>{
    r102Login(false);let errors=0;
    auth.r102Intervention(2,4,1,{kind:'create',body:interventionBody}).subscribe({error:()=>errors++});
    http.expectNone(r=>r.url.endsWith('/maintenance'));expect(errors).toBe(1);
  });
  it.each([409,503])('does not expire the session or repeat a failed intervention request %s',status=>{
    r102Login();let code=0;const url=ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/maintenance';
    auth.r102Intervention(2,4,1,{kind:'create',body:interventionBody}).subscribe({error:e=>code=e.status});
    http.expectOne(url).flush({},{status,statusText:'Unavailable',headers:HEADERS});expect(code).toBe(status);
    expect(auth.authenticated()).toBe(true);http.expectNone(url);
  });
  it('uses scoped session transport and confirms tracking owner/version from the server only',()=>{
    r102Login();let result:unknown;
    auth.r102Tracking(2,4,1,{kind:'read'}).subscribe(v=>result=v);
    const url=ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/tracking';
    const read=http.expectOne(url);expect(read.request.method).toBe('GET');
    expect(read.request.headers.get('Authorization')).toBe('Bearer '+token);
    expect(read.request.headers.get('X-Company-ID')).toBe('2');
    expect(read.request.credentials).toBe('omit');expect(read.request.cache).toBe('no-store');
    read.flush(pendingTracking,{headers:HEADERS});expect(result).toEqual(pendingTracking);
    auth.r102Tracking(2,4,1,{kind:'take',expectedVersion:0}).subscribe(v=>result=v);
    const write=http.expectOne(url);expect(write.request.method).toBe('POST');
    expect(write.request.body).toEqual({action:'TAKE_OWNERSHIP',expected_version:0});
    write.flush(ownedTracking,{headers:HEADERS});expect(result).toEqual(ownedTracking);
  });
  it('tracking readers cannot post or read across companies',()=>{
    r102Login(false);let status=0;
    auth.r102Tracking(2,4,1,{kind:'take',expectedVersion:0}).subscribe({error:e=>status=e.status});expect(status).toBe(403);
    auth.r102Tracking(3,4,1,{kind:'read'}).subscribe({error:e=>status=e.status});expect(status).toBe(403);
    auth.r102Tracking(2,4,1,{kind:'decide',action:'REJECT',expectedVersion:0,comment:'motif'}).subscribe({error:e=>status=e.status});expect(status).toBe(403);
    http.expectNone(r=>r.url.endsWith('/tracking'));
  });
  it.each(['CONFIRM_ACTION','REJECT'] as const)('sends a normalized %s with no client actor or owner',action=>{
    r102Login();let value:unknown;
    auth.r102Tracking(2,4,1,{kind:'decide',action,expectedVersion:1,comment:'  Motif de recette  '}).subscribe(v=>value=v);
    const r=http.expectOne(ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/tracking');
    expect(r.request.method).toBe('POST');expect(r.request.body).toEqual({action,expected_version:1,comment:'Motif de recette'});
    r.flush(decidedTracking(action),{headers:HEADERS});expect(value).toEqual(decidedTracking(action));
  });
  it('refuses a misleading decision receipt and a blank rejection before HTTP',()=>{
    r102Login();let errors=0;
    auth.r102Tracking(2,4,1,{kind:'decide',action:'REJECT',expectedVersion:1,comment:'motif'}).subscribe({error:()=>errors++});
    http.expectOne(ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/tracking').flush(decidedTracking('REJECT',true,99,'motif'),{headers:HEADERS});
    expect(errors).toBe(1);
    auth.r102Tracking(2,4,1,{kind:'decide',action:'REJECT',expectedVersion:1,comment:'  '}).subscribe({error:()=>errors++});
    expect(errors).toBe(2);http.expectNone(r=>r.url.endsWith('/tracking'));
  });
  it('rejects misleading tracking success and responses after a company change',()=>{
    r102Login(true,true);let rejected=0;
    const url=ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/tracking';
    auth.r102Tracking(2,4,1,{kind:'take',expectedVersion:0}).subscribe({error:()=>rejected++});
    http.expectOne(url).flush({...ownedTracking,owner_user_id:99,events:[{...ownedTracking.events[0],actor_user_id:99}]},{headers:HEADERS});
    expect(rejected).toBe(1);
    auth.r102Tracking(2,4,1,{kind:'read'}).subscribe({error:()=>rejected++});
    const pending=http.expectOne(url);auth.selectCompany(3);pending.flush(pendingTracking,{headers:HEADERS});expect(rejected).toBe(2);
  });
  it.each([409,503])('tracking error %s does not expire the professional session',status=>{
    r102Login();let code=0;
    auth.r102Tracking(2,4,1,{kind:'take',expectedVersion:0}).subscribe({error:e=>code=e.status});
    http.expectOne(ORIGIN+'/api/v1/equipments/4/r102-recommendations/1/tracking').flush({}, {status,statusText:'Refused',headers:HEADERS});
    expect(code).toBe(status);expect(auth.authenticated()).toBe(true);
  });
  it.each([201,200])('uses scoped bearer and verifies a real R102 confirmation HTTP %s',status=>{
    r102Login();let value:unknown;
    const analysis={company_id:2,site_id:3,sensor_id:5,target_measurement_id:29,cutoff_utc:'2026-11-11T08:00:00Z'};
    auth.r102History(2,4,{kind:'record',body:{analysis,expected_business_sha256:historyHash}}).subscribe(result=>value=result);
    const request=http.expectOne(ORIGIN+'/api/v1/equipments/4/r102-recommendations');
    expect(request.request.method).toBe('POST');expect(request.request.headers.get('Authorization')).toBe('Bearer '+token);
    expect(request.request.headers.get('X-Company-ID')).toBe('2');expect(request.request.body).toEqual({analysis,expected_business_sha256:historyHash});
    request.flush({created:status===201,record:historyRecord},{status,statusText:'OK',headers:HEADERS});
    expect(value).toEqual({created:status===201,record:historyRecord});
  });
  it('reads paginated R102 history and refuses missing write permission before HTTP',()=>{
    r102Login(false);let value:unknown,status=0;
    auth.r102History(2,4,{kind:'list',page:1}).subscribe(result=>value=result);
    http.expectOne(ORIGIN+'/api/v1/equipments/4/r102-recommendations?page=1&page_size=20').flush(historyPage,{headers:HEADERS});
    expect(value).toEqual(historyPage);expect(auth.canRecordR102(2)).toBe(false);
    auth.r102History(2,4,{kind:'record',body:{analysis:{company_id:2,site_id:3,sensor_id:5,target_measurement_id:29,cutoff_utc:'2026-11-11T08:00:00Z'},expected_business_sha256:historyHash}}).subscribe({error:e=>status=e.status});
    expect(status).toBe(403);http.expectNone(()=>true);
  });
  it('rejects late R102 history after a company switch',()=>{
    r102Login(true,true);let value:unknown,status=0;
    auth.r102History(2,4,{kind:'list',page:1}).subscribe({next:v=>value=v,error:e=>status=e.status});
    const pending=http.expectOne(ORIGIN+'/api/v1/equipments/4/r102-recommendations?page=1&page_size=20');
    auth.selectCompany(3);pending.flush(historyPage,{headers:HEADERS});expect(status).toBe(403);expect(value).toBeUndefined();
  });
  it('passes the complete FastAPI R102 recipe through authenticated HTTP validation', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], companyId: 2,
      permissions: [...PROFILE.companies[0].permissions, 'predictions:read', 'predictions:analyze'] }] });
    let result: unknown, failure: unknown;
    auth.analyzeP101(4, { company_id: 2, site_id: 3, sensor_id: 5, target_measurement_id: 29,
      cutoff_utc: '2026-11-11T08:00:00Z' }).subscribe({ next: value => result = value, error: error => failure = error });
    const request = http.expectOne(ORIGIN + '/api/v1/equipments/4/p101-analysis');
    expect(request.request.headers.get('X-Company-ID')).toBe('2');
    expect(request.request.headers.get('Authorization')).toBe('Bearer ' + token);
    request.flush(fastapiRecipeResponse, { headers: HEADERS });
    expect(failure).toBeUndefined();
    expect(result).toEqual(fastapiRecipeResponse);
  });
  const p101Outcome = { equipment_id: 303, target_measurement_id: 11, protocol_version: 'p101-dev-stat-v1',
    persisted: false, synthetic: false, provenance_source: 'HTTP double',
    status: 'ABSTAINED', reason: 'INSUFFICIENT_HISTORY', reference_count: 2 };
  function p101Login(analyze = true, secondCompany = false) {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    const permissions = [...PROFILE.companies[0].permissions, 'predictions:read', ...(analyze ? ['predictions:analyze'] : [])];
    me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], permissions },
      ...(secondCompany ? [{ ...PROFILE.companies[0], companyId: 102, permissions }] : [])] });
    if (secondCompany) auth.selectCompany(101);
  }
  it('opens Predictions only with the company read grant and keeps analysis separately granted', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    expect(TestBed.inject(Router).serializeUrl(workspace('/predictions?company_id=101') as UrlTree)).toBe('/acces-refuse');
    auth.refreshProfile(); me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], permissions: [...PROFILE.companies[0].permissions, 'predictions:read'] }] });
    expect(workspace('/predictions?company_id=101')).toBe(true);
    expect(auth.canAnalyzeP101(101)).toBe(false);
    const sidebar = TestBed.runInInjectionContext(() => new SidebarComponent());
    expect(sidebar.items().find(i => i.id === 'predictions')?.status).toBe('available');
    expect(workspace('/predictions?company_id=999') instanceof UrlTree).toBe(true);
    const shell = PREPARATION_ROUTES.find(route => route.path === '' && route.children)!;
    expect(shell.children!.find(r => r.path === 'predictions')?.loadChildren).toBe(routes[0].children!.find(r => r.path === 'predictions')?.loadChildren);
  });
  it('does not require Dashboard grants merely to enter Predictions', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], permissions: ['predictions:read'] }] });
    expect(workspace('/predictions?company_id=101')).toBe(true);
    expect(auth.canAnalyzeP101(101)).toBe(false);
    const sidebar = TestBed.runInInjectionContext(() => new SidebarComponent());
    expect(sidebar.items().find(i => i.id === 'predictions')?.status).toBe('available');
    expect(workspace('/predictions/12?company_id=101') instanceof UrlTree).toBe(true);
  });
  it('authenticates only the exact prediction read and P101 write with request-local bearer', () => {
    p101Login();
    TestBed.inject(HttpClient).get('/api/v1/equipments/303/predictions', { params: { page: 1 } }).subscribe();
    const history = http.expectOne(ORIGIN + '/api/v1/equipments/303/predictions?page=1');
    expect(history.request.headers.get('Authorization')).toBe('Bearer ' + token);
    expect(history.request.headers.get('X-Company-ID')).toBe('101'); history.flush({}, { headers: HEADERS });
    let result: unknown;
    auth.analyzeP101(303, p101Body).subscribe(value => result = value);
    const request = http.expectOne(ORIGIN + '/api/v1/equipments/303/p101-analysis');
    expect(request.request.method).toBe('POST'); expect(request.request.body).toEqual(p101Body);
    expect(request.request.headers.get('Authorization')).toBe('Bearer ' + token);
    expect(request.request.headers.get('X-Company-ID')).toBe('101');
    expect(request.request.credentials).toBe('omit'); expect(request.request.redirect).toBe('error');
    expect(request.request.mode).toBe('same-origin'); expect(request.request.cache).toBe('no-store');
    request.flush(p101Outcome, { headers: HEADERS }); expect(result).toEqual(p101Outcome);
    for (const path of ['https://foreign.invalid/api/v1/equipments/303/predictions', '/api/v1/equipments/303/recommendations']) {
      TestBed.inject(HttpClient).get(path).subscribe();
      const foreign = http.expectOne(path); expect(foreign.request.headers.has('Authorization')).toBe(false); foreign.flush({});
    }
    TestBed.inject(HttpClient).post('/api/v1/equipments/303/p101-analysis', p101Body).subscribe();
    const generic = http.expectOne('/api/v1/equipments/303/p101-analysis');
    expect(generic.request.headers.has('Authorization')).toBe(false); generic.flush({});
  });
  it('refuses analysis without a grant, wrong company and browser-supplied provenance before transport', () => {
    p101Login(false); let status = 0;
    auth.analyzeP101(303, p101Body).subscribe({ error: e => status = e.status }); expect(status).toBe(403);
    auth.analyzeP101(303, { ...p101Body, company_id: 999 }).subscribe({ error: e => status = e.status }); expect(status).toBe(403);
    let invalid = false;
    auth.analyzeP101(303, { ...p101Body, ...{ synthetic: false } }).subscribe({ error: e => invalid = e instanceof TypeError });
    expect(invalid).toBe(true); http.expectNone(() => true);
  });
  it.each([401, 403, 422, 503])('preserves P101 HTTP %s and does not reflect private server diagnostics', status => {
    p101Login(); let errorStatus = 0, errorText = '';
    auth.analyzeP101(303, p101Body).subscribe({ error: e => { errorStatus = e.status; errorText = JSON.stringify(e); } });
    http.expectOne(ORIGIN + '/api/v1/equipments/303/p101-analysis').flush({ detail: 'private diagnostic' }, { status, statusText: 'Failure' });
    expect(errorStatus).toBe(status); expect(errorText).not.toContain('private diagnostic');
    if (status === 401) expect(auth.authenticated()).toBe(false);
    else { expect(auth.authenticated()).toBe(true); expect(auth.backendReady()).toBe(true); }
  });
  it.each(['logout', 'company', 'company-return'])('refuses late P101 responses after %s', change => {
    p101Login(true, true); let value: unknown, status = 0;
    auth.analyzeP101(303, p101Body).subscribe({ next: v => value = v, error: e => status = e.status });
    const pending = http.expectOne(ORIGIN + '/api/v1/equipments/303/p101-analysis');
    if (change === 'logout') auth.reset(); else { auth.selectCompany(102); if (change === 'company-return') auth.selectCompany(101); }
    pending.flush(p101Outcome, { headers: HEADERS }); expect(value).toBeUndefined(); expect(status).toBe(403);
  });
  it('keeps brand paragraphs readable under the actual Nebular typography rule', () => {
    const previousClass = document.body.className;
    const typography = document.createElement('style');
    // The emitted industrial-predict theme assigns this color directly to p.
    typography.textContent = '.nb-theme-industrial-predict p { color: #17253b; }';
    document.head.append(typography); document.body.classList.add('nb-theme-industrial-predict');
    try {
      const fixture = TestBed.createComponent(ProfessionalLoginComponent);
      fixture.detectChanges(); ready(); fixture.detectChanges();
      for (const selector of ['.product-identity p', '.brand-title', '.product-mark']) {
        expect(getComputedStyle(fixture.nativeElement.querySelector(selector)).color).toBe('rgb(255, 255, 255)');
      }
      for (const selector of ['.eyebrow', '.brand-description', '.brand-footer']) {
        expect(getComputedStyle(fixture.nativeElement.querySelector(selector)).color).toBe('rgb(186, 199, 220)');
      }
      fixture.destroy();
    } finally { typography.remove(); document.body.className = previousClass; }
  });
  it('opens Mes accès after a zero-grant login while keeping business and administration closed', () => {
    const fixture = TestBed.createComponent(ProfessionalLoginComponent);
    fixture.detectChanges(); ready();
    auth.loginLocal('pilot@example.invalid', password); issued();
    me({ ...PROFILE, companies: [{ ...PROFILE.companies[0], permissions: [] }] });
    expect(auth.authenticated()).toBe(true);
    expect(auth.profile()?.companies[0].permissions).toEqual([]);
    expect(auth.activeCompany()).toBeNull();
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledExactlyOnceWith(['/mes-acces'], { replaceUrl: true });
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.session-actions')).toBeNull();
    expect(fixture.nativeElement.textContent).toContain('Ouverture de votre espace autorisé');
    const home = TestBed.runInInjectionContext(() => professionalHomeGuard({} as ActivatedRouteSnapshot,
      {} as RouterStateSnapshot));
    expect(TestBed.inject(Router).serializeUrl(home as UrlTree)).toBe('/mes-acces');
    expect(workspace('/mes-acces')).toBe(true);
    for (const url of ['/equipments', '/measurements', '/utilisateurs', '/mes-acces?company_id=102']) {
      expect(workspace(url) instanceof UrlTree).toBe(true);
    }
    expect(auth.canViewCompanyUsers()).toBe(false);
    let status = 0;
    auth.loadCompanyUsers().subscribe({ error: error => status = error.status });
    expect(status).toBe(403);
    http.expectNone(ORIGIN + '/api/v1/professional/users?page=1');
    fixture.destroy();
  });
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
    expect(root.textContent).toContain('Ouvrez le lien de l’e-mail');
    captureRbac03Preview('professional-login', root);
    fixture.componentInstance.email.setValue('pilot@example.invalid');
    fixture.componentInstance.password.setValue(password); fixture.detectChanges();
    root.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
    expect(auth.message()).toBe('Vérification de vos identifiants…');
    expect(fixture.componentInstance.password.value).toBe('');
    issued(); expect(auth.authenticated()).toBe(false); me();
    expect(auth.profile()?.companies[0].companyId).toBe(101);
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledExactlyOnceWith(['/entreprises', 101, 'dashboard'], { replaceUrl: true });
    expect(browser.open).not.toHaveBeenCalled(); expect(writes).not.toHaveBeenCalled();
    auth.logout(); expect(auth.profile()).toBeNull();
    const logout = http.expectOne(ORIGIN + '/api/v1/auth/logout');
    expect(logout.request.headers.get('Authorization')).toBe('Bearer ' + token);
    logout.flush(null, { status: 204, statusText: 'No Content', headers: HEADERS });
    expect(auth.state()).toEqual({ status: 'anonymous', reason: 'signed-out' });
    fixture.destroy();
  });
  it.each([401, 403, 429, 503])('keeps the session closed on login refusal %s', status => {
    const fixture = TestBed.createComponent(ProfessionalLoginComponent);
    fixture.detectChanges(); ready(); auth.loginLocal('pilot@example.invalid', password);
    http.expectOne(ORIGIN + '/api/v1/auth/local/login').flush({ privateDetail: password }, { status, statusText: 'Denied' });
    expect(auth.authenticated()).toBe(false); expect(auth.profile()).toBeNull();
    expect(auth.message()).not.toContain(password);
    expect(auth.state().status).toBe(status === 429 || status === 503 ? 'error' : 'denied');
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.connection-panel').getAttribute('aria-busy')).toBe('false');
    expect(fixture.nativeElement.querySelector('#login-availability').getAttribute('role')).toBe('alert');
    expect(fixture.nativeElement.querySelector('form')).not.toBeNull();
    expect(TestBed.inject(Router).navigate).not.toHaveBeenCalled();
    http.expectNone(ORIGIN + '/api/v1/auth/me');
    fixture.destroy();
  });

  it('keeps the form loading from /me until navigation finishes, without a session flash or duplicate', async () => {
    let finish!: (success: boolean) => void;
    const navigation = vi.mocked(TestBed.inject(Router).navigate);
    navigation.mockImplementation(() => new Promise<boolean>(resolve => finish = resolve));
    const fixture = TestBed.createComponent(ProfessionalLoginComponent);
    fixture.detectChanges(); ready(); auth.loginLocal('pilot@example.invalid', password); issued();
    fixture.detectChanges();
    expect(fixture.componentInstance.loginBusy()).toBe(true);
    http.expectOne(ORIGIN + '/api/v1/auth/me').flush(PROFILE, { headers: HEADERS });
    // Even before the navigation effect is flushed, the authenticated view stays hidden.
    expect(fixture.componentInstance.redirecting()).toBe(true);
    fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.querySelector('.connection-panel')?.getAttribute('aria-busy')).toBe('true');
    expect(root.querySelector<HTMLButtonElement>('button[type=submit]')?.disabled).toBe(true);
    expect(root.querySelector('form')).not.toBeNull();
    expect(root.textContent).not.toContain('Votre session professionnelle est ouverte');
    expect(root.querySelector('.session-status, .session-actions')).toBeNull();
    expect(navigation).toHaveBeenCalledExactlyOnceWith(['/entreprises', 101, 'dashboard'], { replaceUrl: true });
    finish(true); await Promise.resolve(); TestBed.tick(); fixture.detectChanges();
    expect(fixture.componentInstance.redirecting()).toBe(true);
    expect(navigation).toHaveBeenCalledTimes(1);
    fixture.destroy();
    expect(auth.authenticated()).toBe(true);
  });

  it('preserves management of an existing session and only opens an explicitly selected authorized Dashboard', () => {
    ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    const fixture = TestBed.createComponent(ProfessionalLoginComponent);
    fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    const navigation = TestBed.inject(Router).navigate;
    expect(navigation).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain('Votre session professionnelle est ouverte');
    expect(fixture.nativeElement.textContent).toContain('Vérifier la session');
    expect(fixture.nativeElement.textContent).toContain('Se déconnecter');
    fixture.componentInstance.openDashboard(102);
    expect(navigation).not.toHaveBeenCalled();
    auth.refreshProfile(); me(); fixture.detectChanges();
    expect(navigation).not.toHaveBeenCalled();
    fixture.componentInstance.openDashboard(101); fixture.detectChanges();
    expect(navigation).toHaveBeenCalledExactlyOnceWith(['/entreprises', 101, 'dashboard'], { replaceUrl: true });
    fixture.destroy();
  });

  it.each(['cancelled', 'rejected', 'returned-to-login'])('releases loading after navigation is %s without retrying in a loop', async outcome => {
    const router = TestBed.inject(Router);
    const navigation = vi.mocked(router.navigate);
    if (outcome === 'rejected') navigation.mockRejectedValue(new Error('synthetic navigation failure'));
    else navigation.mockResolvedValue(outcome === 'returned-to-login');
    if (outcome === 'returned-to-login') vi.spyOn(router, 'url', 'get').mockReturnValue('/connexion');
    const fixture = TestBed.createComponent(ProfessionalLoginComponent);
    fixture.detectChanges(); ready(); auth.loginLocal('pilot@example.invalid', password); issued(); me();
    await Promise.resolve(); await Promise.resolve();
    TestBed.tick(); fixture.detectChanges(); TestBed.tick(); fixture.detectChanges();
    expect(navigation).toHaveBeenCalledTimes(1);
    expect(fixture.componentInstance.loginBusy()).toBe(false);
    expect(fixture.nativeElement.querySelector('#login-availability').getAttribute('role')).toBe('alert');
    expect(fixture.nativeElement.textContent).toContain('La navigation n’a pas abouti');
    expect(fixture.nativeElement.querySelector('.session-actions')).not.toBeNull();
    expect(auth.authenticated()).toBe(true);
    fixture.destroy();
  });

  it.each([false, true])('uses real guards and replaces Connexion in history (zero grants: %s)', async zeroGrants => {
    vi.useRealTimers();
    const router = TestBed.inject(Router);
    vi.mocked(router.navigate).mockRestore();
    router.resetConfig([
      { path: 'avant', component: LoginDestinationStub },
      { path: 'connexion', component: ProfessionalLoginComponent },
      { path: '', canActivateChild: [professionalWorkspaceGuard], children: [
        { path: 'entreprises/:companyId/dashboard', component: LoginDestinationStub, canActivate: [professionalDashboardGuard] },
        { path: 'mes-acces', component: LoginDestinationStub },
      ] },
    ]);
    const harness = await RouterTestingHarness.create('/avant');
    // The harness navigates directly; install the browser-history listener normally set at bootstrap.
    router.initialNavigation();
    await harness.navigateByUrl('/connexion'); ready();
    auth.loginLocal('pilot@example.invalid', password); issued();
    me(zeroGrants ? { ...PROFILE, companies: [{ ...PROFILE.companies[0], permissions: [] }] } : PROFILE);
    harness.detectChanges(); await harness.fixture.whenStable();
    expect(router.url).toBe(zeroGrants ? '/mes-acces' : '/entreprises/101/dashboard');
    expect(harness.routeNativeElement?.textContent).toContain('Espace autorisé');
    expect(auth.authenticated()).toBe(true);
    const backNavigation = firstValueFrom(router.events.pipe(filter(event => event instanceof NavigationEnd)));
    TestBed.inject(Location).back(); await backNavigation; await harness.fixture.whenStable();
    expect(router.url).toBe('/avant');
    expect(auth.authenticated()).toBe(true);
  }, 15_000);

  it('keeps session management available when a real destination guard refuses navigation', async () => {
    vi.useRealTimers();
    const router = TestBed.inject(Router);
    vi.mocked(router.navigate).mockRestore();
    router.resetConfig([
      { path: 'connexion', component: ProfessionalLoginComponent },
      { path: 'entreprises/:companyId/dashboard', component: LoginDestinationStub,
        canActivate: [professionalDashboardGuard, () => false] },
    ]);
    const harness = await RouterTestingHarness.create('/connexion'); ready();
    const navigation = vi.spyOn(router, 'navigate');
    auth.loginLocal('pilot@example.invalid', password); issued(); me();
    harness.detectChanges(); await harness.fixture.whenStable(); harness.detectChanges();
    expect(router.url).toBe('/connexion');
    expect(navigation).toHaveBeenCalledTimes(1);
    expect(harness.routeNativeElement?.textContent).toContain('La navigation n’a pas abouti');
    expect(harness.routeNativeElement?.querySelector('.session-actions')).not.toBeNull();
    expect(harness.routeNativeElement?.textContent).not.toContain('Espace autorisé');
    expect(auth.authenticated()).toBe(true);
  }, 15_000);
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
    const shell = PREPARATION_ROUTES.find(route => route.path === '' && route.children)!;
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
  it('starts PI-01 from the professional menu with the guarded company and authenticated transport', async () => {
    vi.useRealTimers();
    r102Login(false, true);
    vi.mocked(TestBed.inject(Router).navigate).mockRestore();
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    const h = await RouterTestingHarness.create('/acces-refuse');
    const entry = h.routeNativeElement!.querySelector<HTMLAnchorElement>('nav a[href^="/predictive-insights"]');
    expect(entry).not.toBeNull();
    await h.navigateByUrl(entry!.getAttribute('href')!);
    expect(TestBed.inject(Router).url).toBe('/predictive-insights?company_id=2');
    const router = TestBed.inject(Router);
    expect(router.routerState.snapshot.root.queryParamMap.get('company_id')).toBe('2');
    const sites = http.expectOne(r => r.url.startsWith(ORIGIN + '/api/v1/sites?'));
    expect(sites.request.headers.get('X-Company-ID')).toBe('2');
    sites.flush({ items: [], page: 1, pages: 0, total: 0, page_size: 100 }, { headers: HEADERS });
    const req = http.expectOne(r => r.url.startsWith(ORIGIN + '/api/v1/predictive-insights?'));
    expect(req.request.headers.get('X-Company-ID')).toBe('2');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + token);
    req.flush({ company_id: 2, evaluated_at: '2026-12-19T12:00:00Z', sites: [], items: [],
      page: 1, page_size: 20, pages: 0, indicators: { total: 0, action_required: 0, statistical_deviation: 0, coverage_gap: 0 },
      capabilities: { failure_risk: { status: 'NOT_QUALIFIED', reason: 'PI_ML_06_OPERATIONAL_NO_GO' },
        health_score: { status: 'DESCRIPTIVE_ONLY', reason: 'PI_ML_07_OBSERVABLE_CONDITION_ONLY' },
        rul: { status: 'NOT_QUALIFIED', reason: 'PI_ML_08_PREDICTIVE_AND_OPERATIONAL_NO_GO' } },
    }, { headers: HEADERS });
    h.detectChanges();
    expect(h.routeNativeElement?.textContent).toContain('Aucun équipement');
    expect(h.routeNativeElement?.querySelector('app-insights app-loading-state')).toBeNull();
  }, 15_000);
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
    expect(root.textContent).toContain('Nom de l’entreprise indisponible');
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
      expect(preset.queryParams).toEqual({ page: '2', search: 'groupe', company_id: '101' });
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
          if (url.pathname === '/api/v1/sensors/write-capabilities') {
            expect(req.request.headers.get('X-Company-ID')).toBe('2');
            req.flush({company_id:2,can_create:false,can_update:false},{headers:HEADERS});
            continue;
          }
          if (url.pathname === '/api/v1/ingestion-management/measurements/13/provenance') {
            expect(req.request.headers.get('X-Company-ID')).toBe('2');
            req.flush({company_id:2,measurement_id:13,documented:false,provenance:null},{headers:HEADERS});
            continue;
          }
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
    else if (singular === 'sensor') expect(harness.routeNativeElement!.querySelector('.sensor-edit')).toBeNull();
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

  it('keeps menus closed while restoring and offers Mes accès on 403 for a profile without business access',async()=>{
    vi.useRealTimers();ready();
    const sidebar=TestBed.createComponent(SidebarComponent);sidebar.detectChanges();
    expect(sidebar.nativeElement.querySelectorAll('nav a')).toHaveLength(0);
    auth.loginLocal('pilot@example.invalid',password);issued();sidebar.detectChanges();
    expect(sidebar.nativeElement.querySelectorAll('nav a')).toHaveLength(0);
    me({...PROFILE,companies:[{...PROFILE.companies[0],permissions:[]}]});sidebar.detectChanges();
    expect([...sidebar.nativeElement.querySelectorAll('nav a')].map((a:any)=>a.textContent.trim())).toEqual(['Mes accès']);
    expect(sidebar.nativeElement.textContent).not.toContain('À venir');
    vi.mocked(TestBed.inject(Router).navigate).mockRestore();vi.spyOn(window,'scrollTo').mockImplementation(()=>{});
    const harness=await RouterTestingHarness.create('/acces-refuse');harness.detectChanges();
    const link=harness.routeNativeElement!.querySelector<HTMLAnchorElement>('.dashboard-link')!;
    expect(link.textContent).toBe('Retour à Mes accès');expect(link.getAttribute('href')).toBe('/mes-acces');
    await harness.navigateByUrl('/mes-acces');
    // The profile remains denied business access; the access page may read its own grants.
    for(const r of http.match(()=>true))r.flush({}, {status:403,statusText:'Forbidden'});
    expect(TestBed.inject(Router).url).toBe('/mes-acces');sidebar.destroy();
  },15_000);

});
