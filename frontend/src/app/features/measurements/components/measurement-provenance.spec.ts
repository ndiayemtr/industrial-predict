import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, Subject, throwError } from 'rxjs';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { IngestionApiService } from '../../ingestion/ingestion-api.service';
import { MeasurementProvenanceComponent } from './measurement-provenance.component';
const value = {
  measurement_id: 43,
  company_id: 2,
  documented: true,
  provenance: {
    channel: 'REST_JSON',
    source_id: '00000000-0000-0000-0000-000000000001',
    source_name: 'ING012 TEST ANGULAR',
    source_state: 'REVOKED',
    batch_id: '9c88cbe5-5cf5-4501-bf68-9d077254acbf',
    declared_origin: 'synthetic_test',
    qualification: 'NOT_QUALIFIED',
    received_at: '2026-12-22T12:00:00.123456Z',
  },
};
describe('Read-only authorized measurement provenance', () => {
  let auth: any, api: any;
  beforeEach(() => {
    auth = {
      accessCompany: signal({ companyId: 2 }),
      authenticated: signal(true),
      localEnabled: () => true,
    };
    api = { call: vi.fn(() => of(value)) };
    TestBed.configureTestingModule({
      imports: [MeasurementProvenanceComponent],
      providers: [
        provideRouter([]),
        { provide: ProfessionalAuthService, useValue: auth },
        { provide: IngestionApiService, useValue: api },
      ],
    });
  });
  async function render() {
    const f = TestBed.createComponent(MeasurementProvenanceComponent);
    f.componentRef.setInput('measurementId', 43);
    f.componentRef.setInput('companyId', 2);
    f.detectChanges();
    TestBed.tick();
    await f.whenStable();
    f.detectChanges();
    return f;
  }
  it('renders original provenance after revocation and a bounded contextual receipt link', async () => {
    const f = await render(),
      text = f.nativeElement.textContent;
    expect(text).toContain('ING012 TEST ANGULAR');
    expect(text).toContain('Source révoquée');
    expect(text).toContain('Synthétique (test)');
    expect(text).toContain('NOT_QUALIFIED');
    const href = f.nativeElement.querySelector('a').getAttribute('href');
    const url = new URL(href, 'https://localhost');
    expect(url.pathname).toBe('/data-acquisition');
    expect(url.searchParams.get('company_id')).toBe('2');
    expect(url.searchParams.get('batch_id')).toBe(value.provenance.batch_id);
    expect(url.searchParams.get('tab')).toBe('history');
    expect(api.call).toHaveBeenCalledWith('measurements/43/provenance');
  });
  it('documents a historical absence only after a successful authorized response', async () => {
    api.call.mockReturnValue(of({ ...value, documented: false, provenance: null }));
    const f = await render();
    expect(f.nativeElement.textContent).toContain('Provenance non documentée');
    expect(f.nativeElement.querySelector('a')).toBeNull();
  });
  it('does not turn a 403 or storage failure into an undocumented historical claim', async () => {
    api.call.mockReturnValue(throwError(() => ({ status: 403 })));
    const f = await render();
    expect(f.nativeElement.textContent).toContain('Vos permissions');
    expect(f.nativeElement.textContent).not.toContain('Provenance non documentée');
  });
  it('avoids querying when the actual measurement company differs from the session company', async () => {
    auth.accessCompany.set({ companyId: 1 });
    const f = await render();
    expect(api.call).not.toHaveBeenCalled();
    expect(f.nativeElement.textContent).toContain('ne peut pas être vérifiée');
  });
  it('discards a late response when company context changes', async () => {
    const pending = new Subject<any>();
    api.call.mockReturnValue(pending);
    const f = await render();
    auth.accessCompany.set({ companyId: 1 });
    f.detectChanges();
    TestBed.tick();
    pending.next(value);
    pending.complete();
    f.detectChanges();
    expect(f.nativeElement.textContent).not.toContain('ING012 TEST ANGULAR');
  });
});
