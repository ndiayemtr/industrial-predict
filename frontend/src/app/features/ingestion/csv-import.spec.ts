import { importProvidersFrom, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { NbThemeModule } from '@nebular/theme';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { of, Subject, throwError } from 'rxjs';
import { CsvImportComponent, CsvPreview } from './csv-import.component';
import { IngestionApiService, Source } from './ingestion-api.service';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { MeasurementNumericReadError } from '../measurements/utils/measurement-number';
const source: Source = {
  id: '00000000-0000-0000-0000-000000000001',
  company_id: 2,
  name: 'CSV SYNTHETIC',
  state: 'ACTIVE',
  version: 1,
  created_at: '2026-12-23T10:00:00Z',
  revoked_at: null,
  data_origin: 'synthetic_test',
  qualification: 'NOT_QUALIFIED',
  permissions: ['measurements:ingest'],
  mapping: [
    {
      sensor_ref: 'temperature',
      sensor_id: 5,
      site_id: 3,
      equipment_id: 4,
      sensor_name: 'Température test',
      site_name: 'Site test',
      equipment_name: 'Pompe test',
      unit: '°C',
    },
  ],
  limits: { max_bytes: 65536, max_rows: 100 },
};
function preview(): CsvPreview {
  return {
    company_id: 2,
    source,
    profile: 'csv-v1-comma-dot',
    mapping_version: 1,
    source_version: 1,
    rows: 1,
    valid_rows: 1,
    invalid_rows: 0,
    total_errors: 0,
    errors: [],
    preview: [
      {
        row: 2,
        sensor_ref: 'temperature',
        observed_at: '2026-12-23T10:00:00Z',
        value: 42.125,
        unit: '°C',
        quality: 'suspect',
        event_id: 'csv-v1:test',
      },
    ],
    can_confirm: true,
    confirmation: 'synthetic-confirmation',
    expires_at: Math.floor(Date.now() / 1000) + 300,
    counts: { total: 1, inserted: 1, repeated: 0 },
    batch_key: 'test',
    replay: false,
  };
}
describe('CSV integrated file preview and atomic confirmation UI', () => {
  let api: any, auth: any, f: any, c: CsvImportComponent;
  beforeEach(async () => {
    auth = { accessCompany: signal({ companyId: 2 }), authenticated: signal(true) };
    api = { csv: vi.fn(() => of(preview())) };
    TestBed.configureTestingModule({
      imports: [CsvImportComponent],
      providers: [
        provideNoopAnimations(),
        importProvidersFrom(NbThemeModule.forRoot({ name: 'default' })),
        { provide: ProfessionalAuthService, useValue: auth },
        { provide: IngestionApiService, useValue: api },
      ],
    });
    f = TestBed.createComponent(CsvImportComponent);
    f.componentRef.setInput('sources', [source]);
    f.componentRef.setInput('canImport', true);
    c = f.componentInstance;
    f.detectChanges();
    await f.whenStable();
    c.changeSource(source.id);
    f.detectChanges();
    await f.whenStable();
  });
  afterEach(() => {
    f.destroy();
    vi.useRealTimers();
  });
  async function choose(
    text = 'sensor_ref,observed_at,value,unit,quality\ntemperature,2026-12-23T10:00:00Z,42.125,°C,suspect\n',
    name = 'synthetic.csv',
  ) {
    await c.chooseFile({
      target: { files: [new File([text], name, { type: 'text/csv' })] },
    } as any);
    f.detectChanges();
  }
  it('reads a bounded file, renders named context and previews without confirming', async () => {
    await choose();
    c.analyze();
    f.detectChanges();
    expect(api.csv).toHaveBeenCalledWith(
      'preview',
      expect.objectContaining({ source_id: source.id, filename: 'synthetic.csv' }),
    );
    expect(c.preview()?.rows).toBe(1);
    expect(f.nativeElement.textContent).toContain('42,125');
    expect(f.nativeElement.textContent).toContain('Température test');
    c.confirm();
    expect(api.csv).toHaveBeenCalledTimes(1);
  });
  it.each(['invalid','null','missing'] as const)('retains the selected CSV after a %s numeric refusal, with no confirmation',async(state)=>{
    await choose();const previous=c.body();
    api.csv.mockReturnValue(throwError(()=>new MeasurementNumericReadError(state)));
    c.analyze();f.detectChanges();
    expect(c.filename()).toBe('synthetic.csv');expect(c.body()).toEqual(previous);
    expect(c.error()).toContain('nombre fini');expect(c.result()).toBeNull();expect(c.preview()).toBeNull();
    expect(api.csv).toHaveBeenCalledTimes(1);expect(api.csv).not.toHaveBeenCalledWith('confirm',expect.anything());
  });
  it.each(['sensor_ref','observed_at','value','unit','quality'])('retains file and blocks confirmation for missing %s',async column=>{
    await choose('observed_at,unit,quality\n2026-12-23T10:00:00Z,°C,good\n','BMES03-colonne-value-absente.csv');
    const body=c.body();
    api.csv.mockReturnValue(throwError(()=>({status:422,error:{code:'CSV_HEADERS_INVALID',missing_columns:[column],message:'PRIVATE'}})));
    c.analyze();f.detectChanges();
    expect(c.error()).toBe(`La colonne obligatoire “${column}” est manquante dans le fichier CSV.`);
    expect(f.nativeElement.textContent).toContain(c.error());expect(f.nativeElement.textContent).not.toContain('PRIVATE');
    expect(c.filename()).toBe('BMES03-colonne-value-absente.csv');expect(c.body()).toEqual(body);
    expect(c.preview()).toBeNull();expect(c.result()).toBeNull();
    c.checked.set(true);c.confirm();expect(api.csv).toHaveBeenCalledTimes(1);
  });
  it('requires explicit confirmation and prevents concurrent submissions', async () => {
    await choose();
    c.analyze();
    c.checked.set(true);
    const pending = new Subject<any>();
    api.csv.mockReturnValue(pending);
    c.confirm();
    c.confirm();
    expect(api.csv).toHaveBeenCalledTimes(2);
    expect(c.busy()).toBe(true);
    pending.next({
      source,
      company_id: 2,
      replay: false,
      receipt: { batch_id: 'receipt', counts: { inserted: 1, repeated: 0 } },
    });
    pending.complete();
    f.detectChanges();
    expect(c.result()?.receipt.batch_id).toBe('receipt');
    expect(c.preview()).toBeNull();
    expect(f.nativeElement.textContent).toContain('Importation confirmée');
  });
  it('invalidates changed profile, source, file and company without accepting a late preview', async () => {
    await choose();
    c.analyze();
    c.changeProfile('csv-v1-semicolon-comma');
    expect(c.preview()).toBeNull();
    const pending = new Subject<any>();
    api.csv.mockReturnValue(pending);
    c.analyze();
    auth.accessCompany.set({ companyId: 3 });
    f.detectChanges();
    pending.next(preview());
    expect(c.preview()).toBeNull();
    expect(c.filename()).toBe('');
    expect(c.sourceId()).toBe('');
  });
  it('escapes cells, shows safe row errors and blocks invalid or expired previews', async () => {
    await choose();
    api.csv.mockReturnValue(
      of({
        ...preview(),
        can_confirm: false,
        confirmation: null,
        errors: [{ row: 2, field: 'value', code: 'CSV_CANONICAL_INVALID' }],
        total_errors: 1,
        preview: [{ ...preview().preview[0], sensor_ref: '<img src=x onerror=alert(1)>' }],
      }),
    );
    c.analyze();
    f.detectChanges();
    expect(f.nativeElement.querySelector('img')).toBeNull();
    expect(f.nativeElement.textContent).toContain('CSV_CANONICAL_INVALID');
    c.checked.set(true);
    c.confirm();
    expect(api.csv).toHaveBeenCalledTimes(1);
    api.csv.mockReturnValue(of({ ...preview(), expires_at: Math.floor(Date.now() / 1000) - 1 }));
    c.analyze();
    c.checked.set(true);
    c.confirm();
    expect(api.csv).toHaveBeenCalledTimes(2);
  });
  it('rejects wrong file types and gates read-only accounts', async () => {
    await choose('test', 'archive.zip');
    expect(c.filename()).toBe('');
    expect(c.error()).toContain('CSV');
    f.componentRef.setInput('canImport', false);
    f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Consultation uniquement');
    expect(f.nativeElement.querySelector('input[type=file]')).toBeNull();
  });
  it('distinguishes an uncertain commit and preserves deterministic recovery inputs', async () => {
    await choose();
    c.analyze();
    c.checked.set(true);
    api.csv.mockReturnValue(throwError(() => ({ status: 503 })));
    c.confirm();
    f.detectChanges();
    expect(c.uncertain()).toBe(true);
    expect(c.expired()).toBe(true);
    expect(c.filename()).toBe('synthetic.csv');
    expect(f.nativeElement.textContent).toContain('consultez l’historique');
  });
  it('offers creation in place and explicitly explains the lack of active sources', () => {
    f.componentRef.setInput('sources', []);
    f.detectChanges();
    const create = vi.fn();
    c.createSource.subscribe(create);
    expect(f.nativeElement.textContent).toContain('Aucune source active autorisée');
    const button = [...f.nativeElement.querySelectorAll('button')].find((b: any) => b.textContent.includes('Créer une source')) as HTMLButtonElement;
    button.click();
    expect(create).toHaveBeenCalledTimes(1);
  });
  it('selects a newly created CSV-only source without requiring API permissions', async () => {
    const fresh = { ...source, id: '00000000-0000-0000-0000-000000000002', access_mode: 'CSV_ONLY', permissions: [] };
    f.componentRef.setInput('sources', [source, fresh]);
    f.componentRef.setInput('preferredSourceId', fresh.id);
    f.detectChanges();
    await f.whenStable();
    expect(c.sourceId()).toBe(fresh.id);
    expect(c.activeSources()).toContainEqual(fresh);
    c.changeSource(source.id);
    f.componentRef.setInput('sources', [source, fresh]);
    f.detectChanges();
    expect(c.sourceId()).toBe(source.id);
  });
  it('shows the loaded filename and size, supports replacement and resets preview on clear', async () => {
    await choose();
    expect(f.nativeElement.querySelector('#csv-file').classList.contains('sr-only')).toBe(true);
    expect(f.nativeElement.querySelector('#csv-file-summary').textContent).toContain('synthetic.csv');
    expect(f.nativeElement.querySelector('#csv-file-summary').textContent).toContain(String(c.size()));
    c.analyze();
    expect(c.preview()).not.toBeNull();
    await choose('sensor_ref,observed_at,value,unit,quality\ntemperature,2026-12-23T10:01:00Z,5,°C,estimated\n', 'replacement.csv');
    expect(c.preview()).toBeNull();
    expect(c.filename()).toBe('replacement.csv');
    expect(f.nativeElement.textContent).toContain('Remplacer le fichier');
    c.invalidate(true);
    f.detectChanges();
    expect(c.filename()).toBe('');
    expect(c.size()).toBe(0);
    expect(f.nativeElement.querySelector('#csv-file').value).toBe('');
    expect(f.nativeElement.textContent).toContain('Aucun fichier sélectionné');
  });
  it('preserves an already selected file when the picker is cancelled', async () => {
    await choose();
    c.analyze();
    await c.chooseFile({ target: { files: [] } } as any);
    expect(c.filename()).toBe('synthetic.csv');
    expect(c.preview()).not.toBeNull();
  });
  it('renders five KPI cards, translated quality badges and distinct replay semantics', () => {
    c.preview.set(preview());
    f.detectChanges();
    expect(f.nativeElement.querySelectorAll('app-dashboard-kpi-card')).toHaveLength(5);
    expect(f.nativeElement.querySelector('.badge.warning').textContent).toContain('Suspecte');
    c.preview.set({ ...preview(), preview: [{ ...preview().preview[0], quality: 'estimated' }], replay: true,
      counts: { total: 1, inserted: 1, repeated: 0 } });
    f.detectChanges();
    expect(c.newMeasures(c.preview()!)).toBe(0);
    expect(c.repetitions(c.preview()!)).toBe(1);
    expect(f.nativeElement.textContent).toContain('Rejeu intégral');
    expect(f.nativeElement.querySelector('.badge.warning').textContent).toContain('Estimée');
    c.preview.set({ ...preview(), replay: false, counts: { total: 1, inserted: 0, repeated: 1 } });
    f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Nouvelle admission composée uniquement de répétitions');
    expect(f.nativeElement.textContent).not.toContain('Rejeu intégral');
  });
  it('translates conflict diagnostics and fields, blocks confirmation and hides empty canonical tables', () => {
    c.preview.set({ ...preview(), preview: [], can_confirm: false, confirmation: null,
      errors: [{ row: 2, field: 'observed_at', code: 'INGESTION_SENSOR_INSTANT_CONFLICT' }], total_errors: 1 });
    f.detectChanges();
    const text = f.nativeElement.textContent;
    expect(text).toContain('Date d’observation');
    expect(text).toContain('Une mesure différente existe déjà');
    expect(text).toContain('INGESTION_SENSOR_INSTANT_CONFLICT');
    expect(text).toContain('Aucune ligne canonique disponible');
    expect(text).not.toContain('Données canoniques interprétées');
    expect(f.nativeElement.querySelector('[role=alert].warning')).not.toBeNull();
  });
  it.each([408, 413, 415, 422, 429])('keeps a useful French HTTP %s failure without exposing response values', async (status) => {
    await choose();
    api.csv.mockReturnValue(throwError(() => ({ status, error: { code: 'CSV_HEADERS_INVALID', token: 'PRIVATE' } })));
    c.analyze();
    f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Les colonnes sont absentes');
    expect(f.nativeElement.textContent).not.toContain('PRIVATE');
  });

});
