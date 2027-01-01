import { importProvidersFrom } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { NbThemeModule } from '@nebular/theme';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { of, Subject, throwError } from 'rxjs';
import { IngestionRefusalsComponent, Refusal } from './ingestion-refusals.component';
import { IngestionApiService } from './ingestion-api.service';
const id='00000000-0000-0000-0000-000000000001';
const row:Refusal={id,company_id:1,source_id:null,channel:'CSV_PREVIEW',status:422,code:'CSV_VALIDATION_FAILED',
 received_at:'2027-01-01T12:00:00Z',retain_until:'2027-04-01T12:00:00Z',
 diagnostics:{total_errors:1,errors:[{row:2,field:'value',code:'CSV_NUMBER_FORMAT'}]}};
describe('ING-REFUS-01 consultation',()=>{
 let api:any,fixture:ReturnType<typeof TestBed.createComponent<IngestionRefusalsComponent>>;
 beforeEach(async()=>{
  api={call:vi.fn((path:string)=>of(path.startsWith('refusals/')?{company_id:1,refusal:row}:{company_id:1,items:[row],total:21,page:1,page_size:20,pages:2}))};
  await TestBed.configureTestingModule({imports:[IngestionRefusalsComponent],providers:[provideNoopAnimations(),importProvidersFrom(NbThemeModule.forRoot({name:'default'})),{provide:IngestionApiService,useValue:api}]}).compileComponents();
  fixture=TestBed.createComponent(IngestionRefusalsComponent);fixture.componentRef.setInput('company',1);fixture.detectChanges();
 });
 it('filters server-side with UTC interval and keeps applied filters across pages',()=>{
  const c=fixture.componentInstance;c.channel='CSV_PREVIEW';c.code='CSV_VALIDATION_FAILED';c.start='2027-01-01T12:00';c.end='2027-01-02T12:00';c.load();
  expect(api.call).toHaveBeenLastCalledWith('refusals',expect.objectContaining({channel:'CSV_PREVIEW',code:'CSV_VALIDATION_FAILED',start_time:'2027-01-01T12:00:00.000Z',end_time:'2027-01-02T12:00:00.000Z'}));
  c.channel='REST_JSON';c.load(2);expect(api.call).toHaveBeenLastCalledWith('refusals',expect.objectContaining({page:2,channel:'CSV_PREVIEW'}));
  c.load(1,false);expect(api.call).toHaveBeenLastCalledWith('refusals',expect.objectContaining({page:1,channel:'CSV_PREVIEW'}));
  fixture.componentRef.setInput('refresh',1);fixture.detectChanges();expect(api.call).toHaveBeenLastCalledWith('refusals',expect.objectContaining({channel:'CSV_PREVIEW'}));
  c.start=c.end;c.load();expect(c.error()).toContain('postérieure');
 });
 it('resets every draft and applied filter, pagination and detail through the secondary button',()=>{
  const c=fixture.componentInstance;c.source=id;c.start='2027-01-01T12:00';c.end='2027-01-02T12:00';c.channel='CSV_PREVIEW';c.code='CSV_NUMBER_FORMAT';c.load();c.open(id);fixture.detectChanges();
  const reset=Array.from(fixture.nativeElement.querySelectorAll('button') as NodeListOf<HTMLButtonElement>).find(b=>b.textContent?.trim()==='Réinitialiser')!;
  expect(reset.getAttribute('status')).toBe('basic');reset.click();fixture.detectChanges();
  expect([c.source,c.start,c.end,c.channel,c.code]).toEqual(['','','','','']);expect(c.detail()).toBeNull();
  expect(api.call).toHaveBeenLastCalledWith('refusals',{source_id:'',channel:'',code:'',page:1,page_size:20});
  c.load(2);expect(api.call).toHaveBeenLastCalledWith('refusals',{source_id:'',channel:'',code:'',page:2,page_size:20});
 });
 it('uses paired UTC date labels and an accessible table without the redundant caption',()=>{
  const root=fixture.nativeElement as HTMLElement;
  expect(root.querySelector('.period')?.textContent).toContain('Date de début (UTC)');
  expect(root.querySelector('.period')?.textContent).toContain('Date de fin (UTC)');
  expect(root.querySelector('.period')?.textContent).toContain('Début inclus, fin exclue');
  expect(root.querySelector('caption')).toBeNull();expect(root.querySelector('table')?.getAttribute('aria-label')).toBe('Journal des refus');
  expect(root.querySelector('td.channel-column')?.textContent).toBe('Aperçu CSV');
  expect(root.querySelector('.consult-column button')?.textContent).toBe('Consulter');
 });
 it('separates business status, structured context, translated missing columns and retention',()=>{
  api.call.mockReturnValueOnce(of({refusal:{...row,code:'CSV_HEADERS_INVALID',diagnostics:{missing_columns:['quality']}}}));
  fixture.componentInstance.open(id);fixture.detectChanges();
  const root=fixture.nativeElement as HTMLElement;
  expect(root.querySelector('nb-alert[status="danger"]')?.textContent).toContain('Qualité (quality)');
  const facts=root.querySelector('nb-card .facts')!;
  expect(Array.from(facts.querySelectorAll('dt')).map(v=>v.textContent)).toEqual(['Référence du diagnostic','Date (UTC)','Source','Canal','Statut']);
  expect(facts.textContent).toContain('Données non conformes');expect(facts.textContent).not.toContain('HTTP');
  expect(root.querySelector('details')?.textContent).toContain('422');
  expect(root.querySelector('.retention')?.textContent).toContain('Aucune purge automatique');
 });
 it('shows a short missing-column reason only when the actual diagnosis proves it',()=>{
  for(const [diagnostics,expected] of [[{missing_columns:['quality']},'Colonnes obligatoires manquantes'],[{},'Colonnes CSV non conformes'],[{missing_columns:['PRIVATE']},'Colonnes CSV non conformes']] as const){
   api.call.mockReturnValueOnce(of({items:[{...row,code:'CSV_HEADERS_INVALID',diagnostics}],total:1,page:1,pages:1}));
   fixture.componentInstance.load();fixture.detectChanges();
   expect(fixture.nativeElement.querySelector('tbody tr td:nth-child(4)').textContent).toBe(expected);
  }
 });
 it('shows safe French diagnostics and no write or purge action',()=>{
  fixture.componentInstance.open(id);fixture.detectChanges();
  const text=fixture.nativeElement.textContent;expect(text).toContain('Ligne 2');expect(text).toContain('Une valeur numérique est obligatoire');expect(text).toContain('Aucune purge automatique');
  expect(text).not.toContain('Supprimer');expect(fixture.nativeElement.querySelector('textarea')).toBeNull();
 });
 it('clears old tenant detail and cancels pending responses on company change',()=>{
  const pending=new Subject<any>();api.call.mockReturnValueOnce(pending);fixture.componentInstance.open(id);
  fixture.componentRef.setInput('company',2);fixture.detectChanges();pending.next({refusal:row});
  expect(fixture.componentInstance.detail()).toBeNull();expect(fixture.componentInstance.source).toBe('');
 });
 it('clears data on denied or unavailable reads and reports empty results',()=>{
  api.call.mockReturnValueOnce(throwError(()=>({status:403})));fixture.componentInstance.load();fixture.detectChanges();
  expect(fixture.componentInstance.page()).toBeNull();expect(fixture.nativeElement.textContent).toContain('accès refusé');
  api.call.mockReturnValueOnce(of({items:[],total:0,page:1,pages:0,page_size:20}));fixture.componentInstance.load();fixture.detectChanges();
  expect(fixture.nativeElement.textContent).toContain('Aucun refus enregistré');
 });
 it('distinguishes uncertain admission from a known refusal',()=>{
  api.call.mockReturnValueOnce(of({refusal:{...row,status:503,code:'CSV_STORAGE_REJECTED'}}));fixture.componentInstance.open(id);fixture.detectChanges();
  expect(fixture.nativeElement.textContent).toContain('Résultat d’admission non confirmé');
  expect(fixture.nativeElement.textContent).not.toContain('Aucune mesure admise');
 });
});
