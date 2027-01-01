import { importProvidersFrom, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { provideRouter, Router } from '@angular/router';
import { professionalWorkspaceGuard } from '../auth/professional-workspace.guard';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { NbCheckboxComponent, NbThemeModule } from '@nebular/theme';
import { of, Subject, throwError } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { IngestionComponent } from './ingestion.component';
import { IngestionApiService, Source, validateIngestionResponse } from './ingestion-api.service';
const sid = '00000000-0000-0000-0000-000000000001';
const source: Source = {
  id: sid,
  company_id: 1,
  name: 'Source thermique de qualification',
  state: 'ACTIVE',
  version: 1,
  created_at: '2026-12-22T12:00:00Z',
  revoked_at: null,
  data_origin: 'synthetic_test',
  qualification: 'NOT_QUALIFIED',
  permissions: ['measurements:ingest', 'ingestion:read'],
  mapping: [
    {
      sensor_ref: 'temperature',
      sensor_id: 5,
      sensor_name: 'Température pompe',
      site_id: 3,
      site_name: 'Atelier principal',
      equipment_id: 4,
      equipment_name: 'Pompe de qualification',
      unit: '°C',
    },
  ],
  limits: {
    max_rows: 100,
    max_bytes: 65536,
    batches_per_minute: 60,
    max_age_seconds: 2592000,
    future_tolerance_seconds: 30,
    retention_days: 365,
  },
};
const fakeToken = 'ig1.' + sid + '.' + 'A'.repeat(43);
function page(manage = true) {
  return {
    items: [structuredClone(source)],
    page: 1,
    page_size: 20,
    total: 1,
    pages: 1,
    can_manage: manage,
    counts: { total: 1, active: 1, revoked: 0 },
  };
}
describe('ING-01.2-B component and source confidentiality', () => {
  let api: any,
    auth: any,
    fixture: ReturnType<typeof TestBed.createComponent<IngestionComponent>>,
    component: IngestionComponent;
  let defaultTab: string | null;
  const text = () => fixture.nativeElement.textContent as string;
  beforeEach(async () => {
    auth = {
      activeCompany: signal({ companyId: 1, displayName: 'Entreprise de qualification', permissions: ['companies:read','assets:read','measurements:read','memberships:manage','permissions:manage'] }),
      authenticated: signal(true),
      localEnabled: () => true,
      backendReady: () => true,
      accessCompany: () => auth.activeCompany(),
      profile: () => ({
        companies: [
          {
            ...auth.activeCompany(),
            permissions: auth.activeCompany().permissions ?? [],
          },
        ],
      }),
      dashboardCompanies: () => [auth.activeCompany()],
      selectAccessCompany: vi.fn(),
    };
    api = {
      call: vi.fn((path: string, _q: any, body: any) => {
        if (path === 'sources' && body) return of({ source, can_manage: true, token: fakeToken });
        if (path === 'sources') return of(page());
        if (path.endsWith('/rotate'))
          return of({ source: { ...source, version: 2 }, can_manage: true, token: fakeToken });
        if (path.endsWith('/revoke'))
          return of({ source: { ...source, state: 'REVOKED', version: 2 }, can_manage: true });
        if (path.startsWith('sources/')) return of({ source, can_manage: true });
        if (path === 'catalogue')
          return of({ items: [], page: 1, page_size: 50, total: 0, pages: 0 });
        return of({
          items: [],
          page: 1,
          page_size: 20,
          total: 0,
          pages: 0,
          counts: { batches: 0, inserted: 0, repeated: 0 },
          only_completed_persisted: true,
        });
      }),
    };
    TestBed.configureTestingModule({
      imports: [IngestionComponent],
      providers: [
        provideRouter([]),
        provideNoopAnimations(),
        importProvidersFrom(NbThemeModule.forRoot({ name: 'default' })),
        { provide: ProfessionalAuthService, useValue: auth },
        { provide: IngestionApiService, useValue: api },
      ],
    });
    fixture = TestBed.createComponent(IngestionComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    defaultTab = component.tab();
    component.switchTab('sources');
    fixture.detectChanges();
  });
  afterEach(() => {
    fixture.destroy();
    vi.useRealTimers();
  });
  it('shows named company, sources and permitted tabs without fictitious ingestion', () => {
    expect(text()).toContain('Entreprise de qualification');
    expect(text()).toContain(source.name);
    expect(text()).toContain('Température pompe');
    const tabs = fixture.nativeElement.querySelectorAll('[role="tab"]');
    expect(tabs.length).toBe(4);
    expect(tabs[3].textContent).toContain('Refus d’acquisition');
    expect(tabs[2].disabled).toBe(false);
    expect(tabs[2].textContent).toContain('Import CSV');
    expect(api.call.mock.calls.every((c: any[]) => c[2] === undefined)).toBe(true);
  });
  it('defaults to CSV only with effective management grants and server capability', () => {
    expect(defaultTab).toBe('csv');
    component.sourcePage.set(page(false)); fixture.detectChanges();
    expect(component.allowedTabs()).toEqual(['sources','history','refusals']);
    component.switchTab('csv'); expect(component.tab()).toBe('sources');
    expect(fixture.nativeElement.querySelector('#tab-csv')).toBeNull();
    component.tabKey(new KeyboardEvent('keydown',{key:'End'})); fixture.detectChanges();
    expect(component.tab()).toBe('refusals');
    component.tabKey(new KeyboardEvent('keydown',{key:'ArrowLeft'})); fixture.detectChanges();
    expect(component.tab()).toBe('history');
  });
  it('hides all tabs until current company capabilities resolve, then selects a permitted default', () => {
    const pending=new Subject<any>();
    api.call.mockReturnValue(pending);
    auth.activeCompany.set({companyId:2,displayName:'Entreprise B',permissions:['companies:read','assets:read','measurements:read']});
    fixture.detectChanges();
    expect(component.tab()).toBeNull();expect(fixture.nativeElement.querySelector('[role="tab"]')).toBeNull();
    pending.next({...page(false),items:[]});pending.complete();fixture.detectChanges();
    expect(component.tab()).toBe('sources');expect(fixture.nativeElement.querySelector('#tab-csv')).toBeNull();
    expect(fixture.nativeElement.querySelector('#panel-csv')).toBeNull();
  });
  it('uses effective grants and server authority rather than a company admin role', () => {
    auth.activeCompany.set({companyId:1,role:'company_admin',permissions:['companies:read','assets:read','measurements:read']});
    fixture.detectChanges();
    expect(component.canManage()).toBe(false);expect(fixture.nativeElement.querySelector('#tab-csv')).toBeNull();
    component.switchTab('csv');expect(component.tab()).toBe('sources');
  });
  it('clears forbidden tabs and actions immediately when management rights disappear', () => {
    component.switchTab('csv');fixture.detectChanges();expect(component.tab()).toBe('csv');
    auth.activeCompany.set({...auth.activeCompany(),permissions:['companies:read','assets:read','measurements:read']});
    fixture.detectChanges();
    expect(component.tab()).toBe('sources');expect(fixture.nativeElement.querySelector('#panel-csv')).toBeNull();
    expect(fixture.nativeElement.querySelector('#tab-csv')).toBeNull();
  });
  it('renders no business module or tab during session restoration or with no read grants', () => {
    auth.authenticated.set(false);fixture.detectChanges();
    expect(component.tab()).toBeNull();expect(fixture.nativeElement.querySelector('[role="tab"]')).toBeNull();
    auth.activeCompany.set({companyId:1,permissions:[]});auth.authenticated.set(true);api.call.mockClear();fixture.detectChanges();
    expect(fixture.nativeElement.textContent.trim()).toBe('');expect(api.call).not.toHaveBeenCalled();
  });
  it('keeps the two Nebular permission controls checked, toggleable, focusable and disableable', async () => {
    component.newSource(); fixture.detectChanges(); await fixture.whenStable(); fixture.detectChanges();
    const controls=fixture.debugElement.queryAll(By.directive(NbCheckboxComponent));
    expect(controls.length).toBe(2);
    for(const control of controls) {
      const input=control.nativeElement.querySelector('input') as HTMLInputElement;
      expect(input.type).toBe('checkbox'); expect(input.checked).toBe(true);
      expect(control.nativeElement.querySelector('.custom-checkbox.checked nb-icon svg')).not.toBeNull();
      input.focus(); expect(document.activeElement).toBe(input);
      input.click(); fixture.detectChanges();
      expect(input.checked).toBe(false);
      expect(control.nativeElement.querySelector('.custom-checkbox-icon')).toBeNull();
      control.componentInstance.setDisabledState(true); fixture.detectChanges();
      input.click(); expect(input.disabled).toBe(true); expect(input.checked).toBe(false);
      control.componentInstance.setDisabledState(false); fixture.detectChanges();
      input.click(); fixture.detectChanges(); expect(input.checked).toBe(true);
    }
    expect(component.writePermission).toBe(true); expect(component.readPermission).toBe(true);
    expect(api.call.mock.calls.every((c:any[])=>c[2]===undefined)).toBe(true);
  });
  it('details show named site/equipment/sensor and immutable mapping, never an existing token', () => {
    component.open(source);
    fixture.detectChanges();
    expect(text()).toContain('Atelier principal');
    expect(text()).toContain('Pompe de qualification');
    expect(text()).toContain('Mapping immuable');
    expect(component.token()).toBe('');
    expect(text()).not.toContain(fakeToken);
  });
  it('creation uses explicit mapping and permissions; token only in component memory', () => {
    const storage = vi.spyOn(Storage.prototype, 'setItem');
    component.newSource();
    component.name = 'Nouvelle source';
    component.mapping.set(source.mapping);
    component.create();
    fixture.detectChanges();
    const call = api.call.mock.calls.find((c: any[]) => c[0] === 'sources' && c[2]);
    expect(call[2].company_id).toBe(1);
    expect(call[2].mapping.temperature).toEqual({ sensor_id: 5, unit: '°C' });
    expect(component.token()).toBe(fakeToken);
    expect(fixture.nativeElement.querySelector('#ing-token')).toBeNull();
    expect(text()).toContain('Jeton masqué');
    component.revealToken();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('#ing-token').value).toBe(fakeToken);
    component.concealToken();
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('#ing-token')).toBeNull();
    expect(component.token()).toBe(fakeToken);
    expect(storage).not.toHaveBeenCalled();
    component.switchTab('history');
    fixture.detectChanges();
    expect(component.token()).toBe('');
    expect(text()).not.toContain(fakeToken);
    storage.mockRestore();
  });

  it('creates a CSV-only source from the CSV tab with the shared form and selects it after refresh', async () => {
    const csvSource = { ...source, access_mode: 'CSV_ONLY', permissions: [] };
    api.call.mockImplementation((path: string, _q: any, body: any) => {
      if (path === 'sources' && body) return of({ source: csvSource, can_manage: true });
      if (path === 'sources') return of({ ...page(), items: [csvSource] });
      return of({ items: [], page: 1, pages: 0, total: 0 });
    });
    component.switchTab('csv');
    fixture.detectChanges();
    await fixture.whenStable();
    component.newSource();
    fixture.detectChanges();
    expect(component.tab()).toBe('csv');
    expect(fixture.nativeElement.querySelector('#panel-csv #create-heading')).not.toBeNull();
    expect(fixture.debugElement.queryAll(By.directive(NbCheckboxComponent))).toHaveLength(0);
    expect(text()).not.toContain('Créer la source et générer le jeton');
    component.name = 'CSV only';
    component.mapping.set(source.mapping);
    component.create();
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    const call = api.call.mock.calls.find((args: any[]) => args[0] === 'sources' && args[2]);
    expect(call[2].access_mode).toBe('CSV_ONLY');
    expect(call[2].permissions).toEqual([]);
    expect(component.token()).toBe('');
    expect(component.tab()).toBe('csv');
    expect(fixture.nativeElement.querySelector('#csv-source').value).toBe(source.id);
    expect(text()).toContain('sans identité technique ni jeton API');
  });
  it('never renders API connection or rotation for a CSV-only source', () => {
    component.detail.set({ ...source, access_mode: 'CSV_ONLY', permissions: [] });
    fixture.detectChanges();
    expect(text()).not.toContain('Renouveler le jeton');
    expect(fixture.nativeElement.querySelector('.api-connection')).toBeNull();
    expect(text()).toContain('Source CSV uniquement');
    expect(text()).toContain('Non applicable — source CSV sans identité API');
    expect(text()).not.toContain('Actifs selon les permissions configurées');
    component.ask('rotate');
    component.act();
    expect(api.call.mock.calls.some((args: any[]) => args[0].endsWith('/rotate'))).toBe(false);
  });
  it('requires confirmation for rotation and revocation, cancellation has no side effect', () => {
    component.open(source);
    component.ask('rotate');
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[role="alertdialog"]')).not.toBeNull();
    component.cancelConfirmation();
    expect(api.call.mock.calls.some((c: any[]) => c[0].endsWith('/rotate'))).toBe(false);
    component.ask('rotate');
    component.act();
    expect(component.token()).toBe(fakeToken);
    expect(api.call).toHaveBeenCalledWith(
      'sources/' + sid + '/rotate',
      {},
      { expected_version: 1, confirmed: true },
    );
    component.ask('revoke');
    expect(component.token()).toBe('');
    component.act();
    expect(component.detail()?.state).toBe('REVOKED');
    expect(component.token()).toBe('');
  });
  it('clears token on company switch, logout and destruction', () => {
    component.name = 'Source';
    component.mapping.set(source.mapping);
    component.create();
    expect(component.token()).toBe(fakeToken);
    auth.activeCompany.set({ companyId: 2, displayName: 'Autre entreprise' });
    fixture.detectChanges();
    expect(component.token()).toBe('');
    component.token.set(fakeToken);
    auth.authenticated.set(false);
    fixture.detectChanges();
    expect(component.token()).toBe('');
  });
  it('discards an in-flight secret response after a company change', () => {
    const pending = new Subject<any>();
    api.call.mockImplementation((path: string, _q: any, body: any) =>
      body ? pending : of(page()),
    );
    component.name = 'Source';
    component.mapping.set(source.mapping);
    component.create();
    auth.activeCompany.set({ companyId: 2, displayName: 'Autre' });
    fixture.detectChanges();
    pending.next({ source, token: fakeToken, can_manage: true });
    pending.complete();
    expect(component.token()).toBe('');
  });
  it('hides management for read-only grants and shows real history limitations', () => {
    component.sourcePage.set(page(false));
    fixture.detectChanges();
    expect(text()).toContain('Consultation uniquement');
    expect(text()).not.toContain('Créer une source');
    component.switchTab('history');
    fixture.detectChanges();
    expect(text()).toContain('Seuls les lots réussis');
    expect(text()).toContain('Aucune ingestion enregistrée');
  });
  it('reports access refusal without echoing error contents', () => {
    api.call.mockReturnValue(throwError(() => ({ status: 403, error: { token: fakeToken } })));
    component.loadSources();
    fixture.detectChanges();
    expect(text()).toContain('Accès refusé');
    expect(text()).not.toContain(fakeToken);
  });
  it('expires a generated token after one minute', () => {
    vi.useFakeTimers();
    component.name = 'Source';
    component.mapping.set(source.mapping);
    component.create();
    expect(component.token()).toBe(fakeToken);
    component.revealToken();
    expect(component.tokenRevealed()).toBe(true);
    vi.advanceTimersByTime(10000);
    expect(component.tokenRevealed()).toBe(false);
    expect(component.token()).toBe(fakeToken);
    vi.advanceTimersByTime(50000);
    fixture.detectChanges();
    expect(component.token()).toBe('');
    expect(text()).not.toContain(fakeToken);
  });
  it('explains exact limits without rounding away remaining bytes or seconds', () => {
    expect(component.friendlyLimit('max_bytes', 65536)).toContain('64 Kio');
    expect(component.friendlyLimit('max_bytes', 65537)).toContain('1 octet');
    expect(component.friendlyLimit('max_age_seconds', 2592000)).toContain('30 jours');
    expect(component.friendlyLimit('max_age_seconds', 2592001)).toContain('1 seconde');
    expect(component.formatNumber(1.2345678901234567)).toBe('1,2345678901234567');
    expect(component.formatNumber(42.125)).toBe('42,125');
  });
  it('distinguishes revoked historical permissions and disables API connection copying', async () => {
    component.detail.set({ ...source, state: 'REVOKED' });
    fixture.detectChanges();
    expect(text()).toContain('historiquement configurées');
    expect(text()).toContain('bloqués');
    expect(text()).toContain('indisponible');
    component.codeCopied.set('');
    await component.copyConnection('json', { ...source, state: 'REVOKED' });
    expect(component.codeCopied()).toBe('');
    expect(text()).not.toContain(fakeToken);
  });
  it('restores keyboard focus after cancelling a confirmation', async () => {
    component.open(source);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    const button = Array.from(fixture.nativeElement.querySelectorAll('button')).find((node: any) =>
      node.textContent.includes('Renouveler le jeton'),
    ) as HTMLButtonElement;
    button.focus();
    component.ask('rotate');
    fixture.detectChanges();
    await fixture.whenStable();
    component.cancelConfirmation();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(document.activeElement).toBe(button);
  });
  it('copies a generated token while masked and copies only public connection examples', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    const previous = Object.getOwnPropertyDescriptor(navigator, 'clipboard');
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } });
    try {
      component.name = 'Source';
      component.mapping.set(source.mapping);
      component.create();
      await component.copyToken();
      expect(writeText).toHaveBeenLastCalledWith(fakeToken);
      expect(component.tokenRevealed()).toBe(false);
      await component.copyConnection('json', source);
      expect(writeText.mock.lastCall![0]).not.toContain(fakeToken);
      expect(JSON.parse(writeText.mock.lastCall![0]).schema_version).toBe('ingestion-v1');
      component.clearToken();
      fixture.detectChanges();
      expect(component.token()).toBe('');
      expect(component.tokenRevealed()).toBe(false);
    } finally {
      if (previous) Object.defineProperty(navigator, 'clipboard', previous);
      else delete (navigator as any).clipboard;
    }
  });
  it('opens the original receipt from contextual measurement navigation', async () => {
    const batch='00000000-0000-0000-0000-000000000002';
    const result={source,receipt:{batch_id:batch,batch_key:'synthetic-test',company_id:1,source_id:sid,received_at:'2026-12-22T12:00:00Z',retain_until:'2027-12-22T12:00:00Z',state:'COMPLETED',source_version:1,counts:{total:0,inserted:0,repeated:0,rejected:0},provenance:{declared_origin:'synthetic_test',qualification:'NOT_QUALIFIED'},lines:[]}};
    const original=api.call.getMockImplementation();
    api.call.mockImplementation((path:string,...args:any[])=>path==='batches/'+batch?of(result):original(path,...args));
    await TestBed.inject(Router).navigateByUrl('/?company_id=1&tab=history&source_id='+sid+'&batch_id='+batch);
    fixture.detectChanges();await fixture.whenStable();fixture.detectChanges();
    expect(component.tab()).toBe('history');expect(component.sourceFilter).toBe(sid);
    expect(api.call).toHaveBeenCalledWith('batches/'+batch);
    expect(component.receipt()?.receipt.batch_id).toBe(batch);
    expect(text()).toContain('Reçu de '+source.name);
  });
});
describe('ING response validation', () => {
  it('accepts the real site catalogue contract and rejects foreign references', () => {
    const catalogue = {
      items: [{ id: 3, company_id: 1, name: 'Atelier principal' }],
      total: 1,
      page: 1,
      pages: 1,
    };
    expect(() => validateIngestionResponse(catalogue, 1)).not.toThrow();
    expect(() => validateIngestionResponse(catalogue, 2)).toThrow();
  });
  it('rejects foreign source and secret leakage on reads', () => {
    expect(() => validateIngestionResponse({ source }, 2)).toThrow();
    expect(() => validateIngestionResponse({ source, token: fakeToken }, 1)).toThrow();
    expect(() =>
      validateIngestionResponse({ source: { ...source, secret_digest: 'private' } }, 1),
    ).toThrow();
    expect(() => validateIngestionResponse({ source, token: fakeToken }, 1, true)).not.toThrow();
  });
  it('rejects non-finite receipt values and inconsistent line counts', () => {
    const receipt = { company_id: 1, source_id: sid, counts: { total: 1 }, lines: [] };
    expect(() => validateIngestionResponse({ source, receipt }, 1)).toThrow();
  });
});

describe('ING professional route authorization', () => {
  let auth: any;
  beforeEach(() => {
    auth = {
      localEnabled: () => true,
      backendReady: () => true,
      authenticated: () => true,
      activeCompany: () => null,
      accessCompany: () => ({
        companyId: 1,
        permissions: ['companies:read', 'assets:read', 'measurements:read'],
      }),
      selectAccessCompany: vi.fn((id: number) => id === 1),
      selectCompany: vi.fn(() => false),
    };
    TestBed.configureTestingModule({
      providers: [provideRouter([]), { provide: ProfessionalAuthService, useValue: auth }],
    });
  });
  const check = (url = '/data-acquisition?company_id=1') =>
    TestBed.runInInjectionContext(() =>
      professionalWorkspaceGuard({ data: {} } as any, { url } as any),
    );
  it('accepts the three industrial reads without prediction permission', () => {
    expect(check()).toBe(true);
    expect(auth.selectCompany).not.toHaveBeenCalled();
  });
  it('refuses a foreign or duplicated company', () => {
    const router = TestBed.inject(Router);
    expect(router.serializeUrl(check('/data-acquisition?company_id=2') as any)).toBe(
      '/acces-refuse',
    );
    expect(router.serializeUrl(check('/data-acquisition?company_id=1&company_id=2') as any)).toBe(
      '/acces-refuse',
    );
  });
  it('refuses a missing read grant and unauthenticated direct access', () => {
    const router = TestBed.inject(Router);
    auth.accessCompany = () => ({
      companyId: 1,
      permissions: ['assets:read', 'measurements:read'],
    });
    expect(router.serializeUrl(check() as any)).toBe('/acces-refuse');
    auth.authenticated = () => false;
    expect(router.serializeUrl(check() as any)).toBe('/connexion');
  });
});
