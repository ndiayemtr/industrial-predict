import { provideHttpClient, HttpClient, HttpErrorResponse } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom, of } from 'rxjs';
import {
  FastApiProfessionalAuthBackend,
  PROFESSIONAL_AUTH_HTTP,
  PROFESSIONAL_AUTH_CONFIGURATION,
  PROFESSIONAL_AUTH_READINESS_VERIFIER,
} from '../auth/fastapi-professional-auth.service';
import { PROFESSIONAL_AUTH_WINDOW, B2B_BROWSER_BRIDGE } from '../auth/professional-auth.model';
const origin = 'https://localhost:4443',
  session = 'A'.repeat(43),
  sid = '00000000-0000-0000-0000-000000000001';
describe('ING professional private transport', () => {
  let adapter: FastApiProfessionalAuthBackend, http: HttpTestingController;
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: PROFESSIONAL_AUTH_HTTP, useExisting: HttpClient },
        { provide: PROFESSIONAL_AUTH_WINDOW, useValue: { location: { origin } } },
        {
          provide: PROFESSIONAL_AUTH_CONFIGURATION,
          useValue: { origin, bridgeVersion: B2B_BROWSER_BRIDGE },
        },
        {
          provide: PROFESSIONAL_AUTH_READINESS_VERIFIER,
          useValue: { verify: () => of(undefined) },
        },
      ],
    });
    adapter = TestBed.inject(FastApiProfessionalAuthBackend);
    http = TestBed.inject(HttpTestingController);
    TestBed.tick();
  });
  afterEach(() => http.verify());
  it('binds company/session to the bounded management route with no store', async () => {
    const pending = firstValueFrom(
      adapter.ingestionManagement(
        session,
        2,
        'POST',
        '/api/v1/ingestion-management/sources/' + sid + '/rotate',
        { expected_version: 1, confirmed: true },
      ),
    );
    const req = http.expectOne(origin + '/api/v1/ingestion-management/sources/' + sid + '/rotate');
    expect(req.request.headers.get('X-Company-ID')).toBe('2');
    expect(req.request.headers.get('Authorization')).toBe('Bearer ' + session);
    expect(req.request.cache).toBe('no-store');
    expect(req.request.credentials).toBe('omit');
    expect(req.request.transferCache).toBe(false);
    req.flush(
      { source: { id: sid }, token: 'synthetic-response' },
      { headers: { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' } },
    );
    expect(((await pending) as any).token).toBe('synthetic-response');
  });
  it('does not forward raw error bodies or credentials', async () => {
    const pending = firstValueFrom(
      adapter.ingestionManagement(session, 2, 'GET', '/api/v1/ingestion-management/sources'),
    ).catch((e) => e);
    http
      .expectOne(origin + '/api/v1/ingestion-management/sources')
      .flush({ token: 'PRIVATE_RESPONSE' }, { status: 403, statusText: 'refused' });
    const error = await pending;
    expect(error).toBeInstanceOf(HttpErrorResponse);
    expect((error as HttpErrorResponse).status).toBe(403);
    expect(JSON.stringify(error)).not.toContain('PRIVATE_RESPONSE');
  });
  it('refuses generic writes and the technical channel', async () => {
    for (const path of [
      '/api/v1/measurements',
      '/api/v1/ingestion/batches',
      '/api/v1/ingestion-management/sources/' + sid,
    ]) {
      const error = await firstValueFrom(
        adapter.ingestionManagement(session, 2, 'POST', path, {}),
      ).catch((e) => e);
      expect((error as HttpErrorResponse).status).toBe(403);
    }
  });
  it('allows only the authenticated read-only provenance transport', async () => {
    const path = '/api/v1/ingestion-management/measurements/43/provenance';
    const pending = firstValueFrom(adapter.ingestionManagement(session, 2, 'GET', path));
    const req = http.expectOne(origin + path);
    expect(req.request.headers.get('X-Company-ID')).toBe('2');
    expect(req.request.cache).toBe('no-store');
    req.flush(
      { measurement_id: 43, company_id: 2, documented: false, provenance: null },
      { headers: { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' } },
    );
    expect(((await pending) as any).measurement_id).toBe(43);
    const error = await firstValueFrom(
      adapter.ingestionManagement(session, 2, 'POST', path, {}),
    ).catch((e) => e);
    expect((error as HttpErrorResponse).status).toBe(403);
  });
});
