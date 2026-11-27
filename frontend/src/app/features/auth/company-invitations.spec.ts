import { HttpBackend, HttpClient, HttpErrorResponse } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { inject, signal, WritableSignal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { of, throwError, Subject } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from './professional-auth.service';
import { CompanyUsersComponent } from './pages/company-users/company-users.component';
import { InvitationAcceptanceComponent, INVITATION_IDENTITY_FLOW } from './pages/invitation-acceptance/invitation-acceptance.component';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';
import { InvitationRow, parseInvitationResponse } from './company-invitations.model';
import { appConfig } from '../../app.config';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { captureRbac03Preview } from './testing/rbac03-ui-preview';

const ROW: InvitationRow = { id: '00000000-0000-4000-8000-000000000001', companyId: 101, email: 'recipient@example.invalid',
  requestedRole: 'reader', state: 'pending', createdAt: '2026-11-23T12:00:00Z', expiresAt: '2026-11-24T12:00:00Z',
  deliveryState: 'created', deliveryRequestedAt: null, transportAcceptedAt: null, emailVerifiedAt: null };
const TRANSPORT_ROW: InvitationRow = { ...ROW, deliveryState: 'transport_accepted',
  deliveryRequestedAt: ROW.createdAt, transportAcceptedAt: ROW.createdAt };

describe('Invitation integration in the existing Users page (synthetic backend)', () => {
  let available: boolean;
  let failure: number;
  let rows: InvitationRow[];
  let deliveryResult: 'transport_accepted' | 'unavailable';
  let auth: { accessCompany: WritableSignal<{ companyId: number; displayName: string }>; canViewCompanyUsers: () => boolean;
    invitation: ReturnType<typeof vi.fn>; loadCompanyUsers: ReturnType<typeof vi.fn> };
  beforeEach(() => {
    available = true; failure = 0; rows = [ROW]; deliveryResult = 'transport_accepted';
    auth = {
      accessCompany: signal({ companyId: 101, displayName: 'Fixture company' }), canViewCompanyUsers: () => true,
      loadCompanyUsers: vi.fn(() => of({ companyId: 101, items: [], total: 0, page: 1, page_size: 20, pages: 0 })),
      invitation: vi.fn((op: string) => {
        if (op === 'readiness') return of({ companyId: 101, available, roles: available ? ['reader'] : [] });
        if (op === 'list') return of({ companyId: 101, items: rows, page: 1, hasMore: false });
        if (failure) return throwError(() => new HttpErrorResponse({ status: failure }));
        return of(op === 'create' ? { companyId: 101, invitation: TRANSPORT_ROW, delivery: deliveryResult }
          : { companyId: 101, revoked: true });
      }),
    };
    TestBed.configureTestingModule({ providers: [...appConfig.providers, { provide: ProfessionalAuthService, useValue: auth }, provideRouter([])] });
  });
  afterEach(() => vi.restoreAllMocks());
  function render() { const f = TestBed.createComponent(CompanyUsersComponent); f.detectChanges(); return f; }

  it('shows no action or form when storage and identity are not qualified', () => {
    available = false; const f = render();
    expect(f.nativeElement.textContent).toContain('Invitations indisponibles');
    expect(f.nativeElement.textContent).not.toContain('Inviter un collaborateur');
    expect(f.nativeElement.querySelector('form')).toBeNull();
  });
  it('validates email and offers only reader without granting permissions', () => {
    const f = render();
    expect(f.nativeElement.textContent).toContain('Inviter un collaborateur');
    f.componentInstance.showInviteForm.set(true); f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Aucune permission attribuée automatiquement');
    expect([...f.nativeElement.querySelectorAll('#invitation-role option')].map((v: any) => v.value)).toEqual(['reader']);
    f.componentInstance.inviteForm.controls.email.setValue('invalid'); f.componentInstance.submitInvitation();
    expect(auth.invitation.mock.calls.some(([op]) => op === 'create')).toBe(false);
    f.componentInstance.inviteForm.controls.email.setValue('Recipient@example.invalid');
    f.componentInstance.submitInvitation(); f.detectChanges();
    expect(auth.invitation).toHaveBeenCalledWith('create', { email: 'recipient@example.invalid' });
    expect(f.nativeElement.textContent).toContain('Invitation créée');
    expect(f.nativeElement.textContent).not.toContain('E-mail envoyé');
    expect(auth.loadCompanyUsers.mock.calls.length).toBeGreaterThan(1);
  });
  it('groups accessible invitation fields and cancels a draft without calling the API', () => {
    const f = render(); f.componentInstance.showInviteForm.set(true); f.detectChanges();
    const field = f.componentInstance.inviteForm.controls.email;
    field.setValue('invalid'); field.markAsTouched(); f.detectChanges();
    const input = f.nativeElement.querySelector('#invitation-email');
    expect(input.getAttribute('aria-invalid')).toBe('true');
    expect(f.nativeElement.querySelector('label[for="invitation-email"]')).not.toBeNull();
    expect(input.getAttribute('aria-describedby')).toContain('invitation-email-error');
    expect(f.nativeElement.querySelector('#invitation-email-error').getAttribute('role')).toBe('alert');
    captureRbac03Preview('admin-invitation-form', f.nativeElement, true);
    const cancel = [...f.nativeElement.querySelectorAll('button')].find((button: any) => button.textContent.trim() === 'Annuler') as HTMLButtonElement;
    cancel.click(); f.detectChanges();
    expect(f.nativeElement.querySelector('form')).toBeNull();
    expect(field.value).toBe('');
    expect(document.activeElement?.textContent?.trim()).toBe('Inviter un collaborateur');
    expect(auth.invitation.mock.calls.some(([op]) => op === 'create')).toBe(false);
  });
  it('shows loading until the scoped invitation list has completed', () => {
    const pending = new Subject<Record<string, unknown>>();
    auth.invitation.mockImplementation((op: string) => op === 'readiness'
      ? of({ companyId: 101, available: true, roles: ['reader'] }) : pending);
    const f = render();
    expect(f.nativeElement.textContent).toContain('Chargement des invitations');
    expect(f.nativeElement.querySelector('section[aria-busy="true"]')).not.toBeNull();
    expect(f.nativeElement.textContent).not.toContain('Aucune invitation sur cette page');
    pending.next({ items: [], hasMore: false }); f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Aucune invitation sur cette page');
  });
  it.each([401, 403])('shows a safe error for %s and closes actions', status => {
    failure = status; const f = render(); f.componentInstance.inviteForm.controls.email.setValue(ROW.email);
    f.componentInstance.submitInvitation(); f.detectChanges();
    expect(f.componentInstance.invitationsAvailable()).toBe(false);
    expect(f.nativeElement.textContent).toContain(status === 401 ? 'Session expirée' : 'Invitation refusée');
  });
  it('separates transport acceptance from verified address and never claims a real email send', () => {
    rows = [TRANSPORT_ROW]; const f = render();
    expect(f.nativeElement.textContent).toContain('Remise acceptée par le transport');
    expect(f.nativeElement.textContent).not.toContain('Adresse vérifiée le');
    expect(f.nativeElement.textContent).not.toContain('E-mail envoyé');
  });
  it('reports failed transport honestly while preserving the created invitation', () => {
    deliveryResult = 'unavailable'; const f = render();
    f.componentInstance.inviteForm.controls.email.setValue(ROW.email);
    f.componentInstance.submitInvitation(); f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Invitation créée ; transmission indisponible');
    expect(f.nativeElement.textContent).not.toContain('E-mail envoyé');
  });
  it('renders actual statuses and revokes only pending invitations', () => {
    rows = (['pending', 'accepted', 'expired', 'revoked'] as const).map((state, index) => ({ ...ROW,
      id: `00000000-0000-4000-8000-00000000000${index + 1}`, state }));
    const f = render();
    for (const text of ['En attente', 'Acceptée', 'Expirée', 'Révoquée']) expect(f.nativeElement.textContent).toContain(text);
    expect(f.nativeElement.querySelector('.invitation-table caption')).not.toBeNull();
    expect(f.nativeElement.querySelectorAll('time[datetime]')).toHaveLength(4);
    expect(f.nativeElement.querySelector('time').textContent).toContain('24/11/2026');
    expect(f.nativeElement.querySelectorAll('button[aria-label^="Révoquer"]')).toHaveLength(1);
    expect(f.nativeElement.querySelector('input[type="password"]')).toBeNull();
    captureRbac03Preview('admin-invitation-list', f.nativeElement, true);
    f.componentInstance.revokeInvitation(rows[0]); f.detectChanges();
    expect(auth.invitation).toHaveBeenCalledWith('revoke', { id: ROW.id });
    expect(f.nativeElement.querySelector('a[href*="token"]')).toBeNull();
  });
  it('retains unavailable acceptance without credentials or secret rendering', () => {
    const f = TestBed.createComponent(InvitationAcceptanceComponent); f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Acceptation indisponible');
    expect(f.nativeElement.querySelector('form')).toBeNull();
  });
  it('prepares recipient acceptance only through an explicitly injected synthetic identity flow', () => {
    const flow = { ready: signal(true), accept: vi.fn(() => of({ companyId: 101, accepted: true as const })) };
    TestBed.overrideProvider(INVITATION_IDENTITY_FLOW, { useValue: flow });
    TestBed.overrideProvider(ActivatedRoute, { useValue: { snapshot: {
      fragment: new URLSearchParams({ invitation: ROW.id, company: '101' }).toString(),
      queryParamMap: convertToParamMap({}) } } });
    const navigation = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const f = TestBed.createComponent(InvitationAcceptanceComponent); f.detectChanges();
    expect(navigation).toHaveBeenCalledWith(['/invitation'], { replaceUrl: true });
    expect(f.nativeElement.textContent).not.toContain('A'.repeat(43));
    f.componentInstance.credentials.setValue({ email: ROW.email, password: 'synthetic-password', code: 'A'.repeat(43) });
    f.componentInstance.submit(); f.detectChanges();
    expect(flow.accept).toHaveBeenCalledOnce(); expect(f.componentInstance.accepted()).toBe(true);
    expect(f.componentInstance.credentials.controls.password.value).toBe('');
    expect(f.nativeElement.textContent).toContain('sans permission métier automatique');
    f.componentInstance.submit(); expect(flow.accept).toHaveBeenCalledOnce();
  });
  it('uses the login layout and preserves loading, validation and safe success states', () => {
    const pending = new Subject<{ companyId: number; accepted: true }>();
    const flow = { ready: signal(true), registrationReady: signal(true), accept: vi.fn(() => pending) };
    TestBed.overrideProvider(INVITATION_IDENTITY_FLOW, { useValue: flow });
    TestBed.overrideProvider(ActivatedRoute, { useValue: { snapshot: {
      fragment: `invitation=${ROW.id}&company=101`, queryParamMap: convertToParamMap({}) } } });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const f = TestBed.createComponent(InvitationAcceptanceComponent); f.detectChanges();
    expect(f.nativeElement.querySelector('.login-layout .brand-panel')).not.toBeNull();
    for (const id of ['recipient-email', 'recipient-password', 'recipient-code']) {
      expect(f.nativeElement.querySelector(`label[for="${id}"]`)).not.toBeNull();
    }
    f.componentInstance.credentials.controls.code.setValue('bad');
    f.componentInstance.credentials.controls.code.markAsTouched(); f.detectChanges();
    expect(f.nativeElement.querySelector('#recipient-code').getAttribute('aria-invalid')).toBe('true');
    expect(f.nativeElement.querySelector('button[type="submit"]').disabled).toBe(true);
    captureRbac03Preview('recipient-acceptance', f.nativeElement);
    f.componentInstance.switchMode(); f.detectChanges();
    expect(f.nativeElement.querySelector('#recipient-confirmation')).not.toBeNull();
    expect(f.nativeElement.querySelector('#recipient-password').autocomplete).toBe('new-password');
    captureRbac03Preview('recipient-registration', f.nativeElement);
    f.componentInstance.switchMode();
    f.componentInstance.credentials.setValue({ email: ROW.email, password: 'synthetic-password', code: 'A'.repeat(43) });
    f.componentInstance.submit(); f.detectChanges();
    expect(f.nativeElement.querySelector('fieldset').disabled).toBe(true);
    expect(f.nativeElement.textContent).toContain('Vérification en cours');
    captureRbac03Preview('recipient-verifying', f.nativeElement);
    pending.next({ companyId: 101, accepted: true }); f.detectChanges();
    expect(f.nativeElement.querySelector('form')).toBeNull();
    expect(f.nativeElement.textContent).toContain('Invitation acceptée');
    expect(f.nativeElement.textContent).toContain('sans permission métier automatique');
    captureRbac03Preview('recipient-accepted', f.nativeElement);
  });
  it('refuses a query-string secret instead of treating it as an identity', () => {
    const flow = { ready: signal(true), accept: vi.fn() };
    TestBed.overrideProvider(INVITATION_IDENTITY_FLOW, { useValue: flow });
    TestBed.overrideProvider(ActivatedRoute, { useValue: { snapshot: { fragment: null,
      queryParamMap: convertToParamMap({ token: 'fixture-not-an-identity' }) } } });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const f = TestBed.createComponent(InvitationAcceptanceComponent); f.detectChanges();
    expect(f.componentInstance.hasTarget).toBe(false);
    f.componentInstance.submit(); expect(flow.accept).not.toHaveBeenCalled();
  });
  it('registers a new invited identity without accepting or opening business access', () => {
    const pending = new Subject<{ registrationProcessed: true }>();
    const flow = { ready: signal(true), registrationReady: signal(true), register: vi.fn(() => pending), accept: vi.fn() };
    TestBed.overrideProvider(INVITATION_IDENTITY_FLOW, { useValue: flow });
    TestBed.overrideProvider(ActivatedRoute, { useValue: { snapshot: { fragment: `invitation=${ROW.id}&company=101`, queryParamMap: convertToParamMap({}) } } });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const f = TestBed.createComponent(InvitationAcceptanceComponent); f.detectChanges();
    f.componentInstance.switchMode();
    f.componentInstance.credentials.setValue({ email: ROW.email, password: 'synthetic-registration-password', code: 'A'.repeat(43) });
    f.componentInstance.confirmation.setValue('different'); f.componentInstance.submit();
    expect(flow.register).not.toHaveBeenCalled();
    f.componentInstance.confirmation.setValue('synthetic-registration-password'); f.componentInstance.submit();
    expect(f.componentInstance.busy()).toBe(true); f.componentInstance.submit(); expect(flow.register).toHaveBeenCalledOnce();
    pending.next({ registrationProcessed: true }); pending.complete(); f.detectChanges();
    expect(f.componentInstance.busy()).toBe(false); expect(f.componentInstance.registrationDone()).toBe(true);
    expect(f.componentInstance.credentials.controls.password.value).toBe(''); expect(f.componentInstance.confirmation.value).toBe('');
    expect(flow.accept).not.toHaveBeenCalled(); expect(f.nativeElement.textContent).toContain('Aucun rattachement');
    expect(f.nativeElement.querySelector('#recipient-email').readOnly).toBe(true);
  });
  it('shows registration errors safely and clears password without accepting', () => {
    const flow = { ready: signal(true), registrationReady: signal(true),
      register: vi.fn(() => throwError(() => new HttpErrorResponse({ status: 401, error: 'private-detail' }))), accept: vi.fn() };
    TestBed.overrideProvider(INVITATION_IDENTITY_FLOW, { useValue: flow });
    TestBed.overrideProvider(ActivatedRoute, { useValue: { snapshot: { fragment: `invitation=${ROW.id}&company=101`, queryParamMap: convertToParamMap({}) } } });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const f = TestBed.createComponent(InvitationAcceptanceComponent); f.detectChanges(); f.componentInstance.switchMode();
    f.componentInstance.credentials.setValue({ email: ROW.email, password: 'synthetic-registration-password', code: 'A'.repeat(43) });
    f.componentInstance.confirmation.setValue('synthetic-registration-password'); f.componentInstance.submit(); f.detectChanges();
    expect(f.componentInstance.busy()).toBe(false); expect(flow.accept).not.toHaveBeenCalled();
    expect(f.nativeElement.textContent).toContain('Inscription refusée'); expect(f.nativeElement.textContent).not.toContain('private-detail');
    expect(f.componentInstance.credentials.controls.password.value).toBe('');
  });
  it('rejects a capability with privileged roles or another company', () => {
    expect(() => parseInvitationResponse({ companyId: 101, available: true, roles: ['company_admin'] }, 101, 'readiness')).toThrow();
    expect(() => parseInvitationResponse({ companyId: 102, available: true, roles: ['reader'] }, 101, 'readiness')).toThrow();
  });
  it('rejects invitation rows exposing a secret or foreign scope', () => {
    for (const row of [{ ...ROW, token: 'fixture' }, { ...ROW, companyId: 102 }]) {
      expect(() => parseInvitationResponse({ companyId: 101, items: [row], page: 1, hasMore: false }, 101, 'list')).toThrow();
    }
  });
});

describe('Invitation transport reuses the private AUTH-MVP bearer', () => {
  const origin = 'https://127.0.0.1:4443';
  const headers = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
  let auth: ProfessionalAuthService;
  let http: HttpTestingController;
  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin }, open: vi.fn(),
        setTimeout: window.setTimeout.bind(window), clearTimeout: window.clearTimeout.bind(window),
        setInterval: window.setInterval.bind(window), clearInterval: window.clearInterval.bind(window) } },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT } ] });
    http = TestBed.inject(HttpTestingController); auth = TestBed.inject(ProfessionalAuthService); auth.initialize();
    http.expectOne(origin + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    http.expectOne(origin + '/api/v1/auth/local/readiness').flush({ status: 'ready', profile: 'local-auth',
      bridgeVersion: B2B_BROWSER_BRIDGE }, { headers }); TestBed.tick();
    auth.loginLocal('fixture@example.invalid', 'synthetic-password');
    http.expectOne(origin + '/api/v1/auth/local/login').flush({ token_type: 'Bearer', session_token: 'A'.repeat(43),
      absolute_expires_at: new Date(Date.now() + 3600000).toISOString() }, { headers });
    http.expectOne(origin + '/api/v1/auth/me').flush({ userId: 17, displayName: null,
      companies: [{ companyId: 101, displayName: null, permissions: ['memberships:manage'] }] }, { headers }); TestBed.tick();
  });
  afterEach(() => { auth.reset(); http.verify(); });
  it('accepts the scoped backend readiness contract for the authorized administrator', () => {
    let capability: Record<string, unknown> | undefined;
    auth.invitation('readiness').subscribe(value => capability = value);
    const req = http.expectOne(origin + '/api/v1/professional/invitations/readiness');
    expect(req.request.headers.get('X-Company-ID')).toBe('101');
    req.flush({ companyId: 101, available: true, roles: ['reader'] }, { headers });
    expect(capability).toEqual({ companyId: 101, available: true, roles: ['reader'] });
  });
  it('posts only reader through the existing qualified transport', () => {
    let created = false;
    auth.invitation('create', { email: ROW.email, role: 'company_admin' }).subscribe(() => created = true);
    const req = http.expectOne(origin + '/api/v1/professional/invitations');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ email: ROW.email, role: 'reader' });
    expect(req.request.headers.get('X-Company-ID')).toBe('101');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + 'A'.repeat(43));
    expect(req.request.cache).toBe('no-store'); expect(req.request.credentials).toBe('omit');
    req.flush({ companyId: 101, invitation: TRANSPORT_ROW, delivery: 'transport_accepted' }, { status: 201, statusText: 'Created', headers });
    expect(created).toBe(true);
  });
  it('rejects a capability belonging to another company', () => {
    let rejected = false;
    auth.invitation('readiness').subscribe({ error: () => rejected = true });
    http.expectOne(origin + '/api/v1/professional/invitations/readiness')
      .flush({ companyId: 102, available: true, roles: ['reader'] }, { headers });
    expect(rejected).toBe(true);
  });
  it('expires the professional session after an invitation API 401', () => {
    let status = 0;
    auth.invitation('list').subscribe({ error: error => status = error.status });
    http.expectOne(origin + '/api/v1/professional/invitations?page=1').flush({}, { status: 401, statusText: 'Unauthorized' });
    expect(status).toBe(401); expect(auth.authenticated()).toBe(false);
  });
  it('keeps AUTH-MVP and RBAC-02 available when the optional invitation capability is unavailable', () => {
    let status = 0;
    expect(auth.canViewCompanyUsers()).toBe(true);
    auth.invitation('readiness').subscribe({ error: error => status = error.status });
    http.expectOne(origin + '/api/v1/professional/invitations/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    expect(status).toBe(503); expect(auth.canViewCompanyUsers()).toBe(true);
  });
});
