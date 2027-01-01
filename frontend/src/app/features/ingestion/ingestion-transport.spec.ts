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
  it('retains only the whitelisted Measurements read error code',async()=>{
    const pending=firstValueFrom(adapter.readBusiness(session,2,'/api/v1/measurements/9')).catch(e=>e as HttpErrorResponse);
    http.expectOne(origin+'/api/v1/measurements/9').flush({detail:{code:'MEASUREMENT_VALUE_UNAVAILABLE',message:'PRIVATE SQL',value:'PRIVATE INPUT'}},{status:503,statusText:'Unavailable'});
    const error=await pending as HttpErrorResponse;
    expect(error.status).toBe(503);expect(error.error).toEqual({detail:{code:'MEASUREMENT_VALUE_UNAVAILABLE'}});
    expect(adapter.ready()).toBe(true);http.expectNone(()=>true);
  });
  it('allows refusal reads with tenant context and rejects all refusal writes', async () => {
    for (const suffix of ['refusals?page=2', 'refusals/' + sid]) {
      const path = '/api/v1/ingestion-management/' + suffix;
      const pending = firstValueFrom(adapter.ingestionManagement(session, 2, 'GET', path));
      const request = http.expectOne(origin + path);
      expect(request.request.headers.get('X-Company-ID')).toBe('2');
      expect(request.request.cache).toBe('no-store');
      request.flush({company_id:2},{headers:{'Cache-Control':'no-store','Content-Type':'application/json'}});
      await pending;
      const error = await firstValueFrom(adapter.ingestionManagement(session,2,'POST',path,{})).catch(e=>e);
      expect((error as HttpErrorResponse).status).toBe(403);
    }
  });
  it('allows dedicated CSV POST with the professional private transport', async () => {
    const path = '/api/v1/ingestion-management/csv/preview';
    const pending = firstValueFrom(
      adapter.ingestionManagement(session, 2, 'POST', path, { source_id: sid }),
    );
    const req = http.expectOne(origin + path);
    expect(req.request.headers.get('X-Company-ID')).toBe('2');
    expect(req.request.cache).toBe('no-store');
    expect(req.request.credentials).toBe('omit');
    req.flush(
      { company_id: 2 },
      { headers: { 'Cache-Control': 'no-store', 'Content-Type': 'application/json' } },
    );
    await pending;
    const error = await firstValueFrom(adapter.ingestionManagement(session, 2, 'GET', path)).catch(
      (e) => e,
    );
    expect((error as HttpErrorResponse).status).toBe(403);
  });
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

  it.each([408, 413, 415, 422, 429])('preserves CSV HTTP %s with a strict diagnostic projection', async status => {
    const path = '/api/v1/ingestion-management/csv/preview';
    const pending = firstValueFrom(adapter.ingestionManagement(session, 2, 'POST', path, {})).catch(e => e);
    http.expectOne(origin + path).flush({
      detail: { code: 'CSV_HEADERS_INVALID', missing_columns:['value'], correlation_id: '00000000-0000-0000-0000-000000000001',
        token: 'PRIVATE_RESPONSE', company: 'PRIVATE_COMPANY', message: 'PRIVATE_SENSOR',
        errors: [{ row: 2, field: 'value', code: 'CSV_NUMBER_FORMAT', input: 'PRIVATE_INPUT' }] },
    }, { status, statusText: 'refused' });
    const error = await pending as HttpErrorResponse;
    expect(error.status).toBe(status);
    expect(error.error.code).toBe('CSV_HEADERS_INVALID');
    expect(error.error.missing_columns).toEqual(status===422?['value']:undefined);
    expect(error.error.errors).toEqual([{ row: 2, field: 'value', code: 'CSV_NUMBER_FORMAT' }]);
    expect(JSON.stringify(error)).not.toContain('PRIVATE');
  });
  it('never exposes foreign resource metadata on a scope refusal', async () => {
    const path = '/api/v1/ingestion-management/csv/preview';
    const pending = firstValueFrom(adapter.ingestionManagement(session, 2, 'POST', path, {})).catch(e => e);
    http.expectOne(origin + path).flush({ detail: { code: 'INGESTION_SENSOR_NOT_AUTHORIZED', company: 'PRIVATE' } },
      { status: 403, statusText: 'refused' });
    const error = await pending as HttpErrorResponse;
    expect((error as HttpErrorResponse).status).toBe(403);
    expect(error.error).toEqual({ code: 'INGESTION_SENSOR_NOT_AUTHORIZED' });
    expect(JSON.stringify(error)).not.toContain('PRIVATE');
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
