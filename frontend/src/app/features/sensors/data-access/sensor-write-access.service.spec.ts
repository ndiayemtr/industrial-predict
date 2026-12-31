import { HttpBackend, HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { inject } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom, of } from 'rxjs';
import { provideRouter } from '@angular/router';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_BACKEND, PROFESSIONAL_AUTH_WINDOW } from '../../auth/professional-auth.model';
import { FastApiProfessionalAuthBackend, PROFESSIONAL_AUTH_CONFIGURATION, PROFESSIONAL_AUTH_HTTP, PROFESSIONAL_AUTH_READINESS_VERIFIER } from '../../auth/fastapi-professional-auth.service';
import { ISOLATED_AUTH_DEPLOYMENT } from '../../auth/isolated-auth-configuration';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { professionalBusinessInterceptor } from '../../auth/professional-business.interceptor';
import { SensorWriteAccessService } from './sensor-write-access.service';

const origin='https://127.0.0.1:4443';
const profile={userId:1,displayName:null,companies:[{companyId:2,displayName:'Entreprise 2',permissions:['companies:read','assets:read','measurements:read']}]};
const headers={'Cache-Control':'no-store','Content-Type':'application/json'};

describe('Sensors capabilities after real professional auth restoration and interception',()=>{
  let auth:ProfessionalAuthService, access:SensorWriteAccessService, http:HttpTestingController;
  beforeEach(()=>{
    TestBed.configureTestingModule({providers:[provideHttpClient(withInterceptors([professionalBusinessInterceptor])),provideHttpClientTesting(),provideRouter([]),
      {provide:PROFESSIONAL_AUTH_HTTP,useFactory:()=>new HttpClient(inject(HttpBackend))},
      {provide:PROFESSIONAL_AUTH_BACKEND,useExisting:FastApiProfessionalAuthBackend},
      {provide:PROFESSIONAL_AUTH_WINDOW,useValue:{location:{origin},setTimeout:window.setTimeout.bind(window),clearTimeout:window.clearTimeout.bind(window)}},
      {provide:ISOLATED_AUTH_DEPLOYMENT,useValue:{profile:'local-auth',origin,callbackUrl:origin+'/auth/oidc/google/callback'}},
      {provide:PROFESSIONAL_AUTH_CONFIGURATION,useValue:{origin,bridgeVersion:B2B_BROWSER_BRIDGE}},
      {provide:PROFESSIONAL_AUTH_READINESS_VERIFIER,useValue:{verify:()=>of(undefined)}},
    ]});
    auth=TestBed.inject(ProfessionalAuthService); access=TestBed.inject(SensorWriteAccessService); http=TestBed.inject(HttpTestingController);
  });
  afterEach(()=>{try{http.verify();}finally{TestBed.resetTestingModule();}});
  async function restored(currentProfile=profile){
    const restored=firstValueFrom(auth.bootstrapSession()); TestBed.tick();
    http.expectOne(origin+'/api/v1/auth/local/session').flush({token_type:'Bearer',session_token:'A'.repeat(43),
      absolute_expires_at:new Date(Date.now()+3_600_000).toISOString(),profile:currentProfile},{headers});
    TestBed.tick(); await restored; TestBed.tick();
  }
  it('detects the positive server grant after restoring a persisted session',async()=>{
    await restored();
    const request=http.expectOne(origin+'/api/v1/sensors/write-capabilities');
    expect(request.request.headers.get('Authorization')).toBe('Bearer '+'A'.repeat(43));
    expect(request.request.headers.get('X-Company-ID')).toBe('2');
    request.flush({company_id:2,can_create:true,can_update:true},{headers});TestBed.tick();
    expect(access.canCreate()).toBe(true);expect(access.canUpdate()).toBe(true);
  });
  it('keeps recording closed when the server confirms no Sensors grant',async()=>{
    await restored();
    const request=http.expectOne(origin+'/api/v1/sensors/write-capabilities');
    request.flush({company_id:2,can_create:false,can_update:false},{headers});TestBed.tick();
    expect(access.canCreate()).toBe(false);expect(access.canUpdate()).toBe(false);
  });
  it.each(['workspace','access'] as const)('retains the server grant when %s selects the already active sole company',async(selection)=>{
    await restored();
    const request=http.expectOne(origin+'/api/v1/sensors/write-capabilities');
    expect(auth.activeCompany()?.companyId).toBe(2);
    expect(selection==='workspace'?auth.selectCompany(2):auth.selectAccessCompany(2)).toBe(true);TestBed.tick();
    request.flush({company_id:2,can_create:true,can_update:true},{headers});TestBed.tick();
    expect(access.canCreate()).toBe(true);expect(access.canUpdate()).toBe(true);
  });
  it('still discards the old request and honors a denial after a real company switch',async()=>{
    await restored({...profile,companies:[...profile.companies,{...profile.companies[0],companyId:3,displayName:'Entreprise 3'}]});
    expect(auth.selectCompany(2)).toBe(true);TestBed.tick();
    const old=http.expectOne(origin+'/api/v1/sensors/write-capabilities');
    expect(auth.selectCompany(3)).toBe(true);TestBed.tick();
    expect(old.cancelled).toBe(true);
    const current=http.expectOne(origin+'/api/v1/sensors/write-capabilities');
    expect(current.request.headers.get('X-Company-ID')).toBe('3');
    current.flush({company_id:3,can_create:false,can_update:false},{headers});TestBed.tick();
    expect(access.canCreate()).toBe(false);expect(access.canUpdate()).toBe(false);
  });
});
