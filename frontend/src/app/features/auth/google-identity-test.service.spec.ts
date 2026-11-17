import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { vi } from 'vitest';
import { appConfig } from '../../app.config';
import { AUTH_DEPLOYMENT } from './auth-deployment.google-identity-test';
import { GoogleIdentityTestService, IDENTITY_TEST_BRIDGE, IDENTITY_TEST_ORIGIN, IDENTITY_TEST_READINESS } from './google-identity-test.service';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { PROFESSIONAL_AUTH_CONFIGURATION } from './fastapi-professional-auth.service';
import { ProfessionalAuthService } from './professional-auth.service';
import { PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import { ProfessionalLoginComponent } from './pages/professional-login/professional-login.component';
import { preparationOnlyGuard } from './preparation-only.guard';

describe('Google identity integration mode: never a professional session', () => {
  let service: GoogleIdentityTestService;
  function http(): HttpTestingController { return TestBed.inject(HttpTestingController); }
  let browser: Window;
  let popup: Window;
  let listeners: Set<(event: MessageEvent<unknown>) => void>;

  beforeEach(() => {
    vi.useFakeTimers();
    popup = { closed: false, close: vi.fn() } as unknown as Window;
    listeners = new Set();
    browser = {
      location: { origin: IDENTITY_TEST_ORIGIN }, open: vi.fn(() => popup),
      addEventListener: vi.fn((_type, listener) => listeners.add(listener)),
      removeEventListener: vi.fn((_type, listener) => listeners.delete(listener)),
      setTimeout: (handler: () => void, delay: number) => window.setTimeout(handler, delay),
      clearTimeout: (id: number) => window.clearTimeout(id),
      setInterval: (handler: () => void, delay: number) => window.setInterval(handler, delay),
      clearInterval: (id: number) => window.clearInterval(id),
    } as unknown as Window;
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: AUTH_DEPLOYMENT },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: browser }] });
  });

  afterEach(() => {
    service?.cancel();
    http().verify();
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  function initialize(): void {
    service = TestBed.inject(GoogleIdentityTestService);
    service.initialize();
    http().expectOne(IDENTITY_TEST_ORIGIN + IDENTITY_TEST_READINESS).flush(
      { profile: 'google-identity-integration', bridgeVersion: IDENTITY_TEST_BRIDGE },
      { headers: { 'Cache-Control': 'no-store' } });
  }
  function message(data: unknown = { kind: IDENTITY_TEST_BRIDGE, verified: true, professionalAccess: false },
    origin = IDENTITY_TEST_ORIGIN, source = popup, ports: MessagePort[] = []): void {
    for (const listener of listeners) listener({ data, origin, source, ports } as unknown as MessageEvent<unknown>);
  }

  it.each([null, {}, { ...AUTH_DEPLOYMENT as object, origin: 'https://evil.example' },
    { ...AUTH_DEPLOYMENT as object, callbackUrl: 'https://localhost:4443/other' },
    { ...AUTH_DEPLOYMENT as object, extra: true }])('is disabled without an exact integration build: %j', deployment => {
    TestBed.overrideProvider(ISOLATED_AUTH_DEPLOYMENT, { useValue: deployment });
    service = TestBed.inject(GoogleIdentityTestService);
    service.initialize(); service.login();
    expect(service.enabled()).toBe(false);
    expect(browser.open).not.toHaveBeenCalled();
    http().expectNone(() => true);
  });

  it('does not accept a professional readiness response', () => {
    service = TestBed.inject(GoogleIdentityTestService);
    service.initialize();
    http().expectOne(IDENTITY_TEST_ORIGIN + IDENTITY_TEST_READINESS).flush(
      { status: 'ready', profile: 'auth-only', bridgeVersion: 'industrial-predict:b2b-session:v1' },
      { headers: { 'Cache-Control': 'no-store' } });
    expect(service.canStart()).toBe(false);
  });

  it('shows the distinct verified state with no profile, bearer, storage or navigation', () => {
    const write = vi.spyOn(Storage.prototype, 'setItem');
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigateByUrl');
    const fixture = TestBed.createComponent(ProfessionalLoginComponent);
    fixture.detectChanges();
    service = TestBed.inject(GoogleIdentityTestService);
    http().expectOne(IDENTITY_TEST_ORIGIN + IDENTITY_TEST_READINESS).flush(
      { profile: 'google-identity-integration', bridgeVersion: IDENTITY_TEST_BRIDGE },
      { headers: { 'Cache-Control': 'no-store' } });
    fixture.detectChanges();
    const button: HTMLButtonElement = fixture.nativeElement.querySelector('.google-button');
    button.click(); message(); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Identité Google vérifiée — accès professionnel non encore autorisé');
    expect(TestBed.inject(ProfessionalAuthService).authenticated()).toBe(false);
    expect(TestBed.inject(PROFESSIONAL_AUTH_CONFIGURATION)).toBeNull();
    expect(fixture.nativeElement.querySelectorAll('a, .company-list')).toHaveLength(0);
    expect(write).not.toHaveBeenCalled();
    expect(navigate).not.toHaveBeenCalled();
    const guardResult = TestBed.runInInjectionContext(() => preparationOnlyGuard({} as never, []));
    expect(TestBed.inject(Router).serializeUrl(guardResult as never)).toBe('/connexion');
    http().expectNone(request => /auth\/(me|logout)$|\/api\//.test(request.url));
  });

  it.each(['https://evil.example', 'http://localhost:4443', 'null'])(
    'ignores origin %s', origin => {
      initialize(); service.login(); message(undefined, origin);
      expect(service.state()).toBe('connecting');
    });

  it('rejects a different sender, message ports, B2B bearers and extra token fields', () => {
    initialize(); service.login();
    message(undefined, IDENTITY_TEST_ORIGIN, {} as Window);
    message(undefined, IDENTITY_TEST_ORIGIN, popup, [{} as MessagePort]);
    message({ kind: 'industrial-predict:b2b-session:v1', session_token: 'synthetic' });
    message({ kind: IDENTITY_TEST_BRIDGE, verified: true, professionalAccess: true });
    message({ kind: IDENTITY_TEST_BRIDGE, verified: true, professionalAccess: false, access_token: 'synthetic' });
    expect(service.state()).toBe('connecting');
    http().expectNone(() => true);
  });

  it('consumes a result once and refuses a stale window on the next attempt', () => {
    initialize(); service.login();
    const previous = popup;
    message(); message({ kind: IDENTITY_TEST_BRIDGE, error: 'denied' });
    expect(service.state()).toBe('verified');
    popup = { closed: false, close: vi.fn() } as unknown as Window;
    vi.mocked(browser.open).mockReturnValue(popup);
    service.login(); message(undefined, IDENTITY_TEST_ORIGIN, previous);
    expect(service.state()).toBe('connecting');
    message(); expect(service.state()).toBe('verified');
  });

  it('handles denial, blocked popup and timeout without authorizing anything', () => {
    initialize(); service.login(); message({ kind: IDENTITY_TEST_BRIDGE, error: 'denied' });
    expect(service.state()).toBe('denied');
    vi.mocked(browser.open).mockReturnValue(null); service.login();
    expect(service.state()).toBe('unavailable');
    http().expectNone(() => true);
  });

  it('expires a pending popup and ignores a late success', () => {
    initialize(); service.login();
    vi.advanceTimersByTime(300_000); message();
    expect(service.state()).toBe('cancelled');
    expect(TestBed.inject(ProfessionalAuthService).authenticated()).toBe(false);
  });
});
