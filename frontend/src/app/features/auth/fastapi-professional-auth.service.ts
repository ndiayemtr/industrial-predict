import { authStartupTiming } from './auth-startup-timing';
import { InterventionOperation, validateInterventionCommand } from '../predictions/models/r102-intervention.model';
import { FetchBackend, HttpClient, HttpErrorResponse, HttpHeaders, HttpResponse } from '@angular/common/http';
import { computed, DestroyRef, inject, Injectable, InjectionToken, signal } from '@angular/core';
import { safeIngestionDetail } from '../ingestion/ingestion-diagnostics';
import { catchError, defer, map, Observable, Subscription, take, throwError, throwIfEmpty, timeout } from 'rxjs';
import {
  authExactKeys, authJsonRecord, B2B_BROWSER_BRIDGE, isApplicationSessionToken, parseProfessionalProfile,
  PROFESSIONAL_AUTH_WINDOW, ProfessionalAuthBackend, ProfessionalProfile,
} from './professional-auth.model';
import type { DashboardRead } from '../dashboard/models/dashboard.model';
import { trackingCommand } from '../predictions/models/r102-tracking.model';
import { P101AnalysisRequest, validateP101Request } from '../predictions/models/p101-analysis.model';
import { R102Operation } from '../predictions/models/r102-history.model';
import { ISOLATED_AUTH_DEPLOYMENT, localAuthDeployment } from './isolated-auth-configuration';
import { PermissionPatchRequest, validatePermissionPatch } from './company-user-permissions.model';

export const AUTH_ME_PATH = '/api/v1/auth/me';
export const AUTH_LOGOUT_PATH = '/api/v1/auth/logout';

export interface ProfessionalAuthConfiguration {
  readonly origin: string;
  readonly bridgeVersion: typeof B2B_BROWSER_BRIDGE;
}

/**
 * Trusted integration port for a REAL server qualification, not an enable flag.
 * FastApiAuthReadinessVerifier checks the auth-only server's real readiness
 * contract. Neither /health, OpenAPI nor an unauthenticated /me 401 is proof.
 * The deployment configuration remains absent by default; of(undefined) is
 * only a unit double, never an activation procedure.
 */
export interface ProfessionalAuthReadinessVerifier {
  verify(configuration: Readonly<ProfessionalAuthConfiguration>): Observable<void>;
  verifyGoogle?(configuration: Readonly<ProfessionalAuthConfiguration>): Observable<void>;
}

export const PROFESSIONAL_AUTH_CONFIGURATION = new InjectionToken<ProfessionalAuthConfiguration | null>(
  'Explicit professional auth deployment', { providedIn: 'root', factory: () => null },
);
export const PROFESSIONAL_AUTH_READINESS_VERIFIER = new InjectionToken<ProfessionalAuthReadinessVerifier | null>(
  'Qualified server profile verification', { providedIn: 'root', factory: () => null },
);

// Dedicated Fetch transport: no global interceptor sees or spreads this bearer.
// The application's legacy HttpClient/XHR configuration remains unchanged.
export const PROFESSIONAL_AUTH_HTTP = new InjectionToken<HttpClient>('Professional auth HTTP', {
  providedIn: 'root', factory: () => new HttpClient(new FetchBackend()),
});

@Injectable({ providedIn: 'root' })
export class FastApiProfessionalAuthBackend implements ProfessionalAuthBackend {
  get bridgeVersion(): typeof B2B_BROWSER_BRIDGE { return B2B_BROWSER_BRIDGE; }
  private readonly http = inject(PROFESSIONAL_AUTH_HTTP);
  private readonly browser = inject(PROFESSIONAL_AUTH_WINDOW);
  private readonly configured = inject(PROFESSIONAL_AUTH_CONFIGURATION);
  private readonly verifier = inject(PROFESSIONAL_AUTH_READINESS_VERIFIER);
  private readonly deployment = inject(ISOLATED_AUTH_DEPLOYMENT);
  readonly localEnabled = computed(() => localAuthDeployment(this.deployment, this.browser?.location.origin ?? null));
  private readonly current = signal<'closed' | 'checking' | 'ready' | 'unavailable'>('closed');
  private verification: Subscription | null = null;
  private googleVerification: Subscription | null = null;
  private readonly localGoogleReady = signal(false);
  readonly availability = this.current.asReadonly();
  readonly ready = computed(() => (this.current() === 'ready' || this.localGoogleReady()) && this.configuration() !== null);
  readonly localReady = computed(() => this.localEnabled() && this.current() === 'ready' && this.configuration() !== null);
  readonly googleReady = computed(() => this.localEnabled() ? this.localGoogleReady() : this.ready());

  constructor() {
    const config = this.configuration();
    if (config && this.verifier) {
      this.current.set('checking');
      this.verification = defer(() => this.verifier!.verify(config)).pipe(
        take(1), throwIfEmpty(), timeout(10_000),
      ).subscribe({
        next: result => this.current.set(result === undefined ? 'ready' : 'unavailable'),
        error: () => this.current.set('unavailable'),
      });
      if (this.localEnabled() && this.verifier.verifyGoogle) {
        this.googleVerification = defer(() => this.verifier!.verifyGoogle!(config)).pipe(
          take(1), throwIfEmpty(), timeout(10_000),
        ).subscribe({ next: result => this.localGoogleReady.set(result === undefined), error: () => this.localGoogleReady.set(false) });
      }
    }
    inject(DestroyRef).onDestroy(() => {
      this.verification?.unsubscribe(); this.googleVerification?.unsubscribe(); this.localGoogleReady.set(false); this.current.set('closed');
    });
  }

  private configuration(): Readonly<ProfessionalAuthConfiguration> | null {
    const value: unknown = this.configured;
    if (!authJsonRecord(value) || !authExactKeys(value, ['origin', 'bridgeVersion']) || value['bridgeVersion'] !== B2B_BROWSER_BRIDGE
      || typeof value['origin'] !== 'string' || !this.browser) return null;
    try {
      const origin = new URL(value['origin']);
      if (origin.protocol !== 'https:' || origin.origin !== value['origin'] || origin.origin !== this.browser.location.origin) return null;
      return Object.freeze({ origin: origin.origin, bridgeVersion: B2B_BROWSER_BRIDGE });
    } catch { return null; }
  }

  loginLocal(email: string, password: string): Observable<unknown> {
    return defer(() => {
      const config = this.configuration();
      if (!config || !this.localReady()) return throwError(() => this.failure(503));
      const url = new URL('/api/v1/auth/local/login', config.origin).href;
      return this.http.post<unknown>(url, { email, password }, {
        headers: { Accept: 'application/json' }, observe: 'response', credentials: 'same-origin', mode: 'same-origin',
        redirect: 'error', cache: 'no-store', referrer: config.origin + '/', referrerPolicy: 'same-origin', transferCache: false,
      }).pipe(timeout(8_000), map(response => {
        this.response(response, url, 200);
        if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
        return response.body;
      }), catchError(error => throwError(() => this.failure(error instanceof HttpErrorResponse ? error.status : 503))));
    });
  }

  restoreLocalSession(): Observable<unknown> {
    return defer(() => {
      const config = this.configuration();
      if (!config || !this.localReady()) return throwError(() => this.failure(503));
      const url = new URL('/api/v1/auth/local/session', config.origin).href;
      return this.http.post<unknown>(url, null, {
        headers: { Accept: 'application/json' }, observe: 'response', credentials: 'same-origin', mode: 'same-origin',
        redirect: 'error', cache: 'no-store', referrer: config.origin + '/', referrerPolicy: 'same-origin', transferCache: false,
      }).pipe(authStartupTiming('restore'), timeout(8_000), map(response => {
        this.response(response, url, 200);
        if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
        return response.body;
      }));
    });
  }

  loadProfile(sessionToken: string): Observable<ProfessionalProfile> {
    return this.request(sessionToken, AUTH_ME_PATH, (url, headers) => this.http.get<unknown>(url, {
      headers, observe: 'response', credentials: 'omit', mode: 'same-origin', redirect: 'error',
      cache: 'no-store', referrer: new URL(url).origin + '/', referrerPolicy: 'same-origin', transferCache: false,
    }).pipe(authStartupTiming('profile'), map(response => {
      this.response(response, url, 200);
      if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError('Invalid auth response');
      return parseProfessionalProfile(response.body);
    })));
  }

  revokeSession(sessionToken: string): Observable<void> {
    return this.request(sessionToken, AUTH_LOGOUT_PATH, (url, headers) => this.http.post<unknown>(url, null, {
      headers, observe: 'response', credentials: 'same-origin', mode: 'same-origin', redirect: 'error',
      // Keep the browser-generated same-origin Origin required by logout.
      // A root-only referrer discloses no page path, query or session data.
      cache: 'no-store', referrer: new URL(url).origin + '/', referrerPolicy: 'same-origin', transferCache: false,
    }).pipe(map(response => {
      this.response(response, url, 204);
      if (response.body !== null) throw new TypeError('Invalid logout response');
    })));
  }

  loadDashboard(sessionToken: string, companyId: number, start: string, end: string): Observable<DashboardRead> {
    return this.request(sessionToken, '/api/v1/professional/dashboard', (url, headers) => {
      const target = new URL(url);
      target.search = new URLSearchParams({ company_id: String(companyId), start_time: start, end_time: end }).toString();
      return this.http.get<DashboardRead>(target.href, {
        headers, observe: 'response', credentials: 'omit', mode: 'same-origin', redirect: 'error',
        cache: 'no-store', referrer: target.origin + '/', referrerPolicy: 'same-origin', transferCache: false,
      }).pipe(map(response => {
        this.response(response, target.href, 200);
        if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json'
          || response.body?.scope.company_id !== companyId || response.body.scope.site_id !== null
          || response.body.scope.equipment_id !== null) throw new TypeError('Invalid dashboard scope');
        return response.body;
      }));
    });
  }

  analyzeP101(sessionToken: string, equipmentId: number, body: P101AnalysisRequest): Observable<unknown> {
    return defer(() => {
      validateP101Request(equipmentId, body);
      const payload = { ...body };
      return this.request(sessionToken, `/api/v1/equipments/${equipmentId}/p101-analysis`, (url, headers) =>
        this.http.post<unknown>(url, payload, {
          headers: headers.set('X-Company-ID', String(body.company_id)), observe: 'response', credentials: 'omit',
          mode: 'same-origin', redirect: 'error', cache: 'no-store', referrer: new URL(url).origin + '/',
          referrerPolicy: 'same-origin', transferCache: false,
        }).pipe(map(response => {
          this.response(response, url, 200);
          if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
          return response.body;
        })), true, true);
    });
  }

  r102History(sessionToken: string, companyId: number, equipmentId: number, operation: R102Operation): Observable<unknown> {
    return defer(() => {
      if (![companyId,equipmentId].every(v=>Number.isSafeInteger(v) && v>0 && v<=2147483647)) throw new TypeError('Périmètre R102 invalide.');
      let path = `/api/v1/equipments/${equipmentId}/r102-recommendations`;
      if (operation.kind === 'list') {
        if (!Number.isSafeInteger(operation.page) || operation.page<1) throw new TypeError();
        path += `?page=${operation.page}&page_size=20`;
      } else if (operation.kind === 'detail') {
        if (!Number.isSafeInteger(operation.id) || operation.id<1) throw new TypeError();
        path += `/${operation.id}`;
      } else {
        validateP101Request(equipmentId, operation.body.analysis);
        if (operation.body.analysis.company_id !== companyId || !/^[a-f0-9]{64}$/.test(operation.body.expected_business_sha256)) throw new TypeError();
      }
      return this.request(sessionToken,path,(url,headers)=>this.http.request<unknown>(
        operation.kind === 'record' ? 'POST' : 'GET',url,{
          body: operation.kind === 'record' ? operation.body : undefined,
          headers:headers.set('X-Company-ID',String(companyId)),observe:'response',credentials:'omit',
          mode:'same-origin',redirect:'error',cache:'no-store',referrer:new URL(url).origin+'/',referrerPolicy:'same-origin',transferCache:false,
        }).pipe(map(response=>{
          if (!(operation.kind === 'record' ? [200,201] : [200]).includes(response.status)) throw new TypeError();
          this.response(response,url,response.status);
          if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
          if (operation.kind==='record' && (!authJsonRecord(response.body)
              || response.body['created']!==(response.status===201))) throw new TypeError('Confirmation R102 incohérente.');
          return response.body;
        })),true,true);
    });
  }

  maintenanceEffectiveness(sessionToken:string,companyId:number,maintenanceId:number,operation:import('../maintenance/models/maintenance-effectiveness.model').EffectivenessOperation):Observable<unknown> {
    return defer(()=>{
      if(![companyId,maintenanceId].every(v=>Number.isInteger(v)&&v>0&&v<=2147483647))throw new TypeError('Périmètre invalide');
      if(operation.kind==='history'&&(!Number.isInteger(operation.page)||operation.page<1||operation.page>1000000))throw new TypeError('Page invalide');
      if(operation.kind==='detail'&&(!Number.isInteger(operation.id)||operation.id<1||operation.id>2147483647))throw new TypeError('Évaluation invalide');
      const path=`/api/v1/maintenance/${maintenanceId}/effectiveness`+(operation.kind==='detail'?`/${operation.id}`:operation.kind==='history'?`?page=${operation.page}`:'');
      return this.request(sessionToken,path,(url,headers)=>this.http.request<unknown>(operation.kind==='evaluate'?'POST':'GET',url,{
        body:operation.kind==='evaluate'?operation.body:undefined,headers:headers.set('X-Company-ID',String(companyId)),observe:'response',
        credentials:'omit',mode:'same-origin',redirect:'error',cache:'no-store',referrer:new URL(url).origin+'/',referrerPolicy:'same-origin',transferCache:false,
      }).pipe(map(response=>{this.response(response,url,operation.kind==='evaluate'?201:200);if(response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase()!=='application/json')throw new TypeError();return response.body;})),true,true);
    });
  }

  maintenanceExecution(sessionToken:string,companyId:number,maintenanceId:number,operation:import('../maintenance/models/maintenance-execution.model').ExecutionOperation):Observable<unknown> {
    return defer(()=>{
      if(![companyId,maintenanceId].every(v=>Number.isInteger(v)&&v>0&&v<=2147483647))throw new TypeError('Périmètre invalide');
      const path=`/api/v1/maintenance/${maintenanceId}/`+(operation.kind==='assignees'?`execution-assignees?page=${operation.page}`:'execution');
      return this.request(sessionToken,path,(url,headers)=>this.http.request<unknown>(operation.kind==='write'?'POST':'GET',url,{
        body:operation.kind==='write'?operation.body:undefined,headers:headers.set('X-Company-ID',String(companyId)),observe:'response',
        credentials:'omit',mode:'same-origin',redirect:'error',cache:'no-store',referrer:new URL(url).origin+'/',referrerPolicy:'same-origin',transferCache:false,
      }).pipe(map(response=>{this.response(response,url,200);if(response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase()!=='application/json')throw new TypeError();return response.body;})),true,true);
    });
  }

  r102Intervention(sessionToken:string,companyId:number,equipmentId:number,recordId:number,operation:InterventionOperation):Observable<unknown> {
    return defer(()=>{
      if(![companyId,equipmentId,recordId].every(v=>Number.isSafeInteger(v)&&v>0&&v<=2147483647))throw new TypeError('Périmètre invalide');
      if(operation.kind==='create')validateInterventionCommand(operation.body);
      const path=`/api/v1/equipments/${equipmentId}/r102-recommendations/${recordId}/maintenance`;
      return this.request(sessionToken,path,(url,headers)=>this.http.request<unknown>(operation.kind==='read'?'GET':'POST',url,{
        body:operation.kind==='create'?operation.body:undefined,headers:headers.set('X-Company-ID',String(companyId)),observe:'response',
        credentials:'omit',mode:'same-origin',redirect:'error',cache:'no-store',referrer:new URL(url).origin+'/',referrerPolicy:'same-origin',transferCache:false,
      }).pipe(map(response=>{this.response(response,url,operation.kind==='create'?201:200);
        if(response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase()!=='application/json')throw new TypeError();return response.body;})),true,true);
    });
  }

  r102Tracking(sessionToken: string, companyId: number, equipmentId: number, recordId: number,
    operation: import('../predictions/models/r102-tracking.model').TrackingOperation): Observable<unknown> {
    return defer(() => {
      if (![companyId,equipmentId,recordId].every(v=>Number.isSafeInteger(v) && v>0 && v<=2147483647)) throw new TypeError('Requête de suivi invalide.');
      const path=`/api/v1/equipments/${equipmentId}/r102-recommendations/${recordId}/tracking`;
      const body=operation.kind==='read'?undefined:trackingCommand(operation);
      return this.request(sessionToken,path,(url,headers)=>this.http.request<unknown>(operation.kind==='read'?'GET':'POST',url,{
        body,
        headers:headers.set('X-Company-ID',String(companyId)),observe:'response',credentials:'omit',
        mode:'same-origin',redirect:'error',cache:'no-store',referrer:new URL(url).origin+'/',referrerPolicy:'same-origin',transferCache:false,
      }).pipe(map(response=>{
        this.response(response,url,200);
        if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase()!=='application/json') throw new TypeError();
        return response.body;
      })),true,true);
    });
  }

  acknowledgeAlert(sessionToken: string, companyId: number, alertId: number): Observable<unknown> {
    return defer(() => {
      if (![companyId, alertId].every(v => Number.isSafeInteger(v) && v > 0 && v <= 2147483647)) throw new TypeError('Périmètre invalide');
      return this.request(sessionToken, `/api/v1/alerts/${alertId}/acknowledgement`, (url, headers) => this.http.post<unknown>(url, {}, {
        headers: headers.set('X-Company-ID', String(companyId)), observe: 'response', credentials: 'omit', mode: 'same-origin',
        redirect: 'error', cache: 'no-store', referrer: new URL(url).origin + '/', referrerPolicy: 'same-origin', transferCache: false,
      }).pipe(map(response => { this.response(response, url, 200); return response.body; })), true, true);
    });
  }

  readBusiness(sessionToken: string, companyId: number, path: string): Observable<HttpResponse<unknown>> {
    if (!Number.isSafeInteger(companyId) || companyId <= 0
      || (!/^\/api\/v1\/(companies|sites|equipments|sensors|measurements|maintenance|dashboard|equipment-monitoring|predictive-insights)(\/[1-9]\d*)?(\?[^#]*)?$/.test(path)
        && path !== '/api/v1/sensors/write-capabilities'
        && !/^\/api\/v1\/analytics(?:\?[^#]*)?$/.test(path)
        && !/^\/api\/v1\/alerts(?:\/(?:[1-9]\d*|indicators))?(?:\?[^#]*)?$/.test(path)
        && !/^\/api\/v1\/equipments\/[1-9]\d*\/predictions(?:\?[^#]*)?$/.test(path))) {
      return throwError(() => this.failure(403));
    }
    return this.request(sessionToken, path, (url, headers) => this.http.get<unknown>(url, {
      headers: headers.set('X-Company-ID', String(companyId)), observe: 'response', credentials: 'omit',
      mode: 'same-origin', redirect: 'error', cache: 'no-store', referrer: new URL(url).origin + '/',
      referrerPolicy: 'same-origin', transferCache: false,
    }).pipe(map(response => {
      this.response(response, url, 200);
      if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
      return response;
    })), true, true); // A failed business read does not invalidate authentication readiness.
  }

  ingestionManagement(sessionToken:string,companyId:number,method:'GET'|'POST',path:string,body?:unknown):Observable<unknown> {
    const read=/^\/api\/v1\/ingestion-management\/(?:catalogue|sources(?:\/[0-9a-f-]{36})?|batches(?:\/[0-9a-f-]{36})?|refusals(?:\/[0-9a-f-]{36})?|measurements\/[1-9]\d*\/provenance)(?:\?[^#]*)?$/.test(path);
    const write=/^\/api\/v1\/ingestion-management\/(?:sources(?:\/[0-9a-f-]{36}\/(?:rotate|revoke))?|csv\/(?:preview|confirm))$/.test(path);
    if (!Number.isSafeInteger(companyId)||companyId<=0||!(method==='GET'?read:method==='POST'&&write)) return throwError(()=>this.failure(403));
    return this.request(sessionToken,path,(url,headers)=>this.http.request<unknown>(method,url,{
      body,headers:headers.set('X-Company-ID',String(companyId)),observe:'response',credentials:'omit',mode:'same-origin',
      redirect:'error',cache:'no-store',referrer:new URL(url).origin+'/',referrerPolicy:'same-origin',transferCache:false,
    }).pipe(map(response=>{this.response(response,url,200);return response.body;})),true,true,true,true);
  }

  loadAccess(sessionToken: string, companyId: number): Observable<unknown> {
    if (!Number.isSafeInteger(companyId) || companyId <= 0) return throwError(() => this.failure(403));
    return this.request(sessionToken, '/api/v1/auth/access', (url, headers) => this.http.get<unknown>(url, {
      headers: headers.set('X-Company-ID', String(companyId)), observe: 'response', credentials: 'omit',
      mode: 'same-origin', redirect: 'error', cache: 'no-store', referrer: new URL(url).origin + '/',
      referrerPolicy: 'same-origin', transferCache: false,
    }).pipe(map(response => {
      this.response(response, url, 200);
      if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') {
        throw new TypeError('Invalid access response');
      }
      return response.body;
    })));
  }

  loadCompanyUserAccess(sessionToken: string, companyId: number, userId: number): Observable<unknown> {
    if (![companyId, userId].every(id => Number.isSafeInteger(id) && id > 0 && id <= 2147483647)) {
      return throwError(() => this.failure(403));
    }
    return this.request(sessionToken, `/api/v1/professional/users/${userId}/access`, (url, headers) =>
      this.http.get<unknown>(url, { headers: headers.set('X-Company-ID', String(companyId)),
        observe: 'response', credentials: 'omit', mode: 'same-origin', redirect: 'error', cache: 'no-store',
        referrer: new URL(url).origin + '/', referrerPolicy: 'same-origin', transferCache: false,
      }).pipe(map(response => {
        this.response(response, url, 200);
        if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
        return response.body;
      })), true, true);
  }

  loadCompanyUserPermissions(sessionToken: string, companyId: number, userId: number): Observable<unknown> {
    return this.permissionsRequest(sessionToken, companyId, userId);
  }

  patchCompanyUserPermissions(sessionToken: string, companyId: number, userId: number,
      body: PermissionPatchRequest, etag: string): Observable<unknown> {
    validatePermissionPatch(body);
    if (!/^"permissions-v1-[1-9][0-9]*-(0|[1-9][0-9]*)"$/.test(etag)) return throwError(() => this.failure(422, true));
    return this.permissionsRequest(sessionToken, companyId, userId, { add: [...body.add], remove: [...body.remove], reason: body.reason }, etag);
  }

  private permissionsRequest(sessionToken: string, companyId: number, userId: number,
      body?: PermissionPatchRequest, etag?: string): Observable<unknown> {
    if (![companyId,userId].every(id => Number.isSafeInteger(id) && id > 0 && id <= 2147483647))
      return throwError(() => this.failure(403));
    return this.request(sessionToken, `/api/v1/professional/users/${userId}/permissions`, (url, headers) =>
      this.http.request<unknown>(body ? 'PATCH' : 'GET', url, {
        headers: etag ? headers.set('X-Company-ID',String(companyId)).set('If-Match',etag) : headers.set('X-Company-ID',String(companyId)),
        ...(body ? {body} : {}), observe:'response', credentials:'omit', mode:'same-origin', redirect:'error', cache:'no-store',
        referrer:new URL(url).origin+'/', referrerPolicy:'same-origin', transferCache:false,
      }).pipe(map(response => {
        this.response(response,url,200);
        const value = response.body;
        const inner = body && value && typeof value === 'object' ? (value as {access?: {etag?:unknown}}).access : value;
        if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json'
          || !inner || typeof inner !== 'object' || response.headers.get('ETag') !== (inner as {etag?:unknown}).etag) throw new TypeError();
        return value;
      })), true, true, true);
  }

  loadCompanyUsers(sessionToken: string, companyId: number, page: number): Observable<unknown> {
    if (!Number.isSafeInteger(companyId) || companyId <= 0 || !Number.isSafeInteger(page) || page <= 0) {
      return throwError(() => this.failure(403));
    }
    return this.request(sessionToken, `/api/v1/professional/users?page=${page}&page_size=20`, (url, headers) =>
      this.http.get<unknown>(url, { headers: headers.set('X-Company-ID', String(companyId)),
        observe: 'response', credentials: 'omit', mode: 'same-origin', redirect: 'error', cache: 'no-store',
        referrer: new URL(url).origin + '/', referrerPolicy: 'same-origin', transferCache: false,
      }).pipe(map(response => {
        this.response(response, url, 200);
        if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') {
          throw new TypeError('Invalid users response');
        }
        return response.body;
      })), true);
  }

  invitation(sessionToken: string, companyId: number,
    operation: import('./company-invitations.model').InvitationOperation, data: Record<string, unknown> = {}): Observable<unknown> {
    let path = '/api/v1/professional/invitations';
    if (!Number.isSafeInteger(companyId) || companyId <= 0) return throwError(() => this.failure(403));
    if (operation === 'readiness') path += '/readiness';
    else if (operation === 'list') {
      const page = data['page'] ?? 1;
      if (!Number.isSafeInteger(page) || (page as number) < 1) return throwError(() => this.failure(403));
      path += '?page=' + page;
    } else if (operation === 'revoke') {
      if (typeof data['id'] !== 'string' || !/^[0-9a-f-]{36}$/.test(data['id'])) return throwError(() => this.failure(403));
      path += '/' + data['id'] + '/revoke';
    } else if (operation !== 'create') return throwError(() => this.failure(403));
    const write = operation === 'create' || operation === 'revoke';
    return this.request(sessionToken, path, (url, headers) => this.http.request<unknown>(write ? 'POST' : 'GET', url, {
      headers: headers.set('X-Company-ID', String(companyId)),
      body: operation === 'create' ? { email: data['email'], role: 'reader' } : undefined,
      observe: 'response', credentials: 'omit', mode: 'same-origin', redirect: 'error', cache: 'no-store',
      referrer: new URL(url).origin + '/', referrerPolicy: 'same-origin', transferCache: false,
    }).pipe(map(response => {
      this.response(response, url, operation === 'create' ? 201 : 200);
      if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
      return response.body;
    })), true, true);
  }

  private response(response: HttpResponse<unknown>, url: string, status: number): void {
    if (response.status !== status || response.redirected || (response.url !== null && response.url !== url)
      || !response.headers.get('Cache-Control')?.split(',').some(item => item.trim().toLowerCase() === 'no-store')) {
      throw new TypeError('Invalid auth response');
    }
  }

  updateCompany(sessionToken: string, companyId: number, body: unknown): Observable<HttpResponse<unknown>> {
    if (!Number.isSafeInteger(companyId) || companyId <= 0) return throwError(() => this.failure(403));
    return this.request(sessionToken, `/api/v1/companies/${companyId}`, (url, headers) => this.http.request<unknown>('PATCH', url, {
      body,
      headers: headers.set('X-Company-ID', String(companyId)), observe: 'response', credentials: 'omit',
      mode: 'same-origin', redirect: 'error', cache: 'no-store', referrer: new URL(url).origin + '/',
      referrerPolicy: 'same-origin', transferCache: false,
    }).pipe(map(response => {
      this.response(response, url, 200);
      if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json'
        || !authJsonRecord(response.body) || response.body['id'] !== companyId) throw new TypeError('Invalid company response');
      return response;
    })), true);
  }

  writeSensor(sessionToken: string, companyId: number, method: 'POST' | 'PATCH', path: string, body: unknown, version?: string): Observable<HttpResponse<unknown>> {
    if (!Number.isSafeInteger(companyId) || companyId < 1
      || !(method === 'POST' && path === '/api/v1/sensors' || method === 'PATCH' && /^\/api\/v1\/sensors\/[1-9]\d*$/.test(path))) {
      return throwError(() => this.failure(403));
    }
    return this.request(sessionToken, path, (url, headers) => this.http.request<unknown>(method, url, {
      body, headers: version ? headers.set('X-Company-ID', String(companyId)).set('If-Match', version) : headers.set('X-Company-ID', String(companyId)),
      observe: 'response', credentials: 'omit', mode: 'same-origin', redirect: 'error', cache: 'no-store',
      referrer: new URL(url).origin + '/', referrerPolicy: 'same-origin', transferCache: false,
    }).pipe(map(response => {
      this.response(response, url, method === 'POST' ? 201 : 200);
      if (response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json'
        || !authJsonRecord(response.body) || typeof response.body['write_version'] !== 'string'
        || !/^[a-f0-9]{64}$/.test(response.body['write_version'])) throw new TypeError('Confirmation Sensors invalide.');
      if (method === 'PATCH' && response.body['id'] !== Number(path.split('/').pop())) throw new TypeError('Capteur confirmé incohérent.');
      return response;
    })), true, true, false, false, true);
  }

  private request<T>(sessionToken: string, path: string,
      operation: (url: string, headers: HttpHeaders) => Observable<T>, businessRead = false, optionalFeature = false,
      permissionAdministration = false, ingestion = false, sensors = false): Observable<T> {
    return defer(() => {
      const config = this.configuration();
      if (!this.ready() || !config) return throwError(() => this.failure(503));
      if (!isApplicationSessionToken(sessionToken)) return throwError(() => this.failure(401));
      const url = new URL(path, config.origin).href;
      // Headers are request-local, never default headers or browser storage.
      const headers = new HttpHeaders({ Authorization: 'Bearer ' + sessionToken, Accept: 'application/json' });
      return operation(url, headers).pipe(timeout(8_000), catchError(error => {
        const status = error instanceof HttpErrorResponse ? error.status : 503;
        if (businessRead && /^\/api\/v1\/measurements(?:\/[1-9]\d*)?(?:\?[^#]*)?$/.test(path)
          && status === 503 && error instanceof HttpErrorResponse && error.error?.detail?.code === 'MEASUREMENT_VALUE_UNAVAILABLE') {
          return throwError(() => new HttpErrorResponse({status:503,error:{detail:{code:'MEASUREMENT_VALUE_UNAVAILABLE'}}}));
        }
        if (!optionalFeature && status !== 401 && status !== 403 && !(businessRead && [400, 404, 409, 422].includes(status))) this.current.set('unavailable');
        // Do not retain/forward response bodies, headers or diagnostics that
        // could reflect a token, nor redirect URLs chosen by another service.
        if (sensors) {
          const source = error instanceof HttpErrorResponse ? error.error : null;
          const codes = ['SENSOR_CODE_CONFLICT','SENSOR_EQUIPMENT_UNAVAILABLE','SENSOR_CONCURRENT_WRITE',
            'SENSOR_CONSTRAINT_CONFLICT','SENSOR_STALE_VERSION','SENSOR_VERSION_REQUIRED','SENSOR_NOT_FOUND','SENSOR_WRITE_UNCONFIRMED'];
          const fields = ['name','code','description','status','equipment_id','sensor_type','unit'];
          const types = ['sensor_blank','sensor_null_not_allowed','missing','string_too_short','string_too_long','string_type','int_type','enum'];
          const detail = status === 422 && Array.isArray(source?.detail) ? source.detail
            .filter((item: {loc?: unknown[]; type?: unknown}) => Array.isArray(item?.loc) && item.loc.length === 2
              && item.loc[0] === 'body' && fields.includes(String(item.loc[1])) && types.includes(String(item.type)))
            .map((item: {loc: unknown[]; type: unknown}) => ({loc: item.loc, type: item.type}))
            : { code: codes.includes(source?.detail?.code) ? source.detail.code : undefined };
          return throwError(() => new HttpErrorResponse({ status: [0,401,403,404,409,422,428,503].includes(status) ? status : 503,
            statusText: 'SENSOR_WRITE_REFUSED', error: { detail } }));
        }
        if (ingestion) return throwError(() => new HttpErrorResponse({
          status: [0,401,403,404,408,409,413,415,422,429,503].includes(status) ? status : 503,
          statusText: 'INGESTION_REQUEST_FAILED',
          error: safeIngestionDetail(status, error instanceof HttpErrorResponse ? error.error : undefined),
        }));
        if (permissionAdministration) return throwError(() => new HttpErrorResponse({
          status: [0,401,403,404,409,412,422,428,503].includes(status) ? status : 503,
          statusText: 'PERMISSION_REQUEST_FAILED',
        }));
        return throwError(() => this.failure(status, businessRead));
      }));
    });
  }

  private failure(status: number, businessRead = false): HttpErrorResponse {
    const code = businessRead && [400, 404, 409, 422].includes(status) ? status
      : status === 0 ? 0 : status === 401 ? 401 : status === 403 ? 403 : status === 429 ? 429 : 503;
    return new HttpErrorResponse({ status: code, statusText: code === 401 ? 'AUTHENTICATION_REQUIRED'
      : code === 403 ? 'B2B_FORBIDDEN' : [400, 404, 422].includes(code) ? 'BUSINESS_READ_REFUSED' : 'B2B_RUNTIME_UNAVAILABLE' });
  }
}
