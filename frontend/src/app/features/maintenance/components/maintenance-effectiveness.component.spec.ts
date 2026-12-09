import { TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { Subject,of,throwError } from 'rxjs';
import { HttpErrorResponse } from '@angular/common/http';
import { NbToastrService } from '@nebular/theme';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { MaintenanceEffectivenessComponent } from './maintenance-effectiveness.component';
import { effectivenessFixture } from '../models/maintenance-effectiveness.fixture';
import { effectivenessLabels,EffectivenessView } from '../models/maintenance-effectiveness.model';
import { executionCompleted } from '../models/maintenance-execution.fixture';
import { MaintenanceRead } from '../models/maintenance.model';

describe('Integrated maintenance effectiveness',()=>{
  let write=signal(true),read=signal(true),rows:EffectivenessView[],api:ReturnType<typeof vi.fn>,toast:{success:ReturnType<typeof vi.fn>};
  beforeEach(()=>{
    write=signal(true);read=signal(true);rows=[effectivenessFixture()];toast={success:vi.fn()};
    api=vi.fn((_company,_mid,op)=>op.kind==='history'?of({items:rows,page:op.page,has_more:false}):of(rows[0]));
    TestBed.configureTestingModule({providers:[{provide:NbToastrService,useValue:toast},{provide:ProfessionalAuthService,useValue:{canReadEffectiveness:()=>read(),canEvaluateEffectiveness:()=>write(),maintenanceEffectiveness:api,maintenanceExecution:()=>of(executionCompleted)}}]});
  });
  async function mount(){const f=TestBed.createComponent(MaintenanceEffectivenessComponent);f.componentRef.setInput('companyId',2);f.componentRef.setInput('maintenance',{id:8,equipment_id:4,status:'completed'} as MaintenanceRead);f.autoDetectChanges();await f.whenStable();return f;}
  for(const state of Object.keys(effectivenessLabels) as (keyof typeof effectivenessLabels)[])it(`renders ${state} separately from declared outcome`,async()=>{
    rows=[effectivenessFixture(state)];const f=await mount();const text=f.nativeElement.textContent;
    expect(text).toContain('Résultat déclaré');expect(text).toContain('Résolu');expect(text).toContain('Résultat observé');expect(text).toContain(effectivenessLabels[state]);expect(text).toContain('Historique des évaluations');expect(text).toContain('operator@example.test');
  });
  it('sends actual windows and never toasts success for insufficient data',async()=>{
    rows=[effectivenessFixture('INSUFFICIENT_DATA')];const f=await mount();f.componentInstance.form.controls.before.setValue(48);f.componentInstance.evaluate();await f.whenStable();
    expect(api).toHaveBeenCalledWith(2,8,{kind:'evaluate',body:{expected_version:2,before_hours:48,after_hours:72}});expect(toast.success).not.toHaveBeenCalled();expect(f.nativeElement.textContent).toContain('données insuffisantes pour conclure');
  });
  it('shows missing data, loading and retryable errors',async()=>{
    rows=[];const f=await mount();expect(f.nativeElement.textContent).toContain('Aucune évaluation enregistrée');
    const pending=new Subject<unknown>();api.mockReturnValue(pending);f.componentInstance.load();await f.whenStable();expect(f.nativeElement.textContent).toContain('Chargement des évaluations');pending.error(new HttpErrorResponse({status:503}));await f.whenStable();expect(f.nativeElement.textContent).toContain('indisponible');
  });
  it('hides unauthorized actions and clears results after permission removal',async()=>{
    const f=await mount();write.set(false);await f.whenStable();expect(f.nativeElement.textContent).not.toContain('Évaluer l’efficacité');read.set(false);await f.whenStable();expect(f.nativeElement.textContent).not.toContain('operator@example.test');
  });
  it('does not retry a conflict or accept stale company responses',async()=>{
    const f=await mount();api.mockReturnValue(throwError(()=>new HttpErrorResponse({status:409})));const before=api.mock.calls.length;f.componentInstance.evaluate();await f.whenStable();expect(api.mock.calls.length).toBe(before+1);expect(f.nativeElement.textContent).toContain('Conflit');expect(toast.success).not.toHaveBeenCalled();
    const pending=new Subject<unknown>();api.mockReturnValue(pending);f.componentInstance.load();f.componentRef.setInput('companyId',3);await f.whenStable();pending.next({items:[effectivenessFixture()],page:1,has_more:false});pending.complete();await f.whenStable();expect(f.componentInstance.selected()).toBeNull();
  });
  it('opens an evaluation through its actual detail operation',async()=>{const f=await mount();f.componentInstance.detail(1);await f.whenStable();expect(api).toHaveBeenCalledWith(2,8,{kind:'detail',id:1});expect(f.nativeElement.textContent).toContain('Sources et preuves conservées');});

  it('keeps details closed initially, including the latest evaluation',async()=>{
    const f=await mount();expect(f.componentInstance.selected()).toBeNull();expect(f.componentInstance.openId()).toBeNull();
    const button=f.nativeElement.querySelector('.detail-toggle') as HTMLButtonElement;
    expect(button.textContent).toContain('Consulter le détail');expect(button.getAttribute('aria-expanded')).toBe('false');expect(f.nativeElement.querySelector('.evaluation-detail')).toBeNull();
    expect(api.mock.calls.filter(c=>c[2].kind==='detail')).toHaveLength(0);
  });
  it('perceptibly opens and closes the latest entry and restores keyboard focus',async()=>{
    const f=await mount();const trigger=f.nativeElement.querySelector('.detail-toggle') as HTMLButtonElement;trigger.focus();trigger.click();await f.whenStable();
    expect(trigger.getAttribute('aria-expanded')).toBe('true');expect(f.nativeElement.querySelector('.is-selected')).not.toBeNull();
    const region=f.nativeElement.querySelector('.evaluation-detail') as HTMLElement;
    expect(region.id).toBe(trigger.getAttribute('aria-controls'));expect(region.textContent).toContain('Détail de l’évaluation n°1');expect(region.textContent).toContain('09/12/2026');
    const close=region.querySelector('.actions button') as HTMLButtonElement;close.click();await f.whenStable();
    expect(f.nativeElement.querySelector('.evaluation-detail')).toBeNull();expect(trigger.getAttribute('aria-expanded')).toBe('false');expect(document.activeElement).toBe(trigger);
  });
  it('reads the chosen evidence inline and keeps the latest summary independent',async()=>{
    const older=effectivenessFixture('INEFFECTIVE');older.id=91;older.sequence=2;older.evaluated_at='2026-12-08T12:00:00Z';older.evidence_sha256='b'.repeat(64);
    const latest=effectivenessFixture('INSUFFICIENT_DATA');latest.id=92;latest.sequence=3;rows=[latest,older];
    api.mockImplementation((_c,_m,op)=>op.kind==='history'?of({items:rows,page:op.page,has_more:false}):of(rows.find(v=>v.id===op.id)));
    const f=await mount();const buttons=f.nativeElement.querySelectorAll('.detail-toggle') as NodeListOf<HTMLButtonElement>;buttons[1].click();await f.whenStable();
    const region=f.nativeElement.querySelector('.evaluation-detail') as HTMLElement;
    expect(region.textContent).toContain('Détail de l’évaluation n°2');expect(region.textContent).toContain('08/12/2026');expect(region.textContent).toContain('b'.repeat(64));expect(region.textContent).not.toContain('a'.repeat(64));
    expect(f.nativeElement.querySelector('.outcomes').textContent).toContain('Dernière évaluation n°3');expect(f.nativeElement.querySelector('.outcomes').textContent).toContain('Données insuffisantes');
    const sources=region.querySelector('.evaluation-evidence') as HTMLDetailsElement;(sources.querySelector('summary') as HTMLElement).click();await f.whenStable();expect(sources.open).toBe(true);
    const raw=sources.querySelector('.raw-evidence') as HTMLDetailsElement;(raw.querySelector('summary') as HTMLElement).click();await f.whenStable();expect(raw.open).toBe(true);expect(raw.textContent).toContain('INEFFECTIVE');
    buttons[1].click();await f.whenStable();expect(f.nativeElement.querySelector('.evaluation-detail')).toBeNull();
  });
  it('renders actor, UTC time, observed badge and total in the vertical timeline',async()=>{
    rows=[{...effectivenessFixture('INSUFFICIENT_DATA'),id:42,sequence:23}];const f=await mount();
    expect(f.nativeElement.querySelector('.timeline .event-icon app-icon')).not.toBeNull();expect(f.nativeElement.querySelector('.event-actor').textContent).toContain('operator@example.test');expect(f.nativeElement.querySelector('.timeline time').getAttribute('datetime')).toBe(rows[0].evaluated_at);
    expect(f.nativeElement.querySelector('.timeline .tone-warning').textContent).toContain('Données insuffisantes');expect(f.nativeElement.querySelector('.event-count').textContent).toContain('23');
    expect(f.nativeElement.querySelector('.outcomes .tone-success').textContent).toBe('Résolu');
  });
  it('shows row-specific loading and errors, then retries only that detail',async()=>{
    const f=await mount();const pending=new Subject<unknown>();api.mockReturnValueOnce(pending);f.componentInstance.detail(1);await f.whenStable();
    expect(f.nativeElement.querySelector('.evaluation-detail').textContent).toContain('Chargement du détail de l’évaluation n°1');expect(f.nativeElement.querySelector('.evaluation-detail').getAttribute('aria-busy')).toBe('true');
    pending.error(new HttpErrorResponse({status:503}));await f.whenStable();expect(f.nativeElement.querySelector('.evaluation-detail').textContent).toContain('Détail non disponible');expect(f.componentInstance.history()?.items).toHaveLength(1);
    const count=api.mock.calls.length;const retry=f.nativeElement.querySelector('app-error-state button') as HTMLButtonElement;retry.click();await f.whenStable();
    expect(api.mock.calls.length).toBe(count+1);expect(api.mock.calls.at(-1)?.[2]).toEqual({kind:'detail',id:1});expect(f.componentInstance.selected()?.id).toBe(1);
  });
  it('cancels a closed detail and ignores late data after another selection',async()=>{
    rows=[{...effectivenessFixture(),id:2,sequence:2},effectivenessFixture()];const f=await mount();const old=new Subject<unknown>();api.mockReturnValueOnce(old);
    f.componentInstance.detail(2);f.componentInstance.closeDetail();api.mockReturnValueOnce(of(rows[1]));f.componentInstance.detail(1);old.next(rows[0]);await f.whenStable();
    expect(f.componentInstance.selected()?.id).toBe(1);expect(f.componentInstance.openId()).toBe(1);
  });
  it('preserves server page, sort and known total on refresh and pagination',async()=>{
    const newest={...effectivenessFixture(),id:25,sequence:25};const second={...effectivenessFixture(),id:5,sequence:5};
    api.mockImplementation((_c,_m,op)=>of({items:op.page===1?[newest]:[second],page:op.page,has_more:op.page===1}));
    const f=await mount();const next=f.nativeElement.querySelector('.history-pagination button:last-child') as HTMLButtonElement;next.click();await f.whenStable();
    expect(f.componentInstance.history()?.page).toBe(2);expect(f.componentInstance.total()).toBe(25);expect(f.componentInstance.latest()?.id).toBe(25);
    const refresh=f.nativeElement.querySelector('.panel-header button') as HTMLButtonElement;refresh.click();await f.whenStable();expect(api.mock.calls.at(-1)?.[2]).toEqual({kind:'history',page:2});
    expect(f.nativeElement.querySelector('.event-count').textContent).toContain('25');expect(f.nativeElement.querySelector('.event-heading').textContent).toContain('n°5');
  });
  it('adds a new evaluation, reloads the full history and opens its own detail',async()=>{
    const first=effectivenessFixture('INSUFFICIENT_DATA');const previous={...first,id:2,sequence:2};const created={...first,id:14,sequence:3};rows=[previous,first];
    api.mockImplementation((_c,_m,op)=>{
      if(op.kind==='history')return of({items:rows,page:op.page,has_more:false});
      if(op.kind==='evaluate'){rows=[created,...rows];return of(created);}
      return of(rows.find(v=>v.id===op.id));
    });
    const f=await mount();f.componentInstance.evaluate();await f.whenStable();
    expect(f.componentInstance.history()?.items.map(v=>v.id)).toEqual([14,2,1]);expect(f.componentInstance.total()).toBe(3);expect(f.componentInstance.selected()?.id).toBe(14);expect(f.nativeElement.querySelector('.evaluation-detail').textContent).toContain('Détail de l’évaluation n°3');expect(toast.success).not.toHaveBeenCalled();
  });
  it('blocks duplicate submissions while pending and uses primary/secondary icons',async()=>{
    const f=await mount();const pending=new Subject<unknown>();api.mockReturnValueOnce(pending);const before=api.mock.calls.length;f.componentInstance.evaluate();f.componentInstance.evaluate();await f.whenStable();
    expect(api.mock.calls.length).toBe(before+1);expect(f.componentInstance.saving()).toBe(true);
    const submit=f.nativeElement.querySelector('button[type=submit]') as HTMLButtonElement;expect(submit.disabled).toBe(true);expect(submit.classList.contains('primary-button')).toBe(true);expect(submit.querySelector('app-icon')).not.toBeNull();
    const refresh=f.nativeElement.querySelector('.panel-header button') as HTMLButtonElement;expect(refresh.classList.contains('secondary-button')).toBe(true);expect(refresh.classList.contains('refresh-button')).toBe(false);expect(refresh.querySelector('app-icon')).not.toBeNull();
    pending.error(new HttpErrorResponse({status:503}));await f.whenStable();expect(f.componentInstance.saving()).toBe(false);expect(toast.success).not.toHaveBeenCalled();
  });
  it('renders declared unresolved with the danger badge',async()=>{
    const auth=TestBed.inject(ProfessionalAuthService);vi.spyOn(auth,'maintenanceExecution').mockReturnValue(of({...executionCompleted,outcome:'UNRESOLVED'}));
    const f=await mount();expect(f.nativeElement.querySelector('.outcomes .tone-danger')?.textContent).toBe('Non résolu');
  });
});
