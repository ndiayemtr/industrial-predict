import { HttpBackend, HttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { inject } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, Router } from '@angular/router';
import { vi } from 'vitest';
import { InvitationAcceptanceComponent } from './pages/invitation-acceptance/invitation-acceptance.component';
import { appConfig } from '../../app.config';
import { AuthMvpInvitationFlow } from './auth-mvp-invitation-flow';
import { AUTH_DEPLOYMENT } from './auth-deployment.local';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { FastApiProfessionalAuthBackend, PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';

describe('Restricted invitation flow uses AUTH-MVP without business admission', () => {
  const origin = 'https://127.0.0.1:4443';
  const headers = { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };
  const input = { email: 'fixture@example.invalid', password: 'synthetic-password',
    invitationId: '00000000-0000-4000-8000-000000000001', companyId: 101, token: 'A'.repeat(43) };
  const proof = 'ia1.' + 'A'.repeat(43);
  const identity = origin + '/api/v1/auth/invitations/identity';
  const accepting = origin + '/api/v1/auth/invitations/accept';
  let http: HttpTestingController;
  let flow: AuthMvpInvitationFlow;
  let fragment: string | null;
  beforeEach(() => {
    fragment = `invitation=${input.invitationId}&company=${input.companyId}`;
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: ActivatedRoute, useValue: { snapshot: {
        get fragment() { return fragment; }, queryParamMap: convertToParamMap({}) } } },
      { provide: PROFESSIONAL_AUTH_HTTP, useFactory: () => new HttpClient(inject(HttpBackend)) },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin } } },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT } ] });
    http = TestBed.inject(HttpTestingController); flow = TestBed.inject(AuthMvpInvitationFlow);
    http.expectOne(origin + '/api/v1/auth/readiness').flush({}, { status: 503, statusText: 'Unavailable' });
    http.expectOne(origin + '/api/v1/auth/local/readiness').flush({ status: 'ready', profile: 'local-auth',
      bridgeVersion: B2B_BROWSER_BRIDGE }, { headers }); TestBed.tick();
  });
  afterEach(() => http.verify());
  function ready(available = true) {
    http.expectOne(origin + '/api/v1/auth/invitations/readiness').flush({ identityAvailable: available }, { headers });
  }
  function issue() {
    const request = http.expectOne(identity);
    expect(request.request.method).toBe('POST'); expect(request.request.body).toEqual(input);
    expect(request.request.headers.has('Authorization')).toBe(false);
    expect(request.request.credentials).toBe('omit'); expect(request.request.cache).toBe('no-store');
    request.flush({ proof, expiresAt: new Date(Date.now() + 300000).toISOString() }, { headers });
  }
  function page(targetFragment: string | null = `invitation=${input.invitationId}&company=${input.companyId}`) {
    fragment = targetFragment;
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const fixture = TestBed.createComponent(InvitationAcceptanceComponent);
    fixture.detectChanges();
    return fixture;
  }
  it.each([true, false])('updates the recipient page after asynchronous identity readiness %s', available => {
    const fixture = page();
    expect(fixture.nativeElement.textContent).toContain('Acceptation indisponible');
    http.expectOne(origin + '/api/v1/auth/invitations/readiness')
      .flush({ identityAvailable: available, registrationAvailable: true }, { headers });
    fixture.detectChanges();
    if (available) {
      expect(fixture.nativeElement.textContent).not.toContain('Acceptation indisponible');
      expect(fixture.nativeElement.textContent).toContain('Authentifiez-vous pour accepter');
      expect(fixture.nativeElement.textContent).toContain('Créer mon compte invité');
      const submit = () => fixture.nativeElement.querySelector('button[type="submit"]') as HTMLButtonElement;
      expect(submit().disabled).toBe(true);
      fixture.componentInstance.credentials.setValue({ email: input.email, password: input.password, code: input.token });
      fixture.detectChanges();
      expect(submit().disabled).toBe(false);
      fixture.componentInstance.credentials.controls.code.setValue('invalid');
      fixture.detectChanges();
      expect(submit().disabled).toBe(true);
    } else {
      expect(fixture.nativeElement.textContent).toContain('Acceptation indisponible');
      expect(fixture.nativeElement.querySelector('form')).toBeNull();
      expect(flow.registrationReady()).toBe(false);
    }
    http.expectNone(identity); http.expectNone(accepting);
  }, 15000);
  it('reports a missing invitation after asynchronous readiness without opening a form', () => {
    const fixture = page(null);
    ready(); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Invitation absente ou invalide');
    expect(fixture.nativeElement.textContent).not.toContain('Acceptation indisponible');
    expect(fixture.nativeElement.querySelector('form')).toBeNull();
  });
  it('authenticates, then accepts using an invitation-only authorization scheme', () => {
    ready(); let accepted = false;
    flow.accept(input).subscribe(result => accepted = result.accepted);
    issue();
    const request = http.expectOne(accepting);
    expect(request.request.headers.get('Authorization')).toBe('Invitation ' + proof);
    expect(request.request.body).toEqual({ invitationId: input.invitationId, companyId: 101, token: input.token });
    request.flush({ companyId: 101, accepted: true }, { headers });
    expect(accepted).toBe(true);
    http.expectNone(origin + '/api/v1/auth/me'); http.expectNone(origin + '/api/v1/professional/dashboard');
  });
  it('keeps actions closed without the qualified server dependencies', () => {
    ready(false); let status = 0;
    flow.accept(input).subscribe({ error: error => status = error.status });
    expect(flow.ready()).toBe(false); expect(status).toBe(503); http.expectNone(identity);
  });
  it('registers only with the explicit capability and creates no session or acceptance', () => {
    http.expectOne(origin + '/api/v1/auth/invitations/readiness').flush({ identityAvailable: true, registrationAvailable: true }, { headers });
    let processed = false; flow.register(input).subscribe(result => processed = result.registrationProcessed);
    const request = http.expectOne(origin + '/api/v1/auth/invitations/register');
    expect(request.request.headers.has('Authorization')).toBe(false); expect(request.request.body).toEqual(input);
    request.flush({ registrationProcessed: true }, { headers }); expect(processed).toBe(true);
    http.expectNone(identity); http.expectNone(accepting); http.expectNone(origin + '/api/v1/auth/local/login');
  });
  it('keeps registration disabled when an older identity-only backend is ready', () => {
    ready(); let status = 0; flow.register(input).subscribe({ error: error => status = error.status });
    expect(status).toBe(503); http.expectNone(origin + '/api/v1/auth/invitations/register');
  });
  it('does not turn a failed password into a business login or leak the error body', () => {
    ready(); let status = 0;
    flow.accept(input).subscribe({ error: error => { status = error.status; expect(error.error).toBeNull(); } });
    http.expectOne(identity).flush({ detail: 'fixture-private-detail' }, { status: 401, statusText: 'Unauthorized' });
    expect(status).toBe(401); expect(TestBed.inject(FastApiProfessionalAuthBackend).localReady()).toBe(true);
    http.expectNone(accepting); http.expectNone(origin + '/api/v1/auth/local/login');
  });
  it('revokes the restricted proof after refusal without retrying acceptance', () => {
    ready(); let status = 0;
    flow.accept(input).subscribe({ error: error => status = error.status }); issue();
    http.expectOne(accepting).flush({}, { status: 403, statusText: 'Forbidden' });
    const revoke = http.expectOne(identity);
    expect(revoke.request.method).toBe('DELETE'); expect(revoke.request.headers.get('Authorization')).toBe('Invitation ' + proof);
    revoke.flush({ revoked: true }, { headers }); expect(status).toBe(403);
  });
  it('revokes on cancellation once a proof has been issued', () => {
    ready(); const subscription = flow.accept(input).subscribe(); issue();
    const pending = http.expectOne(accepting); subscription.unsubscribe();
    expect(pending.cancelled).toBe(true);
    const revoke = http.expectOne(identity); expect(revoke.request.method).toBe('DELETE'); revoke.flush({ revoked: true }, { headers });
  });
});
