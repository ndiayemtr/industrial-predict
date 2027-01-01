import { TestBed } from '@angular/core/testing';
import { firstValueFrom, of, Subject } from 'rxjs';
import { IngestionApiService } from './ingestion-api.service';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
const id='00000000-0000-0000-0000-000000000001';
const row={id,company_id:1,source_id:null,channel:'CSV_PREVIEW',status:422,code:'CSV_EMPTY',received_at:'2027-01-01T12:00:00Z',retain_until:'2027-04-01T12:00:00Z',diagnostics:{}};
describe('ING-REFUS-01 API response boundaries',()=>{
 let service:IngestionApiService,auth:any,company:number;
 beforeEach(()=>{company=1;auth={accessCompany:()=>({companyId:company}),ingestionManagement:vi.fn()};TestBed.configureTestingModule({providers:[{provide:ProfessionalAuthService,useValue:auth}]});service=TestBed.inject(IngestionApiService);});
 it('accepts scoped pages and detail',async()=>{
  auth.ingestionManagement.mockReturnValueOnce(of({company_id:1,items:[row],total:1,page:1,pages:1,page_size:20}));
  expect(await firstValueFrom(service.call('refusals'))).toHaveProperty('total',1);
  auth.ingestionManagement.mockReturnValueOnce(of({company_id:1,refusal:row}));expect(await firstValueFrom(service.call('refusals/'+id))).toHaveProperty('refusal.id',id);
 });
 it('rejects foreign, mismatched and malformed detail',async()=>{
  for (const change of [{company_id:2},{id:'00000000-0000-0000-0000-000000000002'},{channel:'PRIVATE'},{status:200},{source_id:'not-a-uuid'},{received_at:'invalid'},{diagnostics:null}]) {
   auth.ingestionManagement.mockReturnValueOnce(of({company_id:1,refusal:{...row,...change}}));
   await expect(firstValueFrom(service.call('refusals/'+id))).rejects.toThrow();
  }
 });
 it('rejects a pending response after the company changed',async()=>{
  const pending=new Subject<unknown>();auth.ingestionManagement.mockReturnValueOnce(pending);
  const result=firstValueFrom(service.call('refusals'));company=2;pending.next({company_id:1,items:[row],total:1,page:1,pages:1});
  await expect(result).rejects.toThrow('Contexte modifié');
 });
});
