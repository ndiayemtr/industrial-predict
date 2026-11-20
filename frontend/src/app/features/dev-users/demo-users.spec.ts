import { HttpClient, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { demoUsersRoutes } from './demo-users.routes';
import { vi } from 'vitest';
import { DemoUsersComponent } from './demo-users.component';
import { DEV_HTTP, DEV_ORIGIN, DEV_WINDOW, DemoUsersService } from './demo-users.service';

const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
const profile = (user: 'A' | 'B') => ({ user, label: 'Utilisateur ' + user,
  company: { id: user === 'A' ? 1 : 2, name: 'INDUSTRIE DEMO ' + user, code: 'UI47-COMP-' + user } });
const snapshot = (user: 'A' | 'B') => ({ company: profile(user).company,
  kpis: { sites: user === 'A' ? 2 : 1, equipments: user === 'A' ? 3 : 1, sensors: 2, activeSensors: 2, measurements: 6 },
  sites: [{ code: 'SITE-' + user, name: 'Site ' + user }], equipments: [], sensors: [], measurements: [] });

describe('DEV-USERS-02 standalone UI and isolated memory session', () => {
  let http: HttpTestingController;
  let service: DemoUsersService;
  beforeEach(() => {
    vi.useFakeTimers();
    TestBed.configureTestingModule({ imports: [DemoUsersComponent], providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter(demoUsersRoutes),
      { provide: DEV_HTTP, useExisting: HttpClient },
      { provide: DEV_WINDOW, useValue: { location: { origin: DEV_ORIGIN } } },
    ] });
    http = TestBed.inject(HttpTestingController); service = TestBed.inject(DemoUsersService);
  });
  afterEach(() => { http.verify(); vi.restoreAllMocks(); vi.useRealTimers(); });
  function initialize(): void {
    http.expectOne(DEV_ORIGIN + '/api/dev-users/users').flush({ mode: 'dev-users', identityVerified: false,
      users: [profile('A'), profile('B')] }, { headers: HEADERS });
  }
  function select(user: 'A' | 'B'): void {
    const req = http.expectOne(DEV_ORIGIN + '/api/dev-users/session');
    expect(req.request.body).toEqual({ user });
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({ mode: 'dev-users', identityVerified: false, token: 'dev-users-v1.' + user.repeat(43),
      expiresIn: 1800, profile: profile(user) }, { headers: HEADERS });
  }
  function dashboard(user: 'A' | 'B'): void {
    const req = http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/' + profile(user).company.id + '/dashboard');
    expect(req.request.headers.get('Authorization')).toBe('Bearer dev-users-v1.' + user.repeat(43));
    expect(req.request.credentials).toBe('omit'); expect(req.request.cache).toBe('no-store');
    expect(req.request.redirect).toBe('error');
    req.flush(snapshot(user), { headers: HEADERS });
  }

  it('renders A, logs out, then renders only B with a permanent demo banner', async () => {
    const fixture = TestBed.createComponent(DemoUsersComponent); fixture.detectChanges(); initialize(); fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.querySelector('.demo-banner')?.textContent).toBe('DÉMONSTRATION LOCALE — identité non vérifiée');
    const choices = root.querySelectorAll<HTMLButtonElement>('.user-choice');
    expect(choices).toHaveLength(2); choices[0].click(); select('A'); dashboard('A');
    await TestBed.inject(Router).navigateByUrl('/demo'); fixture.detectChanges();
    expect(root.textContent).toContain('INDUSTRIE DEMO A'); expect(root.textContent).not.toContain('INDUSTRIE DEMO B');
    expect(root.querySelectorAll('app-dashboard-kpi-card')).toHaveLength(4);
    await TestBed.inject(Router).navigateByUrl('/demo/equipments'); fixture.detectChanges();
    const equipmentA = http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/equipments');
    expect(equipmentA.request.headers.get('Authorization')).toBe('Bearer dev-users-v1.' + 'A'.repeat(43));
    equipmentA.flush({ company: profile('A').company, items: [
      { id: 1, site_id: 1, site_name: 'Production A', name: 'Pompe A', code: 'P-A', equipment_type: 'pump', status: 'operational', criticality: 'high' },
      { id: 2, site_id: 1, site_name: 'Production A', name: 'Compresseur A', code: 'C-A', equipment_type: 'compressor', status: 'maintenance', criticality: 'critical' },
      { id: 3, site_id: 2, site_name: 'Logistique A', name: 'Convoyeur A', code: 'V-A', equipment_type: 'conveyor', status: 'out_of_service', criticality: 'medium' },
    ] }, { headers: HEADERS }); fixture.detectChanges();
    expect(root.querySelector('app-equipments-list')).not.toBeNull();
    expect(root.querySelectorAll('tbody tr')).toHaveLength(3);
    expect(root.textContent).toContain('Logistique A'); expect(root.textContent).toContain('P-A');
    expect(root.textContent).not.toContain('Nouvel équipement');
    expect(root.querySelector('#equipments-company')).toBeNull();
    await TestBed.inject(Router).navigateByUrl('/demo'); fixture.detectChanges();
    expect(root.querySelector('app-equipments-list')).toBeNull();
    expect(root.querySelectorAll('app-dashboard-kpi-card')).toHaveLength(4);
    const logout = Array.from(root.querySelectorAll('button')).find(b => b.textContent === 'Se déconnecter')!;
    logout.click(); fixture.detectChanges();
    expect(root.textContent).not.toContain('Site A'); expect(service.data()).toBeNull();
    const req = http.expectOne(DEV_ORIGIN + '/api/dev-users/logout');
    expect(req.request.headers.get('Authorization')).toBe('Bearer dev-users-v1.' + 'A'.repeat(43));
    req.flush(null, { status: 204, statusText: 'No Content' }); fixture.detectChanges();
    root.querySelectorAll<HTMLButtonElement>('.user-choice')[1].click(); select('B'); dashboard('B'); fixture.detectChanges();
    expect(root.textContent).toContain('INDUSTRIE DEMO B'); expect(root.textContent).not.toContain('INDUSTRIE DEMO A');
    expect(root.textContent).not.toContain('Site A'); expect(root.querySelector('.demo-banner')).not.toBeNull();
    await TestBed.inject(Router).navigateByUrl('/demo/equipments'); fixture.detectChanges();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/2/equipments').flush({ company: profile('B').company, items: [
      { id: 1, site_id: 1, site_name: 'Énergie B', name: 'Groupe B', code: 'G-B', equipment_type: 'generator', status: 'operational', criticality: 'low' },
    ] }, { headers: HEADERS }); fixture.detectChanges();
    expect(root.querySelectorAll('tbody tr')).toHaveLength(1);
    expect(root.textContent).toContain('Groupe B'); expect(root.textContent).not.toContain('Pompe A');
    expect(root.querySelector('app-equipments-list')).not.toBeNull();
    fixture.destroy();
  });
  it.each([401, 403])('clears Dashboard on server denial %s', status => {
    service.initialize(); initialize(); service.select('A'); select('A'); dashboard('A');
    service.refresh();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/dashboard').flush({}, { status, statusText: 'Denied' });
    expect(service.profile()).toBeNull(); expect(service.data()).toBeNull();
  });
  it('expires locally and cancels pending reads without browser persistence', () => {
    const set = vi.spyOn(Storage.prototype, 'setItem');
    service.initialize(); initialize(); service.select('A'); select('A'); dashboard('A');
    vi.advanceTimersByTime(1800_000);
    expect(service.profile()).toBeNull(); expect(service.data()).toBeNull(); expect(set).not.toHaveBeenCalled();
    service.refresh(); http.expectNone(() => true);
  });
  it('never uses a professional bearer and does not reopen on reload', () => {
    service.initialize(); initialize(); expect(service.profile()).toBeNull();
    TestBed.inject(HttpClient).get('/unrelated').subscribe();
    const req = http.expectOne('/unrelated'); expect(req.request.headers.has('Authorization')).toBe(false); req.flush({});
  });
  it('hides data immediately even when server logout cannot be confirmed', () => {
    service.initialize(); initialize(); service.select('A'); select('A'); dashboard('A'); service.logout();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/logout').flush({}, { status: 503, statusText: 'Unavailable' });
    expect(service.data()).toBeNull(); expect(service.profile()).toBeNull(); expect(service.message()).toContain('non confirmée');
  });
  it('cancels an in-flight A Dashboard on logout before allowing B', () => {
    service.initialize(); initialize(); service.select('A'); select('A');
    const old = http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/dashboard');
    service.logout();
    expect(old.cancelled).toBe(true); expect(service.data()).toBeNull();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/logout').flush(null, { status: 204, statusText: 'No Content' });
    service.select('B'); select('B'); dashboard('B');
    expect(service.data()?.company.id).toBe(2);
  });
  it('refuses a Dashboard response with another company scope', () => {
    service.initialize(); initialize(); service.select('A'); select('A');
    http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/dashboard').flush(snapshot('B'), { headers: HEADERS });
    expect(service.data()).toBeNull(); expect(service.profile()).toBeNull();
    expect(service.message()).toContain('incohérent');
  });
  it.each([401, 403])('clears equipment state and session on denial %s', status => {
    service.initialize(); initialize(); service.select('A'); select('A'); dashboard('A');
    service.refreshEquipments();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/equipments').flush({}, { status, statusText: 'Denied' });
    expect(service.profile()).toBeNull(); expect(service.equipmentState().status).toBe('idle');
  });
  it('cancels equipment reads on logout and clears all equipment data', () => {
    service.initialize(); initialize(); service.select('A'); select('A'); dashboard('A');
    service.refreshEquipments();
    const pending = http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/equipments');
    service.logout(); expect(pending.cancelled).toBe(true);
    expect(service.equipmentState().status).toBe('idle');
    http.expectOne(DEV_ORIGIN + '/api/dev-users/logout').flush(null, { status: 204, statusText: 'No Content' });
  });
  it('rejects an equipment response for another company', () => {
    service.initialize(); initialize(); service.select('A'); select('A'); dashboard('A');
    service.refreshEquipments();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/equipments').flush({ company: profile('B').company, items: [] }, { headers: HEADERS });
    expect(service.profile()).toBeNull(); expect(service.equipmentState().status).toBe('idle');
  });
  it('offers a retry after an equipment service failure', () => {
    service.initialize(); initialize(); service.select('A'); select('A'); dashboard('A');
    service.refreshEquipments();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/equipments').flush({}, { status: 503, statusText: 'Unavailable' });
    expect(service.equipmentState().status).toBe('error');
    service.refreshEquipments();
    http.expectOne(DEV_ORIGIN + '/api/dev-users/companies/1/equipments').flush({ company: profile('A').company, items: [] }, { headers: HEADERS });
    expect(service.equipmentState().status).toBe('empty');
  });

});
