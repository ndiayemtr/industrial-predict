import { HttpBackend,HttpClient,HttpErrorResponse } from '@angular/common/http';
import { HttpTestingController,provideHttpClientTesting } from '@angular/common/http/testing';
import { inject } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { appConfig } from '../../app.config';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE,PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalAuthService } from './professional-auth.service';
import { CompanyUserAccessComponent } from './components/company-user-access/company-user-access.component';
import { CompanyUserAccess, ProfessionalCapability } from './company-user-access.model';
import { parsePermissionManagement } from './company-user-permissions.model';
const ORIGIN='https://127.0.0.1:4443',PATH=ORIGIN+'/api/v1/professional/users/20/permissions';
const JSON_HEADERS={'Cache-Control':'no-store','Content-Type':'application/json'};
function read(version=0){return {canManagePermissions:true,companyId:101,userId:20,membershipId:52,role:'company_admin',accountState:'active',membershipState:'active',
  assignedPermissions:version?['companies:read','predictions:read']:['companies:read'],effectivePermissions:version?['companies:read','predictions:read']:['companies:read'],
  delegablePermissions:['companies:read','predictions:read'],lockedPermissions:[{permission:'permissions:manage',reason:'PROTECTED_PERMISSION'},{permission:'memberships:manage',reason:'PROTECTED_PERMISSION'}],
  scope:{companyId:101,level:'COMPANY' as const,siteIds:null,equipmentIds:null},resourceAuthorization:'NOT_EVALUATED',version,etag:`"permissions-v1-52-${version}"`,policyVersion:'professional-permission-delegation-v1'};}
function legacy(version=0):CompanyUserAccess{const d=read(version);return {catalogVersion:'auth-mvp-capabilities-v1',companyId:101,userId:20,membershipId:52,role:'company_admin',accountState:'active',membershipState:'active',
  assignedPermissions:d.assignedPermissions,effectivePermissions:d.effectivePermissions,incompatibilities:[],scope:d.scope,resourceAuthorization:'NOT_EVALUATED',
  capabilities:[{module:'predictions',action:'read',label:'Consulter',requiredPermissions:['predictions:read'],roleCompatible:true,permissionStatus:version?'ALLOW':'DENY',availability:'ACTIVE',status:version?'AUTHORIZED':'FORBIDDEN',reason:version?'GENERAL_ACCESS_ALLOWED':'MISSING_PERMISSION'}]};}
function result(){return {changed:true,previousVersion:0,access:read(1),auditEventId:'00000000-0000-4000-8000-000000000001',revokedSessions:2};}
const headers=(version=0)=>({...JSON_HEADERS,ETag:read(version).etag});
describe('RBAC-04.2 real auth transport and editor with simulated backend',()=>{
 let http:HttpTestingController,auth:ProfessionalAuthService;
 beforeEach(()=>{
  const browser={location:{origin:ORIGIN},setTimeout:window.setTimeout.bind(window),clearTimeout:window.clearTimeout.bind(window)} as unknown as Window;
  TestBed.configureTestingModule({providers:[...appConfig.providers,provideHttpClientTesting(),{provide:PROFESSIONAL_AUTH_HTTP,useFactory:()=>new HttpClient(inject(HttpBackend))},
   {provide:PROFESSIONAL_AUTH_WINDOW,useValue:browser},{provide:ISOLATED_AUTH_DEPLOYMENT,useValue:AUTH_DEPLOYMENT}]});
  http=TestBed.inject(HttpTestingController);auth=TestBed.inject(ProfessionalAuthService);auth.initialize();
  http.expectOne(ORIGIN+'/api/v1/auth/readiness').flush({}, {status:503,statusText:'Unavailable'});
  http.expectOne(ORIGIN+'/api/v1/auth/local/readiness').flush({status:'ready',profile:'local-auth',bridgeVersion:B2B_BROWSER_BRIDGE},{headers:JSON_HEADERS});TestBed.tick();
  auth.loginLocal('synthetic@example.invalid','test-only-password');
  http.expectOne(ORIGIN+'/api/v1/auth/local/login').flush({token_type:'Bearer',session_token:'A'.repeat(43),absolute_expires_at:new Date(Date.now()+3600_000).toISOString()},{headers:JSON_HEADERS});
  const c={companyId:101,displayName:null,permissions:['companies:read','assets:read','measurements:read','memberships:manage','permissions:manage']};
  http.expectOne(ORIGIN+'/api/v1/auth/me').flush({userId:17,displayName:null,companies:[c,{...c,companyId:102}]},{headers:JSON_HEADERS});auth.selectAccessCompany(101);TestBed.tick();
 });
 afterEach(()=>{auth.reset();http.verify();vi.restoreAllMocks();});
 function open(access=legacy()){const f=TestBed.createComponent(CompanyUserAccessComponent);f.componentRef.setInput('userId',20);f.detectChanges();
  http.expectOne(ORIGIN+'/api/v1/professional/users/20/access').flush(access,{headers:JSON_HEADERS});f.detectChanges();return {f,get:http.expectOne(PATH)};}
 function button(f:{nativeElement:HTMLElement},text:string){return [...f.nativeElement.querySelectorAll<HTMLButtonElement>('button')].find(b=>b.textContent?.trim()===text)!;}
 function confirm(f:{nativeElement:HTMLElement;detectChanges():void}){
  button(f,'Modifier les permissions').click();f.detectChanges();
  const box=f.nativeElement.querySelector<HTMLInputElement>('input[data-permission="predictions:read"]')!;box.checked=true;box.dispatchEvent(new Event('change'));f.detectChanges();
  const reason=f.nativeElement.querySelector('textarea')!;reason.value='Accès nécessaire à la consultation';reason.dispatchEvent(new Event('input'));f.detectChanges();
  button(f,'Vérifier les modifications').click();f.detectChanges();
 }
 it.each([403,404,503])('retains consultation without an editor when backend refuses (%s)',status=>{
  const {f,get}=open();
  const patch = vi.spyOn(auth, 'patchCompanyUserPermissions');
  expect(f.nativeElement.textContent).toContain('Vérification de la disponibilité');
  expect(f.nativeElement.querySelector('[data-permissions-unavailable]')).toBeNull();
  get.flush({}, {status,statusText:'Unavailable'});f.detectChanges();expect(f.nativeElement.textContent).toContain('Consultation uniquement');
  expect(f.nativeElement.textContent).toContain(status === 403 ? 'Modification des permissions non autorisée' : 'Modification des permissions non disponible');
  expect(f.nativeElement.textContent).not.toContain('n’est pas activée dans cet environnement');
  expect(f.nativeElement.querySelector('app-company-user-permissions-editor')).toBeNull();
  expect(patch).not.toHaveBeenCalled(); http.expectNone(r=>r.method==='PATCH');
  expect(button(f,'Modifier les permissions')).toBeUndefined();expect(f.nativeElement.querySelector('textarea,input')).toBeNull();f.destroy();
 });
 it.each(['FUTURE','INACTIVE'] as const)('shows disabled administration from backend availability %s without a management request',availability=>{
  const f=TestBed.createComponent(CompanyUserAccessComponent);f.componentRef.setInput('userId',20);f.detectChanges();
  const data=legacy();
  const capability:ProfessionalCapability={module:'permissions',action:'manage',label:'Modifier les permissions',
   requiredPermissions:[],roleCompatible:null,permissionStatus:'NOT_DEFINED',availability,status:'UNAVAILABLE',
   reason:availability==='FUTURE'?'FEATURE_FUTURE':'FEATURE_NOT_ACTIVE'};
  const patch=vi.spyOn(auth,'patchCompanyUserPermissions');
  http.expectOne(ORIGIN+'/api/v1/professional/users/20/access').flush({...data,capabilities:[...data.capabilities,capability]},{headers:JSON_HEADERS});f.detectChanges();
  const region:HTMLElement=f.nativeElement.querySelector('[data-permission-administration]');
  expect(region.textContent).toContain('Modification des permissions non disponible');
  expect(region.textContent).toContain('n’est pas activée dans cet environnement');
  expect(region.querySelector('input,textarea,form,app-company-user-permissions-editor')).toBeNull();
  expect(f.nativeElement.querySelectorAll('.capability-group')).toHaveLength(2);
  expect(f.nativeElement.querySelector('.permission-details')).not.toBeNull();
  expect(button(f,'Modifier les permissions')).toBeUndefined();expect(patch).not.toHaveBeenCalled();
  http.expectNone(PATH);http.expectNone(r=>r.method==='PATCH');f.destroy();
 });
 it('uses operator authority from the management GET even when the collaborator cannot manage permissions',()=>{
  const data=legacy();
  const capability:ProfessionalCapability={module:'permissions',action:'manage',label:'Modifier les permissions',
   requiredPermissions:['memberships:manage','permissions:manage'],roleCompatible:true,permissionStatus:'DENY',
   availability:'ACTIVE',status:'FORBIDDEN',reason:'MISSING_PERMISSION'};
  const {f,get}=open({...data,capabilities:[...data.capabilities,capability]});
  expect(button(f,'Modifier les permissions')).toBeUndefined();
  get.flush(read(),{headers:headers()});f.detectChanges();
  expect(button(f,'Modifier les permissions')).toBeDefined();
  expect(f.nativeElement.querySelector('[data-permissions-forbidden]')).toBeNull();
  expect(f.nativeElement.querySelector('[data-permissions-unavailable]')).toBeNull();
  http.expectNone(r=>r.method==='PATCH');f.destroy();
 });
 it('distinguishes an operator refusal on an active feature from feature deactivation',()=>{
  const data=legacy();
  const capability:ProfessionalCapability={module:'permissions',action:'manage',label:'Modifier les permissions',
   requiredPermissions:['memberships:manage','permissions:manage'],roleCompatible:true,permissionStatus:'ALLOW',
   availability:'ACTIVE',status:'PRECONDITION_REQUIRED',reason:'PERMISSION_TARGET_AND_DELEGATION_REQUIRED'};
  const {f,get}=open({...data,capabilities:[...data.capabilities,capability]});
  get.flush({}, {status:403,statusText:'Forbidden'});f.detectChanges();
  expect(f.nativeElement.querySelector('[data-permissions-forbidden]')?.textContent).toContain('non autorisée');
  expect(f.nativeElement.querySelector('[data-permissions-unavailable]')).toBeNull();
  expect(button(f,'Modifier les permissions')).toBeUndefined();
  http.expectNone(r=>r.method==='PATCH');f.destroy();
 });
 it.each([false,undefined])('does not expose editing with invalid backend authority %s',authority=>{
  const {f,get}=open();get.flush({...read(),canManagePermissions:authority},{headers:headers()});f.detectChanges();
  expect(button(f,'Modifier les permissions')).toBeUndefined();
  expect(f.nativeElement.querySelector('app-company-user-permissions-editor')).toBeNull();
  expect(f.nativeElement.textContent).toContain('disponibilité de la gestion des permissions n’a pas pu être confirmée');
  http.expectNone(r=>r.method==='PATCH');f.destroy();
 });
 it('requires explicit authority, shows locked rights, confirms delta once and rereads after commit',()=>{
  const {f,get}=open();expect(get.request.headers.get('Authorization')).toBe('Bearer '+'A'.repeat(43));get.flush(read(),{headers:headers()});f.detectChanges();
  button(f,'Modifier les permissions').click();f.detectChanges();expect(f.nativeElement.querySelectorAll('.locked input:disabled')).toHaveLength(2);
  expect(f.nativeElement.textContent).toContain('Droit administratif protégé');button(f,'Annuler').click();f.detectChanges();confirm(f);
  expect(f.nativeElement.textContent).toContain('déconnectera ce collaborateur de toutes ses sessions');http.expectNone(r=>r.method==='PATCH');
  const submit=button(f,'Confirmer l’enregistrement');submit.click();submit.click();f.detectChanges();const patch=http.expectOne(r=>r.url===PATH&&r.method==='PATCH');
  expect(patch.request.headers.get('If-Match')).toBe(read().etag);expect(patch.request.headers.get('X-Company-ID')).toBe('101');
  expect(patch.request.mode).toBe('same-origin');expect(patch.request.credentials).toBe('omit');expect(patch.request.redirect).toBe('error');expect(patch.request.cache).toBe('no-store');
  expect(patch.request.body).toEqual({add:['predictions:read'],remove:[],reason:'Accès nécessaire à la consultation'});expect(auth.permissionsWritePending()).toBe(true);expect(submit.disabled).toBe(true);
  patch.flush(result(),{headers:headers(1)});f.detectChanges();http.expectOne(ORIGIN+'/api/v1/professional/users/20/access').flush(legacy(1),{headers:JSON_HEADERS});f.detectChanges();
  http.expectOne(PATH).flush(read(1),{headers:headers(1)});f.detectChanges();expect(auth.permissionsWritePending()).toBe(false);expect(button(f,'Modifier les permissions')).toBeDefined();
  expect(f.nativeElement.querySelector('.confirmation')).toBeNull();expect(f.nativeElement.textContent).toContain('AUTHORIZED');f.destroy();
 });
 it.each([401,403,404,409,412,422,428,503])('handles PATCH HTTP %s without leaking server diagnostics or retrying',status=>{
  const {f,get}=open();get.flush(read(),{headers:headers()});f.detectChanges();confirm(f);button(f,'Confirmer l’enregistrement').click();f.detectChanges();
  http.expectOne(r=>r.url===PATH&&r.method==='PATCH').flush({detail:'private-server-secret'},{status,statusText:'Failure'});f.detectChanges();
  expect(f.nativeElement.textContent).not.toContain('private-server-secret');expect(auth.permissionsWritePending()).toBe(false);
  if(status===401){expect(auth.authenticated()).toBe(false);expect(f.nativeElement.querySelector('#collaborator-access-panel')).toBeNull();}
  else{expect(f.nativeElement.querySelector('[role="alert"]')).not.toBeNull();if(status!==422)expect(button(f,'Recharger les permissions')).toBeDefined();}
  http.expectNone(r=>r.method==='PATCH');f.destroy();
 });
 it.each(['logout','company-return'])('rejects late reads after %s',change=>{
  let value:unknown,status=0;auth.loadCompanyUserPermissions(20).subscribe({next:v=>value=v,error:e=>status=e.status});const r=http.expectOne(PATH);
  if(change==='logout')auth.reset();else{auth.selectAccessCompany(102);auth.selectAccessCompany(101);}r.flush(read(),{headers:headers()});expect(value).toBeUndefined();expect(status).toBe(403);
 });
 it('discards a PATCH result after a company round trip without applying old state',()=>{
  let value:unknown,status=0;
  auth.patchCompanyUserPermissions(parsePermissionManagement(read(),20,101),{add:['predictions:read'],remove:[],reason:'Accès pour consultation'})
   .subscribe({next:v=>value=v,error:e=>status=e.status});
  const request=http.expectOne(r=>r.url===PATH&&r.method==='PATCH');auth.selectAccessCompany(102);auth.selectAccessCompany(101);
  request.flush(result(),{headers:headers(1)});expect(value).toBeUndefined();expect(status).toBe(403);expect(auth.permissionsWritePending()).toBe(false);
 });
 it('restores keyboard focus when entering and cancelling edit mode',async()=>{
  vi.spyOn(HTMLElement.prototype,'getClientRects').mockReturnValue({length:1} as DOMRectList);
  const {f,get}=open();get.flush(read(),{headers:headers()});f.detectChanges();await f.whenStable();
  button(f,'Modifier les permissions').click();f.detectChanges();await f.whenStable();
  expect(document.activeElement).toBe(f.nativeElement.querySelector('textarea'));
  button(f,'Annuler').click();f.detectChanges();await f.whenStable();
  expect(document.activeElement).toBe(button(f,'Modifier les permissions'));f.destroy();
 });
 it('rereads after a conflict before allowing another edit',()=>{
  const {f,get}=open();get.flush(read(),{headers:headers()});f.detectChanges();confirm(f);button(f,'Confirmer l’enregistrement').click();f.detectChanges();
  http.expectOne(r=>r.url===PATH&&r.method==='PATCH').flush({}, {status:412,statusText:'Conflict'});f.detectChanges();
  expect(button(f,'Confirmer l’enregistrement').disabled).toBe(true);button(f,'Recharger les permissions').click();f.detectChanges();
  http.expectOne(ORIGIN+'/api/v1/professional/users/20/access').flush(legacy(1),{headers:JSON_HEADERS});f.detectChanges();
  http.expectOne(PATH).flush(read(1),{headers:headers(1)});f.detectChanges();
  expect(button(f,'Modifier les permissions').disabled).toBe(false);expect(f.nativeElement.querySelector('[role="alert"]')).toBeNull();f.destroy();
 });
 it('keeps a pending write guarded after panel closure and discards its result after logout',()=>{
  const {f,get}=open();get.flush(read(),{headers:headers()});f.detectChanges();confirm(f);button(f,'Confirmer l’enregistrement').click();f.detectChanges();
  const pending=http.expectOne(r=>r.url===PATH&&r.method==='PATCH');f.destroy();expect(pending.cancelled).toBe(false);expect(auth.permissionsWritePending()).toBe(true);
  let status=0;auth.patchCompanyUserPermissions(parsePermissionManagement(read(),20,101),{add:['predictions:read'],remove:[],reason:'Nouvelle tentative'}).subscribe({error:e=>status=e.status});
  expect(status).toBe(409);auth.reset();pending.flush(result(),{headers:headers(1)});expect(auth.permissionsWritePending()).toBe(false);expect(auth.authenticated()).toBe(false);http.expectNone(r=>r.method==='PATCH');
 });
 it('rejects false, missing and incoherent backend authority',()=>{
  for(const changed of [{canManagePermissions:false},{canManagePermissions:undefined},{companyId:102},{etag:'W/"weak"'},
   {delegablePermissions:['permissions:manage']},{scope:{companyId:101,level:'SITE',siteIds:[1],equipmentIds:null}}])expect(()=>parsePermissionManagement({...read(),...changed},20,101)).toThrow();
 });
 it('describes P101 as statistical analysis without a future-failure claim',()=>{
  const {f,get}=open();get.flush({...read(),delegablePermissions:['predictions:analyze']},{headers:headers()});f.detectChanges();
  button(f,'Modifier les permissions').click();f.detectChanges();
  const editor=f.nativeElement.querySelector('app-company-user-permissions-editor');
  expect(editor.textContent).toContain('Exécuter une analyse statistique P101');
  expect(editor.textContent).not.toContain('analyse prédictive');f.destroy();
 });
 it('never sends the bearer through generic HTTP or to another origin',()=>{
  for(const path of ['/api/v1/professional/users/20/permissions','https://foreign.invalid/api/v1/professional/users/20/permissions']){
   TestBed.inject(HttpClient).patch(path,{}).subscribe();const r=http.expectOne(path);expect(r.request.headers.has('Authorization')).toBe(false);r.flush({});}
 });
 it('cancels old discovery and clears the editor on company change',()=>{
  const {f,get}=open();auth.selectAccessCompany(102);f.detectChanges();expect(get.cancelled).toBe(true);
  http.expectOne(ORIGIN+'/api/v1/professional/users/20/access').flush({...legacy(),companyId:102,scope:{...legacy().scope,companyId:102}},{headers:JSON_HEADERS});f.detectChanges();
  http.expectOne(PATH).flush({}, {status:403,statusText:'Forbidden'});f.detectChanges();expect(button(f,'Modifier les permissions')).toBeUndefined();f.destroy();
 });
});
