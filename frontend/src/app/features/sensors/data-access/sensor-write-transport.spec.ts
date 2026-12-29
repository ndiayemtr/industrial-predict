import { HttpClient, HttpErrorResponse, HttpResponse, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from '../../auth/professional-auth.model';
import { FastApiProfessionalAuthBackend, PROFESSIONAL_AUTH_CONFIGURATION, PROFESSIONAL_AUTH_HTTP, PROFESSIONAL_AUTH_READINESS_VERIFIER } from '../../auth/fastapi-professional-auth.service';
import { professionalBusinessInterceptor } from '../../auth/professional-business.interceptor';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';

const origin = 'https://127.0.0.1:4443', token = 'A'.repeat(43), version = 'a'.repeat(64);
const headers = {'Cache-Control':'no-store','Content-Type':'application/json'};

describe('SEN-WRITE-01 bounded authenticated transport', () => {
  let http: HttpTestingController, adapter: FastApiProfessionalAuthBackend;
  beforeEach(() => {
    TestBed.configureTestingModule({providers:[provideHttpClient(),provideHttpClientTesting(),
      {provide:PROFESSIONAL_AUTH_HTTP,useExisting:HttpClient},
      {provide:PROFESSIONAL_AUTH_WINDOW,useValue:{location:{origin}}},
      {provide:PROFESSIONAL_AUTH_CONFIGURATION,useValue:{origin,bridgeVersion:B2B_BROWSER_BRIDGE}},
      {provide:PROFESSIONAL_AUTH_READINESS_VERIFIER,useValue:{verify:()=>of(undefined)}},
    ]});
    adapter=TestBed.inject(FastApiProfessionalAuthBackend); http=TestBed.inject(HttpTestingController);
  });
  afterEach(()=>{http.verify();TestBed.resetTestingModule();});

  it('sends scoped PATCH and version through the isolated auth transport',()=>{
    let result: unknown;
    adapter.writeSensor(token,2,'PATCH','/api/v1/sensors/7',{name:'Draft'},version).subscribe(value=>result=value.body);
    const request=http.expectOne(origin+'/api/v1/sensors/7');
    expect(request.request.headers.get('Authorization')).toBe('Bearer '+token);
    expect(request.request.headers.get('X-Company-ID')).toBe('2');
    expect(request.request.headers.get('If-Match')).toBe(version);
    expect(request.request.body).toEqual({name:'Draft'});
    request.flush({id:7,write_version:version},{headers});
    expect(result).toEqual({id:7,write_version:version});
  });

  it.each([409,422,428,503])('keeps safe error information and never retries status %s',status=>{
    let error: HttpErrorResponse | undefined;
    adapter.writeSensor(token,2,'POST','/api/v1/sensors',{code:'Draft'}).subscribe({error:value=>error=value});
    const detail=status===422?[{loc:['body','code'],type:'sensor_blank',input:'SECRET'}]
      :{code:status===409?'SENSOR_CODE_CONFLICT':status===428?'SENSOR_VERSION_REQUIRED':'SENSOR_WRITE_UNCONFIRMED',message:'INTERNAL SQL SECRET'};
    http.expectOne(origin+'/api/v1/sensors').flush({detail},{status,statusText:'Refused',headers});
    expect(error?.status).toBe(status); expect(JSON.stringify(error?.error)).not.toContain('SECRET');
    if(status===409) expect(error?.error.detail.code).toBe('SENSOR_CODE_CONFLICT');
    http.expectNone(()=>true);
  });

  it('rejects paths outside the two Sensors commands',()=>{
    let error: HttpErrorResponse | undefined;
    adapter.writeSensor(token,2,'POST','/api/v1/measurements',{}).subscribe({error:value=>error=value});
    expect(error?.status).toBe(403); http.expectNone(()=>true);
  });
});

describe('SEN-WRITE-01 business interceptor',()=>{
  it('routes only POST/PATCH Sensors while leaving DELETE and other writes refused',()=>{
    const auth={localEnabled:()=>true,writeSensor:vi.fn(()=>of(new HttpResponse({body:{id:7}})))};
    TestBed.configureTestingModule({providers:[provideHttpClient(withInterceptors([professionalBusinessInterceptor])),provideHttpClientTesting(),
      {provide:PROFESSIONAL_AUTH_WINDOW,useValue:{location:{origin}}},{provide:ProfessionalAuthService,useValue:auth}]});
    const client=TestBed.inject(HttpClient), http=TestBed.inject(HttpTestingController);
    client.patch('/api/v1/sensors/7',{name:'Draft'},{headers:{'If-Match':version}}).subscribe();
    expect(auth.writeSensor).toHaveBeenCalledWith('PATCH','/api/v1/sensors/7',{name:'Draft'},version);
    for(const [method,path] of [['DELETE','/api/v1/sensors/7'],['POST','/api/v1/measurements']]) {
      let status=0; client.request(method,path).subscribe({error:(e:HttpErrorResponse)=>status=e.status}); expect(status).toBe(403);
    }
    expect(auth.writeSensor).toHaveBeenCalledTimes(1);http.expectNone(()=>true);http.verify();TestBed.resetTestingModule();
  });
});
