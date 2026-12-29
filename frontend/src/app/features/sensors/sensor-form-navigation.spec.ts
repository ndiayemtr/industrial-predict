import { Component, importProvidersFrom, signal } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, Router, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { NbThemeModule, NbToastrService } from '@nebular/theme';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { professionalWorkspaceGuard } from '../auth/professional-workspace.guard';
import { SENSOR_ROUTES } from './sensors.routes';
import { SensorCreateComponent } from './pages/sensor-create/sensor-create.component';
import { SensorEditComponent } from './pages/sensor-edit/sensor-edit.component';

@Component({ template: 'Accès indisponible' })
class DeniedComponent {}

const company = { id: 2, name: 'Entreprise autorisée', code: 'ENT', description: null, created_at: '', updated_at: '' };
const site = { ...company, id: 9, company_id: 2 };
const equipment = { ...company, id: 12, site_id: 9, equipment_type: 'pump', status: 'operational', criticality: 'medium' };
const sensor = { ...company, id: 17, equipment_id: 12, sensor_type: 'temperature', unit: '°C', status: 'active' };
const page = (items: unknown[]) => ({ items, total: items.length, page: 1, page_size: 50, pages: items.length ? 1 : 0 });

describe('B-SEN-02-FIX-01 real Sensors forms under the professional guard', () => {
  let http: HttpTestingController, harness: RouterTestingHarness;
  let permissions: ReturnType<typeof signal<string[]>>;
  let authenticated: ReturnType<typeof signal<boolean>>, backendReady: ReturnType<typeof signal<boolean>>;
  let canWrite: boolean;
  const read = (path: string) => http.expectOne(req => req.url === '/api/v1/' + path && req.method === 'GET');
  const root = () => harness.routeNativeElement!;
  beforeEach(() => {
    canWrite = false;
    permissions = signal(['companies:read', 'assets:read']); authenticated = signal(true); backendReady = signal(true);
    const auth = { localEnabled: () => true, backendReady, authenticated,
      activeCompany: () => ({ companyId: 2, permissions: permissions() }), selectCompany: (id: number) => id === 2 };
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(), importProvidersFrom(NbThemeModule.forRoot({name:'default'})),
      { provide: ProfessionalAuthService, useValue: auth }, { provide: NbToastrService, useValue: { success: vi.fn() } },
      provideRouter([{ path: '', canActivateChild: [professionalWorkspaceGuard], children: [
        { path: 'sensors', runGuardsAndResolvers: 'paramsOrQueryParamsChange', children: SENSOR_ROUTES },
        { path: 'acces-refuse', component: DeniedComponent, data: { accessDenied: true } }
      ] }, { path: 'connexion', component: DeniedComponent }])
    ] });
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => { try {
    http.expectNone(req => req.method !== 'GET'); http.verify();
  } finally { TestBed.resetTestingModule(); vi.restoreAllMocks(); } });
  async function settle() {
    harness.fixture.detectChanges(); TestBed.tick();
    for (const request of http.match('/api/v1/sensors/write-capabilities')) {
      request.flush({ company_id: 2, can_create: canWrite, can_update: canWrite });
    }
    await harness.fixture.whenStable(); harness.fixture.detectChanges();
  }
  function guard(url: string) {
    return TestBed.runInInjectionContext(() => professionalWorkspaceGuard({ data: {} } as ActivatedRouteSnapshot, { url } as RouterStateSnapshot));
  }
  function redirected(url: string) {
    const result = guard(url); expect(result instanceof UrlTree).toBe(true);
    return TestBed.inject(Router).serializeUrl(result as UrlTree);
  }
  it.each(['/sensors/new?company_id=2', '/sensors/17/edit?company_id=2', '/sensors/new?company_id=2&preview=1', '/sensors/17/edit?company_id=2&preview=1'])('permits the scoped form, server capability determines write mode %s', url => {
    expect(guard(url)).toBe(true);
  });
  it.each(['/equipments/new?company_id=2&preview=1',
    '/sensors/new?company_id=999&preview=1', '/sensors/new?company_id=2&company_id=999&preview=1',
    '/sensors/new?company_id=2&preview=1&preview=1', '/sensors/new?company_id=2&preview=0',
    '/sensors/0/edit?company_id=2&preview=1', '/sensors/17/edit/extra?company_id=2&preview=1'])('keeps %s denied', url => {
    expect(redirected(url)).toBe('/acces-refuse');
  });
  it.each(['companies:read', 'assets:read'])('requires %s for either form', permission => {
    permissions.set(permissions().filter(value => value !== permission));
    for (const url of ['/sensors/new?company_id=2&preview=1', '/sensors/17/edit?company_id=2&preview=1'])
      expect(redirected(url)).toBe('/acces-refuse');
  });
  it.each(['session', 'runtime'])('rejects forms without a valid %s', failure => {
    (failure === 'session' ? authenticated : backendReady).set(false);
    expect(redirected('/sensors/new?company_id=2&preview=1')).toBe('/connexion');
    expect(redirected('/sensors/17/edit?company_id=2&preview=1')).toBe('/connexion');
  });
  it.each([false,true])('navigates from the actual menu/list to creation in the authorized mode, recording=%s', async recording => {
    canWrite=recording;
    harness = await RouterTestingHarness.create('/sensors?company_id=2'); await settle();
    read('companies').flush(page([company])); read('companies/2').flush(company); await settle();
    read('sites').flush(page([site])); await settle();
    const link = root().querySelector<HTMLAnchorElement>('.new-sensor')!;
    expect(link.textContent?.trim()).toBe('Nouveau capteur');
    expect(link.querySelector('svg')?.getAttribute('aria-hidden')).toBe('true');
    expect(link.querySelector('svg path')?.getAttribute('d')).toBe('M12 5v14 M5 12h14');
    expect(link.closest('[inert]')).toBeNull(); expect(link.getAttribute('href')).not.toContain('preview=1');
    if (!recording) expect(root().textContent).toContain('Les écritures capteurs sont interdites');
    link.click(); await settle(); read('companies').flush(page([company])); await settle();
    expect(root().matches('app-sensor-create')).toBe(true);
    expect(TestBed.inject(Router).url).toContain('company_id=2');
    expect(root().querySelector('button[type=submit]')?.textContent).toBe(recording ? 'Enregistrer' : 'Valider la saisie');
  });
  it('shows an explicit restriction instead of an inert new action without reference-read permission', async () => {
    permissions.set(['assets:read']);
    harness = await RouterTestingHarness.create('/sensors?company_id=2'); await settle();
    read('companies').flush(page([])); read('companies/2').flush({}, { status: 403, statusText: 'Forbidden' }); await settle();
    expect(root().querySelector('.new-sensor')).toBeNull();
    expect(root().textContent).toContain('permissions de lecture des entreprises et des actifs');
  });
  it('validates the real creation form locally and blocks even a direct save handler without POST', async () => {
    harness = await RouterTestingHarness.create();
    const component = await harness.navigateByUrl('/sensors/new?company_id=2&site_id=9&equipment_id=12&preview=1', SensorCreateComponent);
    await settle(); read('companies').flush(page([company])); read('companies/2').flush(company);
    read('sites/9').flush(site); read('equipments/12').flush(equipment);
    read('sites').flush(page([site])); read('equipments').flush(page([equipment])); await settle();
    const form = component.editor()!;
    root().querySelector<HTMLButtonElement>('button[type=submit]')!.click(); await settle(); expect(root().textContent).toContain('Ce champ est obligatoire');
    form.form.patchValue({ name: 'Capteur', code: 'SEN', sensor_type: 'temperature', unit: '°C' });
    root().querySelector<HTMLButtonElement>('button[type=submit]')!.click(); await settle();
    expect(root().querySelector('.preview-result')?.textContent).toContain('Aucun enregistrement ni envoi');
    component.save({ equipment_id: 12, name: 'Injected', code: 'I', sensor_type: 'temperature', unit: '°C' });
    expect(component.state()).toBe('idle'); expect(TestBed.inject(NbToastrService).success).not.toHaveBeenCalled();
    form.form.controls.name.setValue('Autre'); await settle(); expect(root().querySelector('.preview-result')).toBeNull();
  });
  it('opens the modification form from the actual detail and never submits a PATCH', async () => {
    harness = await RouterTestingHarness.create('/sensors/17?company_id=2'); await settle();
    read('sensors/17').flush(sensor); read('equipments/12').flush(equipment); read('sites/9').flush(site); read('companies/2').flush(company); await settle();
    const link = root().querySelector<HTMLAnchorElement>('.sensor-edit')!;
    expect(link.textContent).toBe('Modifier');
    expect(link.closest('[inert]')).toBeNull(); expect(link.getAttribute('href')).not.toContain('preview=1');
    link.click(); await settle(); read('sensors/17').flush(sensor); read('equipments/12').flush(equipment);
    read('sites/9').flush(site); read('companies/2').flush(company); await settle();
    const component = harness.routeDebugElement!.componentInstance as SensorEditComponent;
    expect(root().matches('app-sensor-edit')).toBe(true);
    expect(component).toBeInstanceOf(SensorEditComponent);
    component.editor()!.form.controls.name.setValue(' Nom vérifié ');
    expect(root().querySelector('button[type=submit]')?.textContent).toBe('Valider la saisie');
    root().querySelector<HTMLButtonElement>('button[type=submit]')!.click(); component.save(); await settle();
    expect(root().querySelector('.preview-result')?.textContent).toContain('Aucun enregistrement ni envoi');
    expect(component.editor()!.changes()).toEqual({ name: ' Nom vérifié ' });
    expect(component.state()).toBe('idle'); expect(TestBed.inject(NbToastrService).success).not.toHaveBeenCalled();
  });

  it('creates through the real form only after a positive server capability and confirmed POST', async () => {
    canWrite = true;
    harness = await RouterTestingHarness.create();
    const component = await harness.navigateByUrl('/sensors/new?company_id=2&site_id=9&equipment_id=12', SensorCreateComponent);
    await settle(); read('companies').flush(page([company])); read('companies/2').flush(company);
    read('sites/9').flush(site); read('equipments/12').flush(equipment);
    read('sites').flush(page([site])); read('equipments').flush(page([equipment])); await settle();
    expect(root().querySelector('button[type=submit]')?.textContent).toBe('Enregistrer');
    component.editor()!.form.patchValue({name:'Capteur DEV',code:'DEV-NEW',sensor_type:'temperature',unit:'°C'});
    component.editor()!.submit(); await settle();
    expect(component.state()).toBe('saving');
    expect(TestBed.inject(NbToastrService).success).not.toHaveBeenCalled();
    const request = http.expectOne(req => req.method === 'POST' && req.url === '/api/v1/sensors');
    expect(request.request.body).toMatchObject({name:'Capteur DEV',code:'DEV-NEW',equipment_id:12});
    request.flush({...sensor,write_version:'a'.repeat(64)},{status:201,statusText:'Created'}); await settle();
    read('sensors/17').flush({...sensor,name:'Capteur DEV'}); read('equipments/12').flush(equipment);
    read('sites/9').flush(site); read('companies/2').flush(company); await settle();
    expect(TestBed.inject(Router).url).toContain('/sensors/17');
    expect(root().textContent).toContain('Capteur créé avec succès');
  });

  it('sends the loaded version with PATCH and retains draft on stale conflict without success', async () => {
    canWrite = true;
    harness = await RouterTestingHarness.create();
    const component = await harness.navigateByUrl('/sensors/17/edit?company_id=2', SensorEditComponent);
    await settle(); read('sensors/17').flush({...sensor,write_version:'a'.repeat(64)});
    read('equipments/12').flush(equipment); read('sites/9').flush(site); read('companies/2').flush(company); await settle();
    expect(root().querySelector('button[type=submit]')?.textContent).toBe('Enregistrer');
    component.editor()!.form.controls.name.setValue('Brouillon'); component.save(); await settle();
    const request = http.expectOne(req => req.method === 'PATCH');
    expect(request.request.headers.get('If-Match')).toBe('a'.repeat(64));
    expect(request.request.body).toEqual({name:'Brouillon'});
    request.flush({detail:{code:'SENSOR_STALE_VERSION'}},{status:409,statusText:'Conflict'}); await settle();
    expect(component.editor()!.form.controls.name.value).toBe('Brouillon');
    expect(component.message()).toContain('depuis son chargement');
    expect(component.state()).toBe('error'); expect(TestBed.inject(NbToastrService).success).not.toHaveBeenCalled();
  });

  it('recovers the exact reported legacy preview URL explicitly without losing the draft or writing',async()=>{
    canWrite=true; harness=await RouterTestingHarness.create();
    const component=await harness.navigateByUrl('/sensors/new?return_company_id=2&return_page=1&return_page_size=20&preview=1&company_id=2',SensorCreateComponent);
    await settle();read('companies').flush(page([company]));await settle();
    const editor=component.editor()!;editor.form.controls.name.setValue('Brouillon conservé');
    expect(component.previewMode()).toBe(true);expect(component.canEnableRecording()).toBe(true);
    expect(root().querySelector('button[type=submit]')?.textContent).toBe('Valider la saisie');
    const action=[...root().querySelectorAll<HTMLButtonElement>('button')].find(b=>b.textContent?.includes('Passer à l’enregistrement'))!;
    action.click();await settle();
    expect(TestBed.inject(Router).url).not.toContain('preview=1');
    expect(TestBed.inject(Router).url).toContain('return_company_id=2');
    expect(component.previewMode()).toBe(false);expect(component.editor()).toBe(editor);
    expect(editor.form.controls.name.value).toBe('Brouillon conservé');
    expect(root().querySelector('button[type=submit]')?.textContent).toBe('Enregistrer');
    http.expectNone(req=>req.method!=='GET');
  });

  it('does not offer or allow leaving preview without a positive Sensors grant',async()=>{
    harness=await RouterTestingHarness.create();
    const component=await harness.navigateByUrl('/sensors/new?preview=1&company_id=2',SensorCreateComponent);
    await settle();read('companies').flush(page([company]));await settle();
    expect(component.canEnableRecording()).toBe(false);
    expect(root().textContent).not.toContain('Passer à l’enregistrement');
    component.enableRecording();await settle();
    expect(TestBed.inject(Router).url).toContain('preview=1');expect(component.previewMode()).toBe(true);
    http.expectNone(req=>req.method!=='GET');
  });

  it('switches an authorized edit from preview to recording while retaining its draft and version',async()=>{
    canWrite=true;harness=await RouterTestingHarness.create();
    const component=await harness.navigateByUrl('/sensors/17/edit?company_id=2&preview=1',SensorEditComponent);
    await settle();read('sensors/17').flush({...sensor,write_version:'a'.repeat(64)});
    read('equipments/12').flush(equipment);read('sites/9').flush(site);read('companies/2').flush(company);await settle();
    const editor=component.editor()!;editor.form.controls.name.setValue('Modification conservée');
    expect(component.previewMode()).toBe(true);component.enableRecording();await settle();
    expect(component.previewMode()).toBe(false);expect(component.editor()).toBe(editor);
    expect(editor.form.controls.name.value).toBe('Modification conservée');
    expect(root().querySelector('button[type=submit]')?.textContent).toBe('Enregistrer');
    component.save();await settle();const request=http.expectOne(r=>r.method==='PATCH');
    expect(request.request.headers.get('If-Match')).toBe('a'.repeat(64));
    expect(request.request.body).toEqual({name:'Modification conservée'});
    request.flush({detail:{code:'SENSOR_STALE_VERSION'}},{status:409,statusText:'Conflict'});await settle();
    expect(editor.form.controls.name.value).toBe('Modification conservée');
  });
});
