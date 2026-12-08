import { TestBed,ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { NbThemeModule,NbToastrService } from '@nebular/theme';
import { of,Subject,throwError } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { R102InterventionComponent } from './r102-intervention.component';
import { historyRecord } from '../../models/r102-history.fixture';
import { withoutIntervention,withIntervention } from '../../models/r102-intervention.fixture';
import { InterventionView } from '../../models/r102-intervention.model';

describe('Real intervention form in the existing R102 detail',()=>{
  let f:ComponentFixture<R102InterventionComponent>;
  const api=vi.fn(),write=signal(true),toast={success:vi.fn()};
  beforeEach(()=>{
    write.set(true);api.mockReset().mockReturnValue(of(withoutIntervention));toast.success.mockReset();
    TestBed.configureTestingModule({imports:[NbThemeModule.forRoot({name:'default'})],providers:[provideRouter([]),
      {provide:NbToastrService,useValue:toast},{provide:ProfessionalAuthService,useValue:{canReadR102:()=>true,canTakeR102:()=>write(),r102Intervention:api}}]});
    f=TestBed.createComponent(R102InterventionComponent);f.componentRef.setInput('record',historyRecord);f.componentRef.setInput('trackingVersion',1);f.detectChanges();
  });
  afterEach(()=>f.destroy());
  const text=()=>f.nativeElement.textContent;
  function fill(){const c=f.componentInstance;c.open();c.form.setValue({title:'Vérifier le refroidissement',maintenance_type:'preventive',priority:'low',description:'',planned_at:''});c.review();f.detectChanges();}
  it('requires an authoritative lookup, explicit priority and a cancellable review',()=>{
    const c=f.componentInstance;expect(text()).toContain('Créer une intervention');c.open();f.detectChanges();
    expect(c.command()).toBeNull();c.cancel();expect(c.editing()).toBe(false);
    fill();expect(c.draft()).not.toBeNull();expect(text()).toContain('Confirmer la création');
    expect(api).toHaveBeenCalledTimes(1);c.cancel();expect(api).toHaveBeenCalledTimes(1);
  });
  it('provides contextual accessible errors without changing the creation command',()=>{
    const c=f.componentInstance;c.open();c.form.controls.title.setValue('x'.repeat(256));c.form.controls.title.markAsTouched();
    c.form.controls.priority.markAsTouched();f.detectChanges();
    expect(c.fieldError('title')).toContain('255');expect(c.fieldError('priority')).toContain('Évaluez');
    expect(f.nativeElement.querySelector('#intervention-title').getAttribute('aria-invalid')).toBe('true');
    expect(f.nativeElement.querySelector('#priority-help').textContent).toContain('humainement');expect(api).toHaveBeenCalledTimes(1);
  });
  it('structures the confirmation and preserves the precise UTC date and source',()=>{
    fill();const c=f.componentInstance;c.draft.set(null);c.form.controls.planned_at.setValue('2026-12-08T10:11:12');c.review();f.detectChanges();
    expect(text()).toContain('08/12/2026 à 10:11:12 UTC');expect(c.draft()?.planned_at).toBe('2026-12-08T10:11:12Z');
    expect(f.nativeElement.querySelectorAll('.review dl > div')).toHaveLength(8);expect(api).toHaveBeenCalledTimes(1);
    expect(f.nativeElement.querySelector('.review details').hasAttribute('open')).toBe(false);
  });
  it('does not claim creation until the API succeeds and prevents double submissions',()=>{
    fill();const pending=new Subject<InterventionView>();api.mockReturnValueOnce(pending);
    const c=f.componentInstance;c.confirm();c.confirm();f.detectChanges();
    expect(c.saving()).toBe(true);expect(toast.success).not.toHaveBeenCalled();
    expect(api.mock.calls.filter(args=>args[3].kind==='create')).toHaveLength(1);
    pending.next(withIntervention);f.detectChanges();
    expect(text()).toContain('Intervention #71');expect(text()).toContain('actor@example.test');
    expect(toast.success).toHaveBeenCalledTimes(1);expect(text()).not.toContain('Créer une intervention');
    expect(f.nativeElement.querySelector('a').getAttribute('href')).toContain('/maintenance/71');
  });
  it('reconciles a duplicate with GET only and never reports a new creation',()=>{
    fill();api.mockReturnValueOnce(throwError(()=>new HttpErrorResponse({status:409}))).mockReturnValueOnce(of(withIntervention));
    f.componentInstance.confirm();f.detectChanges();
    expect(text()).toContain('existe déjà');expect(text()).toContain('Intervention #71');
    expect(api.mock.calls.filter(args=>args[3].kind==='create')).toHaveLength(1);expect(toast.success).not.toHaveBeenCalled();
  });
  it('keeps readers and incompatible decisions closed',()=>{
    write.set(false);f.detectChanges();expect(text()).not.toContain('Créer une intervention');
    api.mockReturnValue(of({...withoutIntervention,decision_status:'REJECTED'}));f.componentInstance.retry();f.detectChanges();
    expect(f.componentInstance.canCreate()).toBe(false);
  });
  it('does not carry a late create result into another recommendation',()=>{
    fill();const pending=new Subject<InterventionView>();api.mockReturnValueOnce(pending);f.componentInstance.confirm();
    api.mockReturnValue(of({...withoutIntervention,recommendation_id:4}));f.componentRef.setInput('record',{...historyRecord,id:4});f.detectChanges();
    pending.next(withIntervention);f.detectChanges();expect(text()).not.toContain('Intervention #71');expect(toast.success).not.toHaveBeenCalled();
  });
  it('preserves synthetic provenance and does not allow creation after an unavailable lookup',()=>{
    expect(text()).toContain('Source synthétique');api.mockReturnValue(throwError(()=>new HttpErrorResponse({status:503})));
    f.componentInstance.retry();f.detectChanges();expect(text()).toContain('indisponible');expect(f.componentInstance.canCreate()).toBe(false);
  });
});
