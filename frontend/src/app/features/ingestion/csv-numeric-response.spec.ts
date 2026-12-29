import { TestBed } from '@angular/core/testing';
import { firstValueFrom, of } from 'rxjs';
import { IngestionApiService } from './ingestion-api.service';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { MeasurementNumericReadError } from '../measurements/utils/measurement-number';

describe('B-MES-02 real CSV preview adapter rejects numeric response coercions',()=>{
  afterEach(()=>TestBed.resetTestingModule());
  function context(value:unknown){
    const response={company_id:2,errors:[],preview:[{row:2,value}],can_confirm:true,confirmation:'2000000000.'+'a'.repeat(64),rows:1,expires_at:2_000_000_000};
    const auth={accessCompany:()=>({companyId:2}),ingestionManagement:vi.fn((_method:string,_path:string,_body:unknown)=>of(response))};
    TestBed.configureTestingModule({providers:[{provide:ProfessionalAuthService,useValue:auth}]});
    return {api:TestBed.inject(IngestionApiService),auth};
  }
  it.each([NaN,Infinity,-Infinity,true,'42.125',null,undefined])('rejects invalid preview value %s without confirmation',async value=>{
    const {api,auth}=context(value);
    const error=await firstValueFrom(api.csv('preview',{filename:'BMES02.csv'})).catch(e=>e);
    expect(error).toBeInstanceOf(MeasurementNumericReadError);
    if (!(error instanceof MeasurementNumericReadError)) throw new Error('Numeric refusal expected');
    if(value===null)expect(error.message).toContain('nulle');
    if(value===undefined)expect(error.message).toContain('absente');
    expect(auth.ingestionManagement).toHaveBeenCalledTimes(1);
    expect(auth.ingestionManagement.mock.calls[0][1]).toContain('/csv/preview');
  });
  it.each([0,-0,42.125,0.1,Number.MIN_VALUE,Number.MAX_VALUE])('retains valid numeric preview %s',async value=>{
    const {api}=context(value);const response=await firstValueFrom(api.csv<{preview:{value:number}[]}>('preview',{}));
    expect(Object.is(response.preview[0].value,value)).toBe(true);
  });
});
