import { WORKSPACE_SESSION_CONTEXT } from '../auth/workspace-session-context';
import { SidebarComponent } from '../../layout/sidebar/sidebar.component';
import { HeaderComponent } from '../../layout/header/header.component';
import { NbSidebarService, NbThemeModule } from '@nebular/theme';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { HttpClient, HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { provideRouter, Router, UrlTree } from '@angular/router';
import { of, throwError, Subject, firstValueFrom, isObservable } from 'rxjs';
import { vi } from 'vitest';
import { PlatformAuthService } from './platform-auth.service';
import { PlatformAdminComponent } from './platform-admin.component';
import { PlatformLoginComponent } from './platform-login.component';
import { platformGuard } from './platform.guard';
import {
  profile,
  access,
  receipt,
  companies,
  delta,
  PlatformAccess,
  PlatformReceipt,
} from './platform.model';
import {
  PROFESSIONAL_AUTH_HTTP,
  PROFESSIONAL_AUTH_CONFIGURATION,
} from '../auth/fastapi-professional-auth.service';
import {
  PROFESSIONAL_AUTH_WINDOW,
  B2B_BROWSER_BRIDGE,
  GOOGLE_OIDC_CALLBACK_PATH,
} from '../auth/professional-auth.model';
import { ISOLATED_AUTH_DEPLOYMENT } from '../auth/isolated-auth-configuration';
const ORIGIN = 'https://127.0.0.1:4443',
  ROOT = ORIGIN + '/api/v1/platform/';
const HEADERS = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
function identity() {
  return {
    userId: 71,
    capabilities: ['directory:read', 'admins:read', 'permissions:read', 'permissions:write'],
    companyIds: [2],
    policyVersion: 'platform-administration-v1',
    reauthenticateAt: new Date(Date.now() + 600000).toISOString(),
  };
}
function detail(): PlatformAccess {
  return {
    companyId: 2,
    userId: 1,
    membershipId: 3,
    role: 'company_admin',
    accountState: 'active',
    membershipState: 'active',
    assignedPermissions: ['assets:read', 'permissions:manage'],
    effectivePermissions: ['assets:read', 'permissions:manage'],
    addablePermissions: ['maintenance:write'],
    removablePermissions: ['assets:read'],
    version: 8,
    etag: '"permissions-v1-3-8"',
    policyVersion: 'platform-administration-v1',
  };
}
const change = { add: ['maintenance:write'], remove: [], reason: 'Autorisation approuvée' };
function committed(): PlatformReceipt {
  const old = detail();
  return {
    changed: true,
    previousVersion: 8,
    access: {
      ...old,
      version: 9,
      etag: '"permissions-v1-3-9"',
      assignedPermissions: [...old.assignedPermissions, 'maintenance:write'],
      effectivePermissions: [...old.effectivePermissions, 'maintenance:write'],
    },
    auditEventId: 'abcdef12-1234-1234-1234-123456789abc',
    revokedSessions: 2,
  };
}
describe('ADMIN-01 strict contracts', () => {
  it('accepts scoped metadata and audited committed changes', () => {
    expect(profile(identity()).userId).toBe(71);
    expect(access(detail(), 2, 1).version).toBe(8);
    expect(receipt(committed(), detail(), change).revokedSessions).toBe(2);
  });
  it('rejects foreign company and implicit capabilities', () => {
    expect(() =>
      companies({ items: [{ id: 7, name: 'Other', code: 'X' }], page: 1, hasMore: false }, 1, [2]),
    ).toThrow();
    expect(() => profile({ ...identity(), capabilities: ['*'] })).toThrow();
    expect(() => access(detail(), 3, 1)).toThrow();
  });
  it('rejects protected deltas and misleading success', () => {
    expect(() => delta({ ...change, add: ['permissions:manage'] }, detail())).toThrow();
    expect(() => receipt({ ...committed(), auditEventId: null }, detail(), change)).toThrow();
    expect(() => receipt({ ...committed(), access: detail() }, detail(), change)).toThrow();
  });
  it('rejects inactive effective grants and malformed version', () => {
    expect(() => access({ ...detail(), accountState: 'suspended' }, 2, 1)).toThrow();
    expect(() => access({ ...detail(), etag: 'W/"permissions-v1-3-8"' }, 2, 1)).toThrow();
  });
});
describe('ADMIN-01 real HTTP adapter with isolated backend doubles', () => {
  let service: PlatformAuthService, http: HttpTestingController;
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: PROFESSIONAL_AUTH_HTTP, useExisting: HttpClient },
        {
          provide: PROFESSIONAL_AUTH_CONFIGURATION,
          useValue: { origin: ORIGIN, bridgeVersion: B2B_BROWSER_BRIDGE },
        },
        { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin: ORIGIN } } },
        {
          provide: ISOLATED_AUTH_DEPLOYMENT,
          useValue: {
            profile: 'local-auth',
            origin: ORIGIN,
            callbackUrl: ORIGIN + GOOGLE_OIDC_CALLBACK_PATH,
          },
        },
      ],
    });
    service = TestBed.inject(PlatformAuthService);
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => {
    service.clear();
    http.verify();
  });
  function login() {
    service.initialize();
    http
      .expectOne(ROOT + 'readiness')
      .flush({ profile: 'platform-admin', status: 'ready' }, { headers: HEADERS });
    service.login('platform@example.invalid', 'synthetic-password-only').subscribe();
    const req = http.expectOne(ROOT + 'auth/login');
    expect(req.request.headers.has('Authorization')).toBe(false);
    expect(req.request.credentials).toBe('omit');
    req.flush(
      {
        token_type: 'Bearer',
        session_token: 'A'.repeat(43),
        absolute_expires_at: new Date(Date.now() + 3600000).toISOString(),
      },
      { headers: HEADERS },
    );
    http.expectOne(ROOT + 'profile').flush(identity(), { headers: HEADERS });
  }
  it('uses a distinct memory-only administrative session', () => {
    login();
    expect(service.authenticated()).toBe(true);
    service.listCompanies().subscribe();
    const r = http.expectOne(ROOT + 'companies?page=1');
    expect(r.request.headers.get('Authorization')).toBe('Bearer ' + 'A'.repeat(43));
    expect(r.request.headers.has('X-Company-ID')).toBe(false);
    r.flush({ items: [], page: 1, hasMore: false }, { headers: HEADERS });
  });
  it('requires matching scope, immutable precondition and real receipt', () => {
    login();
    let result: PlatformReceipt | undefined;
    service.patch(detail(), change).subscribe((v) => (result = v));
    const r = http.expectOne(ROOT + 'companies/2/administrators/1/permissions');
    expect(r.request.method).toBe('PATCH');
    expect(r.request.headers.get('If-Match')).toBe(detail().etag);
    expect(result).toBeUndefined();
    r.flush(committed(), { headers: HEADERS });
    expect(result?.changed).toBe(true);
  });
  it('refuses foreign scope and self modification before HTTP', () => {
    login();
    let errors = 0;
    service.permissions(3, 1).subscribe({ error: () => errors++ });
    service.patch({ ...detail(), userId: 71 }, change).subscribe({ error: () => errors++ });
    expect(errors).toBe(2);
    http.expectNone((r) => r.url.includes('permissions'));
  });
  it('clears the authority on stale authentication and never confirms a stale write', () => {
    login();
    let error = 0;
    service.patch(detail(), change).subscribe({ error: (e) => (error = e.status) });
    http
      .expectOne(ROOT + 'companies/2/administrators/1/permissions')
      .flush(
        { detail: 'PLATFORM_REAUTHENTICATION_REQUIRED' },
        { status: 428, statusText: 'Precondition Required', headers: HEADERS },
      );
    expect(error).toBe(428);
    expect(service.authenticated()).toBe(false);
  });
  it('rejects a response arriving after local logout', () => {
    login();
    let rejected = false;
    service.permissions(2, 1).subscribe({ error: () => (rejected = true) });
    const r = http.expectOne(ROOT + 'companies/2/administrators/1/permissions');
    service.clear();
    r.flush(detail(), { headers: HEADERS });
    expect(rejected).toBe(true);
  });
  it('drops local authority immediately on logout without clearing a newer login', () => {
    login();
    service.logout();
    const logout = http.expectOne(ROOT + 'auth/logout');
    expect(service.authenticated()).toBe(false);
    login();
    logout.flush(
      { detail: 'old session' },
      { status: 401, statusText: 'Unauthorized', headers: HEADERS },
    );
    expect(service.authenticated()).toBe(true);
  });
  it.each([204, 503])('shows the exact logout outcome after server response %s', (status) => {
    login();
    service.logout();
    http.expectOne(ROOT + 'auth/logout').flush(null, {
      status,
      statusText: status === 204 ? 'No Content' : 'Unavailable',
      headers: HEADERS,
    });
    expect(service.message()).toBe(
      status === 204 ? 'Session administrative fermée.' : 'Déconnexion serveur non confirmée.',
    );
    expect(service.authenticated()).toBe(false);
  });
  it.each([0, 403, 503])(
    'blocks guarded navigation on profile failure %s without expiring the session',
    (status) => {
      login();
      let allowed: unknown;
      const result = TestBed.runInInjectionContext(() => platformGuard({} as never, {} as never));
      if (!isObservable(result)) throw new Error('Expected a fresh profile check');
      result.subscribe((value) => (allowed = value));
      const request = http.expectOne(ROOT + 'profile');
      if (status === 0) request.error(new ProgressEvent('error'));
      else
        request.flush(
          { detail: 'Refused or unavailable' },
          { status, statusText: 'Refused', headers: HEADERS },
        );
      expect(allowed).toBe(false);
      expect(service.authenticated()).toBe(true);
      expect(service.message()).toContain('Vérification administrative');
    },
  );
  it('does not mistake a business precondition HTTP 428 for session expiry', () => {
    login();
    let error: unknown;
    service.patch(detail(), change).subscribe({ error: (e) => (error = e) });
    http
      .expectOne(ROOT + 'companies/2/administrators/1/permissions')
      .flush(
        { detail: 'PLATFORM_PRECONDITION_REQUIRED' },
        { status: 428, statusText: 'Precondition Required', headers: HEADERS },
      );
    expect(error instanceof HttpErrorResponse).toBe(true);
    expect(service.authenticated()).toBe(true);
  });
  it('guard refuses an ordinary or absent session', () => {
    const value = TestBed.runInInjectionContext(() => platformGuard({} as never, {} as never));
    expect(value instanceof UrlTree).toBe(true);
  });
});
describe('ADMIN-01 integrated Angular page', () => {
  let stub: any;
  beforeEach(() => {
    stub = {
      profile: signal(identity()),
      authenticated: signal(true),
      message: signal(''),
      ready: signal(true),
      busy: signal(false),
      initialize: vi.fn(),
      login: vi.fn(() => of(identity())),
      listCompanies: vi.fn(() =>
        of({ items: [{ id: 2, name: 'Client', code: 'C2' }], page: 1, hasMore: false }),
      ),
      listAdmins: vi.fn(() =>
        of({
          items: [{ user_id: 1, account_state: 'active', membership_state: 'active' }],
          page: 1,
          hasMore: false,
        }),
      ),
      permissions: vi.fn(() => of(detail())),
      patch: vi.fn(),
    };
    TestBed.configureTestingModule({
      imports: [NbThemeModule.forRoot({ name: 'default' })],
      providers: [provideRouter([]), { provide: PlatformAuthService, useValue: stub }],
    });
  });
  function start() {
    const f = TestBed.createComponent(PlatformAdminComponent);
    f.detectChanges();
    const c = f.componentInstance;
    c.selectCompany(2);
    c.selectUser(1);
    f.detectChanges();
    return { f, c };
  }
  it('keeps directory selection, pagination and protected choices usable through the rendered controls', () => {
    const { f, c } = start();
    const root: HTMLElement = f.nativeElement;
    expect(root.querySelectorAll('nb-card').length).toBe(3);
    expect(root.querySelectorAll('table caption').length).toBe(2);
    const locked = root.querySelector<HTMLInputElement>('[data-permission="permissions:manage"]')!;
    const allowed = root.querySelector<HTMLInputElement>('[data-permission="maintenance:write"]')!;
    expect(locked.disabled).toBe(true);
    allowed.click();
    f.detectChanges();
    expect(c.change().add).toEqual(['maintenance:write']);
    expect(root.textContent).toContain('À ajouter');
    const pagination = root.querySelector('nav[aria-label="Pagination des entreprises"]')!;
    expect([...pagination.querySelectorAll('button')].every((b) => b.disabled)).toBe(true);
    expect(root.querySelector('button[aria-pressed="true"]')).not.toBeNull();
    c.reason.setValue(change.reason);
    const review = [...root.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('Vérifier la modification'),
    )!;
    f.detectChanges();
    review.click();
    f.detectChanges();
    expect(root.querySelector('.confirmation')?.textContent).toContain(change.reason);
    expect(root.querySelector('fieldset')?.disabled).toBe(true);
    expect(stub.patch).not.toHaveBeenCalled();
  });
  it('renders shared loading, empty and error states without a misleading directory', () => {
    const pending = new Subject<unknown>();
    stub.listCompanies.mockReturnValue(pending);
    const f = TestBed.createComponent(PlatformAdminComponent);
    f.detectChanges();
    expect(f.nativeElement.querySelector('app-loading-state')).not.toBeNull();
    expect(f.nativeElement.querySelector('table')).toBeNull();
    pending.next({ items: [], page: 1, hasMore: false });
    f.detectChanges();
    expect(f.nativeElement.querySelector('app-empty-state').textContent).toContain(
      'Aucune entreprise autorisée',
    );
    stub.listCompanies.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 503 })));
    f.componentInstance.loadCompanies();
    f.detectChanges();
    expect(f.nativeElement.querySelector('app-loading-state')).toBeNull();
    expect(f.nativeElement.querySelector('app-error-state')).not.toBeNull();
    expect(f.nativeElement.querySelector('table')).toBeNull();
    expect(f.nativeElement.querySelector('.feedback-success')).toBeNull();
  });
  it('retains login availability and accessible field feedback in the Nebular card', () => {
    const f = TestBed.createComponent(PlatformLoginComponent);
    f.detectChanges();
    expect(f.nativeElement.querySelector('nb-card')).not.toBeNull();
    expect(f.nativeElement.querySelector('button[type="submit"]').disabled).toBe(true);
    f.componentInstance.form.controls.email.setValue('invalid');
    f.componentInstance.form.controls.email.markAsTouched();
    f.detectChanges();
    expect(f.nativeElement.querySelector('#platform-email').getAttribute('aria-invalid')).toBe(
      'true',
    );
    expect(f.nativeElement.querySelector('#platform-email-error').textContent).toContain('valide');
    expect(f.nativeElement.querySelector('a[href="/connexion"]')).not.toBeNull();
    expect(stub.login).not.toHaveBeenCalled();
  });
  it('displays scope, effective permissions and protects locked permissions', () => {
    const { f, c } = start();
    expect(f.nativeElement.textContent).toContain('Entreprise nº2');
    expect(f.nativeElement.textContent).toContain('permissions:manage');
    expect(c.editable('permissions:manage')).toBe(false);
    expect(c.editable('maintenance:write')).toBe(true);
  });
  it('requires confirmation and waits for a server success before displaying audit', () => {
    const { f, c } = start();
    const pending = new Subject<PlatformReceipt>();
    stub.patch.mockReturnValue(pending);
    c.selected.update((s) => new Set([...s, 'maintenance:write']));
    c.reason.setValue(change.reason);
    c.save();
    expect(stub.patch).not.toHaveBeenCalled();
    c.confirm();
    c.save();
    expect(c.notice()).toBe('');
    pending.next(committed());
    f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Modification enregistrée');
    expect(f.nativeElement.textContent).toContain('2 session(s) révoquée(s)');
  });
  it.each([403, 412, 428, 503])('never shows success after server error %s', (status) => {
    const { c } = start();
    stub.patch.mockReturnValue(throwError(() => new HttpErrorResponse({ status })));
    c.selected.update((s) => new Set([...s, 'maintenance:write']));
    c.reason.setValue(change.reason);
    c.confirm();
    c.save();
    expect(c.notice()).toBe('');
    expect(c.error()).not.toBe('');
  });
  it('clears metadata and pending confirmation when authority disappears', () => {
    const { f, c } = start();
    stub.profile.set(null);
    stub.authenticated.set(false);
    f.detectChanges();
    expect(c.access()).toBeNull();
    expect(c.company()).toBeNull();
    expect(c.confirming()).toBe(false);
  });
  it('activates the real Administration navigation without enabling industrial links', () => {
    TestBed.overrideProvider(WORKSPACE_SESSION_CONTEXT, { useValue: 'platform' });
    TestBed.overrideProvider(ProfessionalAuthService, {
      useValue: {
        localEnabled: () => true,
        activeCompany: () => null,
        accessCompany: () => null,
        authenticated: () => false,
        canViewCompanyUsers: () => false,
      },
    });
    const f = TestBed.createComponent(SidebarComponent);
    f.detectChanges();
    const links = [...f.nativeElement.querySelectorAll('a[href]')].map((a: any) =>
      a.getAttribute('href'),
    );
    expect(links).toContain('/administration');
    expect(links).not.toContain('/equipments');
    expect(links).not.toContain('/measurements');
  });
  it('keeps the real header logout action in the mobile session group for platform-only users', () => {
    TestBed.overrideProvider(WORKSPACE_SESSION_CONTEXT, { useValue: 'platform' });
    TestBed.overrideProvider(ProfessionalAuthService, {
      useValue: { localEnabled: () => true, authenticated: () => false },
    });
    TestBed.configureTestingModule({
      providers: [{ provide: NbSidebarService, useValue: { toggle: vi.fn() } }],
    });
    const f = TestBed.createComponent(HeaderComponent);
    f.componentRef.setInput('sidebarState', 'expanded');
    f.componentRef.setInput('sidebarTag', 'shell-sidebar');
    f.componentRef.setInput('sidebarId', 'sidebar');
    f.detectChanges();
    expect(f.nativeElement.querySelector('.header-actions.has-session')).not.toBeNull();
    expect(f.nativeElement.textContent).toContain('Fermer la session administrative');
  });
  it('clears the password before sending login and uses the real administration route', () => {
    const f = TestBed.createComponent(PlatformLoginComponent);
    f.detectChanges();
    const c = f.componentInstance;
    const router = TestBed.inject(Router);
    vi.spyOn(router, 'navigateByUrl').mockResolvedValue(true);
    c.form.setValue({ email: 'platform@example.invalid', password: 'synthetic-password-only' });
    c.login();
    expect(c.form.controls.password.value).toBe('');
    expect(router.navigateByUrl).toHaveBeenCalledWith('/administration');
  });
});
