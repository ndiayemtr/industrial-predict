import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { importProvidersFrom, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { By, Title } from '@angular/platform-browser';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { provideRouter, Router, RouterOutlet } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { NbSidebarModule, NbThemeModule } from '@nebular/theme';
import { PREPARATION_ROUTES } from '../../app.routes';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PlatformAuthService } from '../platform/platform-auth.service';
import { AlertsListComponent } from './alerts-list.component';
import { AlertDetailComponent } from './alert-detail.component';

// Angular integration tests in JSDOM with HTTP fixtures; no browser or DEV calls.
describe('AL-01 actual professional routing regression', () => {
  let http: HttpTestingController;
  let auth: any;
  beforeEach(() => {
    const company = { companyId: 2, displayName: 'Entreprise de recette', permissions: ['assets:read', 'measurements:read', 'predictions:read'] };
    auth = { localEnabled: () => true, backendReady: () => true, authenticated: () => true,
      activeCompany: signal(company), accessCompany: () => company, canViewCompanyUsers: () => false,
      selectCompany: vi.fn((id: number) => id === 2), logout: vi.fn() };
    TestBed.configureTestingModule({ providers: [provideRouter(PREPARATION_ROUTES), provideHttpClient(), provideHttpClientTesting(),
      provideNoopAnimations(), importProvidersFrom(NbThemeModule.forRoot({ name: 'default' }), NbSidebarModule.forRoot()),
      { provide: ProfessionalAuthService, useValue: auth }, { provide: PlatformAuthService, useValue: { authenticated: () => false } }] });
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => { http.expectNone(r => r.method !== 'GET'); http.verify(); vi.restoreAllMocks(); });
  async function settle(h: RouterTestingHarness) { h.fixture.detectChanges(); TestBed.tick(); await h.fixture.whenStable(); h.fixture.detectChanges(); }
  function activeComponent(h: RouterTestingHarness) {
    return h.routeDebugElement!.query(By.directive(RouterOutlet)).injector.get(RouterOutlet).component;
  }
  it.each(['/alerts', '/alerts?company_id=2'])('resolves %s through the real guarded professional tree into AL-01', async path => {
    const h = await RouterTestingHarness.create(path); await settle(h);
    expect(activeComponent(h)).toBeInstanceOf(AlertsListComponent);
    expect(h.routeNativeElement!.querySelector('app-alerts-list')).not.toBeNull();
    expect(h.routeNativeElement!.querySelector('app-not-found')).toBeNull();
    const request = http.expectOne(r => r.url === '/api/v1/alerts' && r.params.get('company_id') === '2');
    request.flush({ items: [], indicators: { total: 0, new: 0, acknowledged: 0, critical_new: null }, total: 0, page: 1, page_size: 20, pages: 0, sites: [], equipments: [], severities: [] });
    await settle(h);
    expect(TestBed.inject(Router).url).toBe('/alerts?company_id=2');
    expect(TestBed.inject(Title).getTitle()).toBe('Alertes | Industrial Predict AI');
    expect(h.routeNativeElement!.querySelector('app-sidebar a.is-active')?.getAttribute('href')).toBe('/alerts');
    expect(h.routeNativeElement!.textContent).toContain('Aucune alerte dans ce périmètre');
    expect(auth.selectCompany).toHaveBeenCalledWith(2);
  });
  it('resolves the lazy detail route with the same guards and company', async () => {
    const h = await RouterTestingHarness.create('/alerts/40?company_id=2'); await settle(h);
    expect(activeComponent(h)).toBeInstanceOf(AlertDetailComponent);
    expect(h.routeNativeElement!.querySelector('app-alert-detail')).not.toBeNull();
    http.expectNone(r => r.url === '/api/v1/alerts/indicators');
    http.expectOne('/api/v1/alerts/40?company_id=2').flush({}, { status: 404, statusText: 'Not found' });
    await settle(h);
    expect(TestBed.inject(Router).url).toBe('/alerts/40?company_id=2');
    expect(TestBed.inject(Title).getTitle()).toBe('Détail de l’alerte | Industrial Predict AI');
  });
  it.each(['assets:read', 'measurements:read', 'predictions:read'])('denies the real route without %s before business HTTP', async missing => {
    const c = auth.activeCompany(); auth.activeCompany.set({ ...c, permissions: c.permissions.filter((p: string) => p !== missing) });
    const h = await RouterTestingHarness.create('/alerts?company_id=2'); await settle(h);
    expect(TestBed.inject(Router).url).toBe('/acces-refuse');
    expect(h.routeNativeElement!.querySelector('app-alerts-list')).toBeNull();
    http.expectNone(r => r.url.startsWith('/api/v1/alerts'));
  });
  it('retains the wildcard for an actually unknown professional path', async () => {
    const h = await RouterTestingHarness.create('/al01-unknown'); await settle(h);
    expect(TestBed.inject(Title).getTitle()).toBe('Page introuvable | Industrial Predict AI');
    expect(h.routeNativeElement!.querySelector('app-alerts-list')).toBeNull();
    http.expectNone(r => r.url.startsWith('/api/'));
  });
});
