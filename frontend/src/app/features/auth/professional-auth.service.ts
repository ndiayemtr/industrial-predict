import { toObservable } from '@angular/core/rxjs-interop';
import { ExecutionOperation,ExecutionView,AssigneePage,parseExecution,parseAssignees,validateExecutionCommand } from '../maintenance/models/maintenance-execution.model';
import { EffectivenessOperation,EffectivenessView,EffectivenessPage,parseEffectiveness,parseEffectivenessPage,validateEffectivenessCommand } from '../maintenance/models/maintenance-effectiveness.model';
import { measurementInstant } from '../measurements/utils/measurement-time';
import { safeIngestionDetail } from '../ingestion/ingestion-diagnostics';
import { InterventionOperation, InterventionView, parseIntervention, validateInterventionCommand } from '../predictions/models/r102-intervention.model';
import { HttpResponse, HttpErrorResponse } from '@angular/common/http';
import { computed, DestroyRef, Injector, effect, inject, Injectable, signal, untracked } from '@angular/core';
import { filter, switchMap, of, tap, catchError, defer, finalize, forkJoin, map, Observable, shareReplay, Subscription, take, throwError, throwIfEmpty, timeout } from 'rxjs';
import {
  B2B_BROWSER_BRIDGE, GOOGLE_OIDC_START_PATH, PROFESSIONAL_AUTH_BACKEND,
  PROFESSIONAL_AUTH_WINDOW, ProfessionalAuthState, authJsonRecord as record,
  authExactKeys as keys, isApplicationSessionToken, parseProfessionalProfile, dashboardCompanies,
} from './professional-auth.model';
import { dashboardDeployment, ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import type { DashboardRead } from '../dashboard/models/dashboard.model';
import { PROFESSIONAL_CONNECTION_PREPARATION } from './professional-connection.model';
import { ProfessionalAccess, parseProfessionalAccess } from './professional-access.model';
import { CompanyUsersPage, parseCompanyUsers } from './company-users.model';
import { CompanyUserAccess, parseCompanyUserAccess } from './company-user-access.model';
import { PermissionManagementRead, PermissionPatchRequest, PermissionPatchResponse,
  parsePermissionManagement, parsePermissionPatchResponse, validatePermissionPatch } from './company-user-permissions.model';
import { InvitationOperation, parseInvitationResponse } from './company-invitations.model';
import { P101AnalysisRequest, P101AnalysisResponse, parseP101Response, validateP101Request } from '../predictions/models/p101-analysis.model';
import { R102Operation, parseR102Record, parseR102Page, parseR102Result } from '../predictions/models/r102-history.model';
import { TrackingOperation, parseTracking, R102Tracking, trackingCommand } from '../predictions/models/r102-tracking.model';

@Injectable({ providedIn: 'root' })
export class ProfessionalAuthService {
  private readonly backend = inject(PROFESSIONAL_AUTH_BACKEND);
  private readonly browser = inject(PROFESSIONAL_AUTH_WINDOW);
  private readonly deployment = inject(ISOLATED_AUTH_DEPLOYMENT);
  private readonly current = signal<ProfessionalAuthState>({ status: 'initial' });
  private readonly loginMethod = signal<'google' | 'local'>('google');
  private readonly injector = inject(Injector);
  private readonly startupStatus = computed(() => this.backend?.availability?.() ?? (this.backendReady() ? 'ready' : 'unavailable'));
  private initialized = false;
  private token: string | null = null;
  private expiresAt = 0;
  private generation = 0;
  private companyGeneration = 0;
  private pending: Subscription | null = null;
  private popup: Window | null = null;
  private messageListener: ((event: MessageEvent<unknown>) => void) | null = null;
  private poll: number | null = null;
  private loginDeadline: number | null = null;
  private expiryTimer: number | null = null;
  private readonly permissionWritePending = signal(false);
  readonly permissionsWritePending = this.permissionWritePending.asReadonly();

  readonly state = this.current.asReadonly();
  readonly backendReady = computed(() => {
    if (!this.backend || this.backend.bridgeVersion !== B2B_BROWSER_BRIDGE || !this.backend.ready() || !this.browser) return false;
    try {
      const origin = new URL(this.browser.location.origin);
      return origin.protocol === 'https:' && origin.origin === this.browser.location.origin;
    } catch { return false; }
  });
  readonly busy = computed(() => ['connecting', 'loading-profile', 'signing-out'].includes(this.state().status));
  readonly authenticated = computed(() => this.state().status === 'authenticated');
  readonly profile = computed(() => { const state = this.state(); return state.status === 'authenticated' ? state.profile : null; });
  readonly dashboardEnabled = computed(() => dashboardDeployment(this.deployment, this.browser?.location.origin ?? null));
  readonly dashboardCompanies = computed(() => this.dashboardEnabled() ? dashboardCompanies(this.profile()) : []);
  private readonly selectedCompany = signal<number | null>(null);
  readonly activeCompany = computed(() => {
    const companies = this.dashboardCompanies();
    return companies.find(c => c.companyId === this.selectedCompany()) ?? (companies.length === 1 ? companies[0] : null);
  });
  readonly contextCompany = computed(() => {
    const companies = this.profile()?.companies ?? [];
    return companies.find(company => company.companyId === this.selectedCompany())
      ?? this.activeCompany() ?? (companies.length === 1 ? companies[0] : null);
  });
  selectCompany(companyId: number): boolean {
    if (!this.dashboardCompanies().some(c => c.companyId === companyId)) return false;
    // Selecting the already effective sole company is not a scope change.
    // A route guard must not invalidate an in-flight server capability response.
    if (this.contextCompany()?.companyId !== companyId) this.companyGeneration++;
    this.selectedCompany.set(companyId);
    return true;
  }
  readonly accessCompany = computed(() => {
    const companies = this.profile()?.companies ?? [];
    return companies.find(c => c.companyId === this.selectedCompany()) ?? this.activeCompany() ?? companies.at(0) ?? null;
  });
  selectAccessCompany(companyId: number): boolean {
    if (!this.profile()?.companies.some(c => c.companyId === companyId)) return false;
    if (this.contextCompany()?.companyId !== companyId) this.companyGeneration++;
    this.selectedCompany.set(companyId);
    return true;
  }
  readonly canViewCompanyUsers = computed(() => this.localEnabled() && this.authenticated() && this.backendReady()
    && this.accessCompany()?.permissions.includes('memberships:manage') === true);

  loadCompanyUserAccess(userId: number): Observable<CompanyUserAccess> {
    return defer(() => {
      const company = this.accessCompany(), token = this.token, generation = this.generation;
      const companyGeneration = this.companyGeneration;
      if (!this.authenticated() || !token || Date.now() >= this.expiresAt) return throwError(() => new HttpErrorResponse({ status: 401 }));
      if (!this.localEnabled() || !this.backendReady() || !this.backend?.loadCompanyUserAccess) {
        return throwError(() => new HttpErrorResponse({ status: 503 }));
      }
      if (!this.canViewCompanyUsers() || !company || !Number.isSafeInteger(userId) || userId <= 0 || userId > 2147483647) {
        return throwError(() => new HttpErrorResponse({ status: 403 }));
      }
      return this.backend.loadCompanyUserAccess(token, company.companyId, userId).pipe(map(value => {
        if (generation === this.generation && Date.now() >= this.expiresAt) throw new HttpErrorResponse({ status: 401 });
        if (generation !== this.generation || companyGeneration !== this.companyGeneration
          || this.accessCompany()?.companyId !== company.companyId || !this.canViewCompanyUsers()) {
          throw new HttpErrorResponse({ status: 403 });
        }
        return parseCompanyUserAccess(value, userId, company.companyId);
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({ status: 'expired' });
        return throwError(() => error);
      }));
    });
  }

  private permissionContext(userId: number) {
    const company = this.accessCompany(), token = this.token, generation = this.generation, companyGeneration = this.companyGeneration;
    if (!this.authenticated() || !token) throw new HttpErrorResponse({status:401});
    if (Date.now() >= this.expiresAt) {
      this.fail({status:'expired'});
      throw new HttpErrorResponse({status:401});
    }
    if (!this.localEnabled() || !this.backendReady() || !this.canViewCompanyUsers() || !company
      || !Number.isSafeInteger(userId) || userId <= 0 || userId > 2147483647) throw new HttpErrorResponse({status:403});
    return { token, companyId: company.companyId, generation, check: () => {
      if (generation === this.generation && Date.now() >= this.expiresAt) throw new HttpErrorResponse({status:401});
      if (generation !== this.generation || companyGeneration !== this.companyGeneration
        || this.accessCompany()?.companyId !== company.companyId || !this.canViewCompanyUsers()) throw new HttpErrorResponse({status:403});
    }};
  }

  loadCompanyUserPermissions(userId: number): Observable<PermissionManagementRead> {
    return defer(() => {
      const context = this.permissionContext(userId);
      if (!this.backend?.loadCompanyUserPermissions) return throwError(() => new HttpErrorResponse({status:503}));
      return this.backend.loadCompanyUserPermissions(context.token, context.companyId, userId).pipe(map(value => {
        context.check();
        return parsePermissionManagement(value, userId, context.companyId);
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && context.generation === this.generation) this.fail({status:'expired'});
        return throwError(() => error instanceof HttpErrorResponse ? error : new HttpErrorResponse({status:503}));
      }));
    });
  }

  patchCompanyUserPermissions(previous: PermissionManagementRead, body: PermissionPatchRequest): Observable<PermissionPatchResponse> {
    return defer(() => {
      const context = this.permissionContext(previous.userId);
      validatePermissionPatch(body);
      if (previous.canManagePermissions !== true || previous.companyId !== context.companyId) throw new HttpErrorResponse({status:403});
      if (this.permissionWritePending()) throw new HttpErrorResponse({status:409});
      if (!this.backend?.patchCompanyUserPermissions) throw new HttpErrorResponse({status:503});
      this.permissionWritePending.set(true);
      return defer(() => this.backend!.patchCompanyUserPermissions!(context.token, context.companyId,
        previous.userId, body, previous.etag)).pipe(map(value => {
        context.check();
        return parsePermissionPatchResponse(value, previous);
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && context.generation === this.generation) this.fail({status:'expired'});
        return throwError(() => error instanceof HttpErrorResponse ? error : new HttpErrorResponse({status:503}));
      }), finalize(() => this.permissionWritePending.set(false)));
    }).pipe(shareReplay({bufferSize:1, refCount:false}));
    // A component unsubscribe cannot undo an already submitted transaction.
    // Keep the bounded transport alive and the global duplicate guard until it settles.
  }

  loadCompanyUsers(page = 1): Observable<CompanyUsersPage> {
    return defer(() => {
      const company = this.accessCompany(), token = this.token, generation = this.generation;
      if (!this.localEnabled() || !this.backendReady() || !this.backend?.loadCompanyUsers) {
        return throwError(() => new HttpErrorResponse({ status: 503 }));
      }
      if (!this.authenticated() || !token || Date.now() >= this.expiresAt) {
        return throwError(() => new HttpErrorResponse({ status: 401 }));
      }
      if (!this.canViewCompanyUsers() || !company || !Number.isSafeInteger(page) || page <= 0) {
        return throwError(() => new HttpErrorResponse({ status: 403 }));
      }
      return this.backend.loadCompanyUsers(token, company.companyId, page).pipe(map(value => {
        if (generation !== this.generation || this.accessCompany()?.companyId !== company.companyId
          || !this.canViewCompanyUsers()) throw new HttpErrorResponse({ status: 403 });
        return parseCompanyUsers(value, company.companyId, page);
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) {
          this.fail({ status: 'expired' });
        }
        return throwError(() => error);
      }));
    });
  }
  invitation(operation: InvitationOperation, data?: Record<string, unknown>): Observable<Record<string, unknown>> {
    return defer(() => {
      const company = this.accessCompany(), token = this.token, generation = this.generation;
      if (!this.localEnabled() || !this.backendReady()) return throwError(() => new HttpErrorResponse({ status: 503 }));
      if (!this.authenticated() || !token || Date.now() >= this.expiresAt) {
        return throwError(() => new HttpErrorResponse({ status: 401 }));
      }
      if (!company || !this.canViewCompanyUsers()) return throwError(() => new HttpErrorResponse({ status: 403 }));
      if (!this.backend?.invitation) return throwError(() => new HttpErrorResponse({ status: 503 }));
      return this.backend.invitation(token, company.companyId, operation, data).pipe(map(value => {
        if (generation !== this.generation || this.accessCompany()?.companyId !== company.companyId
          || !this.canViewCompanyUsers()) throw new HttpErrorResponse({ status: 403 });
        const result = parseInvitationResponse(value, company.companyId, operation);
        if (operation === 'list' && result['page'] !== (data?.['page'] ?? 1)) throw new TypeError('Invalid invitation page');
        return result;
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({ status: 'expired' });
        return throwError(() => error);
      }));
    });
  }

  loadAccess(): Observable<ProfessionalAccess> {
    return defer(() => {
      const company = this.accessCompany(), profile = this.profile();
      const token = this.token, generation = this.generation;
      if (!this.localEnabled() || !this.backendReady() || !this.backend?.loadAccess) {
        return throwError(() => new HttpErrorResponse({ status: 503 }));
      }
      if (!this.authenticated() || Date.now() >= this.expiresAt || !profile || !token) {
        return throwError(() => new HttpErrorResponse({ status: 401 }));
      }
      if (!company) return throwError(() => new HttpErrorResponse({ status: 403 }));
      return this.backend.loadAccess(token, company.companyId).pipe(map(value => {
        if (generation !== this.generation || this.accessCompany()?.companyId !== company.companyId) {
          throw new HttpErrorResponse({ status: 403 });
        }
        return parseProfessionalAccess(value, profile.userId, company.companyId);
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) {
          this.fail({ status: 'expired' });
        }
        return throwError(() => error);
      }));
    });
  }
  canUpdateCompany(companyId: number): boolean {
    const company = this.activeCompany();
    return this.authenticated() && this.backendReady() && Date.now() < this.expiresAt
      && company?.companyId === companyId && company.permissions.includes('companies:update');
  }
  ingestionManagement(method:'GET'|'POST',path:string,body?:unknown):Observable<unknown> {
    return defer(()=>{
      const company=this.accessCompany(),token=this.token,generation=this.generation,context=this.companyGeneration;
      if(!this.authenticated()||!this.backendReady()||!token||Date.now()>=this.expiresAt) return throwError(()=>new HttpErrorResponse({status:401}));
      if(!company||!['companies:read','assets:read','measurements:read'].every(p=>company.permissions.some(v=>v===p))
        ||method==='POST'&&!['memberships:manage','permissions:manage'].every(p=>company.permissions.some(v=>v===p))) return throwError(()=>new HttpErrorResponse({status:403}));
      if(!this.backend?.ingestionManagement)return throwError(()=>new HttpErrorResponse({status:503}));
      return this.backend.ingestionManagement(token,company.companyId,method,path,body).pipe(map(value=>{
        if(generation!==this.generation||context!==this.companyGeneration||this.accessCompany()?.companyId!==company.companyId||Date.now()>=this.expiresAt)throw new HttpErrorResponse({status:403});
        return value;
      }),catchError(error=>{if(error instanceof HttpErrorResponse&&error.status===401&&generation===this.generation)this.fail({status:'expired'});
        const status=error instanceof HttpErrorResponse?error.status:503;
        const sameContext=generation===this.generation&&context===this.companyGeneration
          &&this.accessCompany()?.companyId===company.companyId&&Date.now()<this.expiresAt;
        return throwError(()=>new HttpErrorResponse({status,error:sameContext&&error instanceof HttpErrorResponse
          ?safeIngestionDetail(status,{detail:error.error}):undefined}));}));
    });
  }
  updateCompany(companyId: number, body: unknown): Observable<HttpResponse<unknown>> {
    return defer(() => {
      const token = this.token, generation = this.generation;
      if (!this.canUpdateCompany(companyId) || !token || !this.backend?.updateCompany) {
        return throwError(() => new HttpErrorResponse({ status: 403 }));
      }
      return this.backend.updateCompany(token, companyId, body).pipe(map(response => {
        if (generation !== this.generation || this.activeCompany()?.companyId !== companyId) {
          throw new HttpErrorResponse({ status: 403 });
        }
        return response;
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({ status: 'expired' });
        return throwError(() => error);
      }));
    });
  }
  readCompanyCatalogue(path: string): Observable<HttpResponse<unknown>> {
    return defer(() => {
      const companies = this.dashboardCompanies().filter(company => company.permissions.includes('companies:read'));
      if (companies.length <= 1) return this.readBusiness(path);
      const query = new URL(path, 'https://catalogue.invalid').searchParams;
      if ([...query.keys()].some(key => !['page', 'page_size', 'search'].includes(key) || query.getAll(key).length !== 1)) {
        return throwError(() => new HttpErrorResponse({ status: 403 }));
      }
      const page = Number(query.get('page') ?? 1), size = Number(query.get('page_size') ?? 20);
      if (!Number.isSafeInteger(page) || page < 1 || !Number.isSafeInteger(size) || size < 1 || size > 100) {
        return throwError(() => new HttpErrorResponse({ status: 422 }));
      }
      const token = this.token, generation = this.generation;
      if (!this.authenticated() || !this.backendReady() || !token || !this.backend?.readBusiness) {
        return throwError(() => new HttpErrorResponse({ status: 401 }));
      }
      const search = query.get('search');
      const params = new URLSearchParams({ page: '1', page_size: '1' });
      if (search !== null) params.set('search', search);
      // Each request is independently authorized by FastAPI for its membership.
      return forkJoin(companies.map(company => this.backend!.readBusiness!(token, company.companyId,
        '/api/v1/companies?' + params).pipe(map(response => {
          const body = response.body;
          if (!record(body) || !Array.isArray(body['items']) || body['items'].length > 1
            || body['items'].some(item => !record(item) || item['id'] !== company.companyId)) throw new TypeError('Invalid company catalogue');
          return { response, items: body['items'] };
        })))).pipe(map(results => {
          if (generation !== this.generation) throw new HttpErrorResponse({ status: 401 });
          const items = results.flatMap(result => result.items);
          return results[0].response.clone({ body: { items: items.slice((page - 1) * size, page * size),
            total: items.length, page, page_size: size, pages: Math.ceil(items.length / size) } });
        }), catchError(error => {
          if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({ status: 'expired' });
          return throwError(() => error);
        }));
    });
  }
  canAnalyzeP101(companyId: number): boolean {
    const company = this.activeCompany();
    return this.localEnabled() && this.authenticated() && this.backendReady() && Date.now() < this.expiresAt
      && company?.companyId === companyId
      && ['predictions:read', 'predictions:analyze', 'assets:read', 'measurements:read']
        .every(permission => company.permissions.some(p => p === permission));
  }

  canReadR102(companyId: number): boolean {
    const company = this.activeCompany();
    return this.authenticated() && this.backendReady() && company?.companyId === companyId
      && ['predictions:read','assets:read','measurements:read'].every(p=>company.permissions.some(v=>v===p));
  }
  canRecordR102(companyId: number): boolean {
    return this.canReadR102(companyId) && this.canAnalyzeP101(companyId)
      && !!this.activeCompany()?.permissions.some(p=>p==='maintenance:write');
  }
  r102History(companyId: number, equipmentId: number, operation: R102Operation) {
    return defer(()=>{
      const token=this.token, generation=this.generation, companyGeneration=this.companyGeneration;
      const allowed=()=>operation.kind==='record' ? this.canRecordR102(companyId) : this.canReadR102(companyId);
      if (!allowed() || !token || Date.now()>=this.expiresAt) return throwError(()=>new HttpErrorResponse({status:403}));
      if (!this.backend?.r102History) return throwError(()=>new HttpErrorResponse({status:503}));
      return this.backend.r102History(token,companyId,equipmentId,operation).pipe(map(value=>{
        if (generation!==this.generation || companyGeneration!==this.companyGeneration || !allowed()) throw new HttpErrorResponse({status:403});
        if (operation.kind==='record') {
          const result=parseR102Result(value,companyId,equipmentId);
          if (result.record.snapshot.recommendation?.evidence['business_sha256']!==operation.body.expected_business_sha256
            || result.record.sensor_id!==operation.body.analysis.sensor_id
            || result.record.target_measurement_id!==operation.body.analysis.target_measurement_id) throw new TypeError('Confirmation R102 incohérente.');
          return result;
        }
        if (operation.kind==='detail') {
          const result=parseR102Record(value,companyId,equipmentId);
          if (result.id!==operation.id) throw new TypeError('Détail R102 incohérent.');
          return result;
        }
        return parseR102Page(value,companyId,equipmentId,operation.page);
      }),catchError(error=>{
        if (error instanceof HttpErrorResponse && error.status===401 && generation===this.generation) this.fail({status:'expired'});
        return throwError(()=>error);
      }));
    });
  }

  canTakeR102(companyId: number): boolean {
    return this.canReadR102(companyId) && !!this.activeCompany()?.permissions.some(p=>p==='maintenance:write');
  }
  canReadMaintenance(company:number):boolean {
    return this.authenticated()&&this.backendReady()&&this.activeCompany()?.companyId===company&&!!this.activeCompany()?.permissions.includes('assets:read');
  }
  canAssignMaintenance(company:number):boolean {
    return this.canReadMaintenance(company)&&!!this.activeCompany()?.permissions.includes('maintenance:assign');
  }
  canExecuteMaintenance(company:number):boolean {
    return this.canReadMaintenance(company)&&!!this.activeCompany()?.permissions.includes('maintenance:write');
  }
  canReadEffectiveness(company:number):boolean {
    return this.canReadMaintenance(company) && (['measurements:read','predictions:read'] as const).every(p=>this.activeCompany()?.permissions.includes(p));
  }
  canEvaluateEffectiveness(company:number):boolean {
    return this.canReadEffectiveness(company) && this.canExecuteMaintenance(company) && !!this.activeCompany()?.permissions.includes('predictions:analyze');
  }
  maintenanceEffectiveness(company:number,mid:number,operation:EffectivenessOperation):Observable<EffectivenessView|EffectivenessPage> {
    return defer(()=>{
      const token=this.token,generation=this.generation,companyGeneration=this.companyGeneration;
      const allowed=()=>operation.kind==='evaluate'?this.canEvaluateEffectiveness(company):this.canReadEffectiveness(company);
      if(!allowed()||!token||Date.now()>=this.expiresAt)throw new HttpErrorResponse({status:403});
      if(!this.backend?.maintenanceEffectiveness)throw new HttpErrorResponse({status:503});
      if(operation.kind==='evaluate')validateEffectivenessCommand(operation.body);
      return this.backend.maintenanceEffectiveness(token,company,mid,operation).pipe(map(value=>{
        if(generation!==this.generation||companyGeneration!==this.companyGeneration||!allowed()||Date.now()>=this.expiresAt)throw new HttpErrorResponse({status:403});
        if(operation.kind==='history')return parseEffectivenessPage(value,company,mid,operation.page);
        const result=parseEffectiveness(value,company,mid);
        if(operation.kind==='detail'&&result.id!==operation.id)throw new TypeError('Évaluation incorrecte');
        if(operation.kind==='evaluate'&&(result.actor_user_id!==this.profile()?.userId||result.evidence.intervention.execution_version!==operation.body.expected_version))throw new TypeError('Évaluation non confirmée');
        if(operation.kind==='evaluate'&&(['before','after'] as const).some(side=>{
          const period=result.evidence.periods[side];
          return Date.parse(period.end_at)-Date.parse(period.start_at)!==operation.body[side==='before'?'before_hours':'after_hours']*3600000;
        }))throw new TypeError('Fenêtres non confirmées');
        return result;
      }),catchError(error=>{if(error instanceof HttpErrorResponse&&error.status===401&&generation===this.generation)this.fail({status:'expired'});return throwError(()=>error);}));
    });
  }
  maintenanceExecution(company:number,mid:number,operation:ExecutionOperation):Observable<ExecutionView|AssigneePage> {
    return defer(()=>{
      const token=this.token,generation=this.generation,companyGeneration=this.companyGeneration;
      const allowed=()=>operation.kind==='read'?this.canReadMaintenance(company):operation.kind==='assignees'||operation.body.action==='ASSIGN'?this.canAssignMaintenance(company):this.canExecuteMaintenance(company);
      if(!allowed()||!token||Date.now()>=this.expiresAt)throw new HttpErrorResponse({status:403});
      if(!this.backend?.maintenanceExecution)throw new HttpErrorResponse({status:503});
      if(operation.kind==='write')validateExecutionCommand(operation.body);
      if(operation.kind==='assignees'&&(!Number.isInteger(operation.page)||operation.page<1||operation.page>1000000))throw new TypeError('Page invalide');
      return this.backend.maintenanceExecution(token,company,mid,operation).pipe(map(value=>{
        if(generation!==this.generation||companyGeneration!==this.companyGeneration||!allowed())throw new HttpErrorResponse({status:403});
        if(operation.kind==='assignees')return parseAssignees(value,company,mid,operation.page);
        const view=parseExecution(value,company,mid);
        if(operation.kind==='write'){
          const last=view.events.at(-1),body=operation.body;
          if(body.action==='ASSIGN'){const a=view.assignments?.at(-1);if(!a||a.version!==body.expected_version+1||a.actor_user_id!==this.profile()?.userId||a.assignee_user_id!==body.assignee_user_id)throw new TypeError('Affectation non confirmée');}
          else if(!last||view.version!==body.expected_version+1||last.actor_user_id!==this.profile()?.userId||last.action!==body.action)throw new TypeError('Transition non confirmée');
          if(body.action==='START'&&view.assignee_user_id!==body.assignee_user_id)throw new TypeError('Affectation non confirmée');
          if(body.action==='COMPLETE'&&(!last||['completion_report','action_taken','outcome','downtime_minutes','cost'].some(k=>last.payload[k]!==Reflect.get(body,k))))throw new TypeError('Clôture non confirmée');
        }
        return view;
      }),catchError(error=>{if(error instanceof HttpErrorResponse&&error.status===401&&generation===this.generation)this.fail({status:'expired'});return throwError(()=>error);}));
    });
  }

  r102Intervention(companyId:number,equipmentId:number,recordId:number,operation:InterventionOperation):Observable<InterventionView> {
    return defer(()=>{
      const token=this.token,generation=this.generation,companyGeneration=this.companyGeneration;
      const allowed=()=>operation.kind==='read'?this.canReadR102(companyId):this.canTakeR102(companyId);
      if(!allowed()||!token||Date.now()>=this.expiresAt)throw new HttpErrorResponse({status:403});
      if(!this.backend?.r102Intervention)throw new HttpErrorResponse({status:503});
      if(operation.kind==='create')validateInterventionCommand(operation.body);
      return this.backend.r102Intervention(token,companyId,equipmentId,recordId,operation).pipe(map(value=>{
        if(generation!==this.generation||companyGeneration!==this.companyGeneration||!allowed())throw new HttpErrorResponse({status:403});
        const result=parseIntervention(value,companyId,equipmentId,recordId);
        const link=result.intervention;
        if(operation.kind==='create'&&(link===null||result.tracking_version!==operation.body.expected_tracking_version
          ||link.created_by_user_id!==this.profile()?.userId||link.status!=='planned'
          ||link.title!==operation.body.title||link.maintenance_type!==operation.body.maintenance_type
          ||link.priority!==operation.body.priority
          ||(link.planned_at===null)!==(operation.body.planned_at===null)
          ||link.planned_at!==null&&operation.body.planned_at!==null&&measurementInstant(link.planned_at)!==measurementInstant(operation.body.planned_at)))throw new TypeError('Création non confirmée');
        return result;
      }),catchError(error=>{if(error instanceof HttpErrorResponse&&error.status===401&&generation===this.generation)this.fail({status:'expired'});return throwError(()=>error);}));
    });
  }

  r102Tracking(companyId: number, equipmentId: number, recordId: number, operation: TrackingOperation): Observable<R102Tracking> {
    return defer(()=>{
      const token=this.token, generation=this.generation, companyGeneration=this.companyGeneration;
      const allowed=()=>operation.kind==='read'?this.canReadR102(companyId):this.canTakeR102(companyId);
      if (!allowed() || !token || Date.now()>=this.expiresAt) return throwError(()=>new HttpErrorResponse({status:403}));
      if (!this.backend?.r102Tracking) return throwError(()=>new HttpErrorResponse({status:503}));
      return this.backend.r102Tracking(token,companyId,equipmentId,recordId,operation).pipe(map(value=>{
        if (generation!==this.generation || companyGeneration!==this.companyGeneration || !allowed()) throw new HttpErrorResponse({status:403});
        const result=parseTracking(value,companyId,equipmentId,recordId);
        if (operation.kind!=='read') {
          const sent=trackingCommand(operation),last=result.events.at(-1);
          if (result.version!==operation.expectedVersion+1 || last?.action!==sent.action
            || last.actor_user_id!==this.profile()?.userId
            || (last.comment??null)!==('comment' in sent?sent.comment:null)) throw new TypeError('Modification du suivi non confirmée.');
        }
        return result;
      }),catchError(error=>{
        if (error instanceof HttpErrorResponse && error.status===401 && generation===this.generation) this.fail({status:'expired'});
        return throwError(()=>error);
      }));
    });
  }

  analyzeP101(equipmentId: number, body: P101AnalysisRequest): Observable<P101AnalysisResponse> {
    return defer(() => {
      validateP101Request(equipmentId, body);
      const token = this.token, generation = this.generation, companyGeneration = this.companyGeneration;
      if (!this.authenticated() || !token || Date.now() >= this.expiresAt) return throwError(() => new HttpErrorResponse({ status: 401 }));
      if (!this.canAnalyzeP101(body.company_id)) return throwError(() => new HttpErrorResponse({ status: 403 }));
      if (!this.backend?.analyzeP101) return throwError(() => new HttpErrorResponse({ status: 503 }));
      const companyId = body.company_id, targetId = body.target_measurement_id;
      return this.backend.analyzeP101(token, equipmentId, body).pipe(map(value => {
        if (generation !== this.generation || companyGeneration !== this.companyGeneration || !this.canAnalyzeP101(companyId)) throw new HttpErrorResponse({ status: 403 });
        return parseP101Response(value, equipmentId, targetId);
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({ status: 'expired' });
        return throwError(() => error);
      }));
    });
  }

  acknowledgeAlert(companyId: number, alertId: number): Observable<unknown> {
    return defer(() => {
      const token = this.token, generation = this.generation, companyGeneration = this.companyGeneration;
      const allowed = () => this.canReadR102(companyId) && !!this.activeCompany()?.permissions.includes('maintenance:write');
      if (!token || Date.now() >= this.expiresAt || !allowed()) return throwError(() => new HttpErrorResponse({ status: 403 }));
      if (!this.backend?.acknowledgeAlert) return throwError(() => new HttpErrorResponse({ status: 503 }));
      return this.backend.acknowledgeAlert(token, companyId, alertId).pipe(map(value => {
        if (generation !== this.generation || companyGeneration !== this.companyGeneration || !allowed()) throw new HttpErrorResponse({ status: 403 });
        return value;
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({ status: 'expired' });
        return throwError(() => error);
      }));
    });
  }

  writeSensor(method: 'POST' | 'PATCH', path: string, body: unknown, version?: string): Observable<HttpResponse<unknown>> {
    return defer(() => {
      const company = this.activeCompany(), token = this.token;
      const generation = this.generation, context = this.companyGeneration;
      if (!this.localEnabled() || !this.authenticated() || !this.backendReady() || !company || !token
        || Date.now() >= this.expiresAt || !company.permissions.includes('assets:read') || !this.backend?.writeSensor) {
        return throwError(() => new HttpErrorResponse({ status: 403 }));
      }
      return this.backend.writeSensor(token, company.companyId, method, path, body, version).pipe(map(response => {
        if (generation !== this.generation || context !== this.companyGeneration
          || this.activeCompany()?.companyId !== company.companyId || Date.now() >= this.expiresAt) {
          throw new HttpErrorResponse({ status: 503 }); // A dispatched write may already have committed.
        }
        return response;
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({status:'expired'});
        return throwError(() => error);
      }));
    });
  }

  readBusiness(path: string): Observable<HttpResponse<unknown>> {
    return defer(() => {
      const company = this.activeCompany();
      const token = this.token;
      const generation = this.generation;
      const companyGeneration = this.companyGeneration;
      if (!this.authenticated() || !this.backendReady() || !company || !token || !this.backend?.readBusiness) {
        return throwError(() => new HttpErrorResponse({ status: 401 }));
      }
      return this.backend.readBusiness(token, company.companyId, path).pipe(map(response => {
        if (generation !== this.generation || companyGeneration !== this.companyGeneration || this.activeCompany()?.companyId !== company.companyId) throw new HttpErrorResponse({ status: 403 });
        return response;
      }), catchError(error => {
        if (error instanceof HttpErrorResponse && error.status === 401 && generation === this.generation) this.fail({ status: 'expired' });
        return throwError(() => error);
      }));
    });
  }
  private readonly canAuthenticate = computed(() => this.backendReady() && !this.busy() && !this.authenticated()
    && !['initial', 'unavailable'].includes(this.state().status));
  readonly canStart = computed(() => this.canAuthenticate() && (this.backend?.googleReady?.() ?? true));
  readonly localEnabled = computed(() => this.backend?.localEnabled?.() === true);
  readonly canStartLocal = computed(() => this.localEnabled() && this.canAuthenticate()
    && (this.backend?.localReady?.() ?? false) && !!this.backend?.loginLocal);
  readonly message = computed(() => {
    const state = this.state();
    switch (state.status) {
      case 'initial': return 'Préparation de la connexion professionnelle…';
      case 'unavailable': return state.reason === 'preparation' ? PROFESSIONAL_CONNECTION_PREPARATION.message : 'Le service d’authentification est indisponible. Réessayez plus tard.';
      case 'connecting': return this.loginMethod() === 'local' ? 'Vérification de vos identifiants…'
        : 'Terminez la connexion Google dans la fenêtre ouverte.';
      case 'loading-profile': return 'Vérification de votre session et de vos entreprises autorisées…';
      case 'authenticated': return this.dashboardEnabled() ? 'Votre session professionnelle est ouverte.' : 'Votre session professionnelle est ouverte. Les espaces métier restent fermés.';
      case 'denied': return 'Authentification refusée. Votre compte ou vos autorisations ne permettent pas cet accès.';
      case 'expired': return 'Votre session a expiré. Connectez-vous à nouveau.';
      case 'signing-out': return 'Déconnexion en cours…';
      case 'anonymous': return state.reason === 'cancelled' ? 'Connexion annulée.' : state.reason === 'signed-out' ? 'Vous êtes déconnecté.' : 'Connectez-vous avec votre compte professionnel.';
      case 'error': {
        const messages = {
          'login-limited': 'Trop de tentatives. Réessayez dans 15 minutes.',
          network: 'La connexion au service a échoué. Vérifiez votre réseau.',
          'invalid-response': 'La session n’a pas pu être vérifiée. Aucun accès n’a été ouvert.',
          'popup-blocked': 'La fenêtre de connexion a été bloquée. Autorisez les fenêtres de connexion puis réessayez.',
          timeout: 'La connexion a pris trop de temps. Vous pouvez réessayer.',
          'logout-unconfirmed': 'La session locale a été effacée, mais la déconnexion serveur n’a pas pu être confirmée.',
        };
        return messages[state.reason];
      }
    }
  });

  constructor() {
    let previousReady: boolean | null = null;
    effect(() => {
      const ready = this.backendReady();
      const availability = this.backend?.availability?.();
      const previous = previousReady;
      previousReady = ready;
      const current = untracked(this.state);
      if (!ready && this.initialized) {
        this.clear();
        this.current.set(availability === 'unavailable' && current.status === 'error'
          && (current.reason === 'logout-unconfirmed' || current.reason === 'network') ? current
          : { status: 'unavailable', reason: availability === 'unavailable' ? 'service' : 'preparation' });
      } else if (ready && this.initialized && (previous === false
        || (current.status === 'unavailable' && current.reason === 'preparation'))) {
        this.clear();
        this.current.set({ status: 'anonymous', reason: 'initial' });
      }
    });
    inject(DestroyRef).onDestroy(() => this.clear());
  }

  initialize(): void {
    if (this.initialized) return;
    this.initialized = true;
    // Interactive initialization does not read browser storage. Bootstrap restores through the qualified backend.
    this.current.set(this.backendReady() ? { status: 'anonymous', reason: 'initial' }
      : { status: 'unavailable', reason: this.backend?.availability?.() === 'unavailable' ? 'service' : 'preparation' });
  }

  bootstrapSession(): Observable<void> {
    if (!this.localEnabled()) return of(undefined);
    return toObservable(this.startupStatus, { injector: this.injector }).pipe(
      filter(status => status !== 'checking'), take(1), timeout(12_000),
      switchMap(() => {
        this.initialize();
        if (!this.backendReady() || !this.backend?.restoreLocalSession) return of(undefined);
        this.current.set({ status: 'loading-profile' });
        return this.backend.restoreLocalSession().pipe(take(1), throwIfEmpty(),
          tap(value => this.acceptLocalSession(value, true)),
          switchMap(() => toObservable(this.state, { injector: this.injector }).pipe(
            filter(state => !['initial', 'connecting', 'loading-profile'].includes(state.status)),
            take(1), map(() => undefined),
          )));
      }),
      timeout({ first: 15_000 }),
      catchError(error => {
        this.fail(error instanceof HttpErrorResponse && error.status === 401
          ? { status: 'anonymous', reason: 'initial' }
          : error instanceof HttpErrorResponse && error.status === 403
          ? { status: 'denied' } : { status: 'unavailable', reason: 'service' });
        return of(undefined);
      }),
    );
  }

  private acceptLocalSession(value: unknown, restored = false): void {
    if (!record(value) || !keys(value, ['token_type', 'session_token', 'absolute_expires_at', ...(restored ? ['profile'] : [])])
      || value['token_type'] !== 'Bearer' || !isApplicationSessionToken(value['session_token'])
      || (restored && !record(value['profile']))
      || typeof value['absolute_expires_at'] !== 'string' || !/^\d{4}-\d{2}-\d{2}T.+(?:Z|\+00:00)$/.test(value['absolute_expires_at'])) {
      this.fail({ status: 'error', reason: 'invalid-response' }); return;
    }
    this.acceptSession(value['session_token'], value['absolute_expires_at'], restored ? value['profile'] : undefined);
  }

  login(): void {
    this.initialize();
    if (!this.canStart() || !this.browser) return;
    this.clear();
    this.loginMethod.set('google');
    this.current.set({ status: 'connecting' });
    try {
      // Synchronous within the user's click; never fetch the redirect with HTTP.
      this.popup = this.browser.open(GOOGLE_OIDC_START_PATH, '_blank', 'popup,width=520,height=700');
    } catch { this.popup = null; }
    if (!this.popup) { this.fail({ status: 'error', reason: 'popup-blocked' }); return; }
    this.messageListener = event => this.receive(event);
    this.browser.addEventListener('message', this.messageListener);
    this.poll = this.browser.setInterval(() => {
      if (this.popup?.closed) this.cancelLogin();
    }, 300);
    this.loginDeadline = this.browser.setTimeout(() => this.fail({ status: 'error', reason: 'timeout' }), 120_000);
  }

  loginLocal(email: string, password: string): void {
    this.initialize();
    if (!this.canStartLocal()) return;
    this.clear();
    this.loginMethod.set('local');
    this.current.set({ status: 'connecting' });
    const generation = this.generation;
    const pending = new Subscription();
    this.pending = pending;
    pending.add(defer(() => this.backend!.loginLocal!(email, password)).pipe(take(1), throwIfEmpty(), timeout(10_000)).subscribe({
      next: value => {
        if (generation !== this.generation) return;
        this.acceptLocalSession(value);
      },
      error: error => {
        if (generation !== this.generation) return;
        this.fail(error instanceof HttpErrorResponse && error.status === 429
          ? { status: 'error', reason: 'login-limited' }
          : error instanceof HttpErrorResponse && [401, 403].includes(error.status)
          ? { status: 'denied' } : { status: 'error', reason: 'network' });
      },
    }));
  }

  cancelLogin(): void {
    if (!['connecting', 'loading-profile'].includes(this.state().status)) return;
    this.fail({ status: 'anonymous', reason: 'cancelled' });
  }

  refreshProfile(): void {
    if (!this.authenticated() || !this.token || !this.backendReady()) return;
    this.fetchProfile(true);
  }

  loadDashboard(companyId: number, start: string, end: string): Observable<DashboardRead> {
    return defer(() => {
      if (!this.backendReady() || !this.authenticated() || Date.now() >= this.expiresAt || !this.token
        || !this.dashboardCompanies().some(company => company.companyId === companyId) || !this.backend?.loadDashboard) {
        return throwError(() => new HttpErrorResponse({ status: 403 }));
      }
      return this.backend.loadDashboard(this.token, companyId, start, end).pipe(catchError(error => {
        if (error instanceof HttpErrorResponse && [401, 403].includes(error.status)) {
          this.fail(error.status === 401 ? { status: 'expired' } : { status: 'denied' });
        }
        return throwError(() => error);
      }));
    });
  }

  logout(): void {
    if (!this.authenticated() || !this.token || !this.backend) return;
    const bearer = this.token;
    this.clear(); // Profile and bearer vanish before the network operation.
    this.current.set({ status: 'signing-out' });
    const generation = this.generation;
    const request = new Subscription();
    this.pending = request;
    request.add(defer(() => this.backend!.revokeSession(bearer)).pipe(take(1), throwIfEmpty(), timeout(10_000)).subscribe({
      next: () => {
        if (generation === this.generation) this.fail({ status: 'anonymous', reason: 'signed-out' });
      },
      error: error => {
        if (generation !== this.generation) return;
        this.fail(error instanceof HttpErrorResponse && error.status === 401
          ? { status: 'anonymous', reason: 'signed-out' } : { status: 'error', reason: 'logout-unconfirmed' });
      },
    }));
  }

  /** Clears browser-held state only; never claims server-side revocation. */
  reset(): void {
    this.clear();
    this.current.set(this.backendReady() ? { status: 'anonymous', reason: 'initial' }
      : { status: 'unavailable', reason: this.backend?.availability?.() === 'unavailable' ? 'service' : 'preparation' });
  }

  private receive(event: MessageEvent<unknown>): void {
    if (this.state().status !== 'connecting' || !this.popup || !this.browser || !this.backendReady()
      || event.origin !== this.browser.location.origin || event.source !== this.popup || event.ports.length !== 0) return;
    const data = event.data;
    if (!record(data) || data['kind'] !== B2B_BROWSER_BRIDGE) return;
    if (keys(data, ['kind', 'error'])) {
      if (data['error'] === 'denied') this.fail({ status: 'denied' });
      else if (data['error'] === 'cancelled') this.cancelLogin();
      else if (data['error'] === 'unavailable') this.fail({ status: 'unavailable', reason: 'service' });
      return;
    }
    if (!keys(data, ['kind', 'token_type', 'session_token', 'absolute_expires_at']) || data['token_type'] !== 'Bearer'
      || !isApplicationSessionToken(data['session_token'])
      || typeof data['absolute_expires_at'] !== 'string' || !/^\d{4}-\d{2}-\d{2}T.+(?:Z|\+00:00)$/.test(data['absolute_expires_at'])) return;
    if (!Number.isFinite(Date.parse(data['absolute_expires_at']))) return;
    this.acceptSession(data['session_token'], data['absolute_expires_at']);
  }

  private acceptSession(token: string, absoluteExpiresAt: string, restoredProfile?: unknown): void {
    const expires = Date.parse(absoluteExpiresAt);
    if (!Number.isFinite(expires)) { this.fail({ status: 'error', reason: 'invalid-response' }); return; }
    if (expires <= Date.now()) { this.fail({ status: 'expired' }); return; }
    this.closePopup(); // One callback per attempt; duplicates cannot replace it.
    this.token = token;
    this.expiresAt = expires;
    this.armExpiry();
    if (restoredProfile !== undefined) {
      try {
        this.current.set({ status: 'authenticated', profile: parseProfessionalProfile(restoredProfile), expiresAt: new Date(expires).toISOString() });
      } catch { this.fail({ status: 'error', reason: 'invalid-response' }); }
    } else {
      this.fetchProfile(false);
    }
  }

  private fetchProfile(wasAuthenticated: boolean): void {
    const bearer = this.token;
    if (!bearer || !this.backend || !this.backendReady()) return;
    const generation = ++this.generation;
    this.pending?.unsubscribe();
    const request = new Subscription();
    this.pending = request;
    this.current.set({ status: 'loading-profile' });
    request.add(defer(() => this.backend!.loadProfile(bearer)).pipe(take(1), throwIfEmpty(), timeout(10_000)).subscribe({
      next: value => {
        if (generation !== this.generation) return;
        if (Date.now() >= this.expiresAt) { this.fail({ status: 'expired' }); return; }
        try {
          this.current.set({ status: 'authenticated', profile: parseProfessionalProfile(value), expiresAt: new Date(this.expiresAt).toISOString() });
        } catch { this.fail({ status: 'error', reason: 'invalid-response' }); }
      },
      error: error => {
        if (generation !== this.generation) return;
        if (error instanceof HttpErrorResponse) {
          if (error.status === 401) { this.fail(wasAuthenticated ? { status: 'expired' } : { status: 'denied' }); return; }
          if (error.status === 403) { this.fail({ status: 'denied' }); return; }
          if (error.status === 503) { this.fail({ status: 'unavailable', reason: 'service' }); return; }
          if (error.status === 0) { this.fail({ status: 'error', reason: 'network' }); return; }
        }
        this.fail({ status: 'unavailable', reason: 'service' });
      },
    }));
  }

  private armExpiry(): void {
    if (!this.browser) return;
    this.expiryTimer = this.browser.setTimeout(() => {
      if (Date.now() >= this.expiresAt) this.fail({ status: 'expired' });
      else this.armExpiry();
    }, Math.min(this.expiresAt - Date.now(), 2_147_483_647));
  }

  private fail(state: ProfessionalAuthState): void { this.clear(); this.current.set(state); }

  private closePopup(): void {
    if (this.browser && this.messageListener) this.browser.removeEventListener('message', this.messageListener);
    this.messageListener = null;
    if (this.poll !== null) this.browser?.clearInterval(this.poll);
    if (this.loginDeadline !== null) this.browser?.clearTimeout(this.loginDeadline);
    this.poll = this.loginDeadline = null;
    try { this.popup?.close(); } catch { /* Local cleanup cannot revoke a server session. */ }
    this.popup = null;
  }

  private clear(): void {
    ++this.generation;
    this.pending?.unsubscribe();
    this.pending = null;
    this.closePopup();
    if (this.expiryTimer !== null) this.browser?.clearTimeout(this.expiryTimer);
    this.expiryTimer = null;
    this.selectedCompany.set(null);
    this.token = null;
    this.expiresAt = 0;
  }
}
