import { HttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { NB_TOASTR_CONFIG, NbGlobalPhysicalPosition, NbToastrService } from '@nebular/theme';

import { appConfig } from './app.config';
import { PROFESSIONAL_AUTH_BACKEND } from './features/auth/professional-auth.model';
import { FastApiProfessionalAuthBackend, PROFESSIONAL_AUTH_CONFIGURATION, PROFESSIONAL_AUTH_HTTP } from './features/auth/fastapi-professional-auth.service';
import { B2B_BROWSER_BRIDGE, PROFESSIONAL_AUTH_WINDOW } from './features/auth/professional-auth.model';
import { ISOLATED_AUTH_DEPLOYMENT } from './features/auth/isolated-auth-configuration';
import { AUTH_DEPLOYMENT as ISOLATED_BUILD } from './features/auth/auth-deployment.oidc-isolated';

describe('Application HTTP configuration', () => {
  it('initializes the application providers with HttpClient and no automatic request', () => {
    TestBed.configureTestingModule({
      providers: [...appConfig.providers, provideHttpClientTesting()]
    });
    expect(TestBed.inject(HttpClient)).toBeTruthy();
    const auth = TestBed.inject(PROFESSIONAL_AUTH_BACKEND);
    expect(auth).toBe(TestBed.inject(FastApiProfessionalAuthBackend));
    expect(auth?.ready()).toBe(false);
    expect(auth?.availability?.()).toBe('closed');
    expect(TestBed.inject(PROFESSIONAL_AUTH_CONFIGURATION)).toBeNull();
    expect(TestBed.inject(NbToastrService)).toBeTruthy();
    expect(TestBed.inject(NB_TOASTR_CONFIG)).toEqual({
      position: NbGlobalPhysicalPosition.TOP_RIGHT,
      duration: 5000,
      hasIcon: false,
      icon: { icon: '' },
      destroyByClick: false
    });
    const http = TestBed.inject(HttpTestingController);
    http.expectNone(() => true);
    http.verify();
  });

  it('wires the isolated configuration through real readiness before enabling the backend', () => {
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting(),
      { provide: PROFESSIONAL_AUTH_HTTP, useExisting: HttpClient },
      { provide: ISOLATED_AUTH_DEPLOYMENT, useValue: ISOLATED_BUILD },
      { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin: 'https://localhost:4443' } } },
    ] });
    const backend = TestBed.inject(FastApiProfessionalAuthBackend);
    expect(TestBed.inject(PROFESSIONAL_AUTH_CONFIGURATION)).toEqual({
      origin: 'https://localhost:4443', bridgeVersion: B2B_BROWSER_BRIDGE,
    });
    expect(backend.ready()).toBe(false);
    const http = TestBed.inject(HttpTestingController);
    const req = http.expectOne('https://localhost:4443/api/v1/auth/readiness');
    expect(req.request.headers.has('Authorization')).toBe(false);
    req.flush({ status: 'ready', profile: 'auth-only', bridgeVersion: B2B_BROWSER_BRIDGE }, {
      headers: { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' },
    });
    expect(backend.ready()).toBe(true);
    http.verify();
  });
});
