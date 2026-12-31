import { TestBed,ComponentFixture } from '@angular/core/testing';
import { signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { NbToastrService } from '@nebular/theme';
import { of,Subject,throwError } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { MaintenanceExecutionComponent } from './maintenance-execution.component';
import { executionPlanned as unassigned,executionStarted,executionCompleted,assigneePage } from '../models/maintenance-execution.fixture';
import { ExecutionView } from '../models/maintenance-execution.model';
import { MaintenanceRead } from '../models/maintenance.model';
const executionPlanned:ExecutionView={...unassigned,assignments:[{version:1,assignee_user_id:23,assignee_label:'technician@example.test',actor_user_id:17,actor_label:'admin@example.test',assigned_at:'2026-12-08T11:00:00Z'}]};
const record:MaintenanceRead={id:8,equipment_id:4,maintenance_type:'preventive',status:'planned',priority:'low',title:'Intervention synthétique',description:null,failure_code:null,root_cause:null,action_taken:null,technician:null,planned_at:null,started_at:null,completed_at:null,cost:null,downtime_minutes:null,created_at:'2026-12-08T11:00:00Z',updated_at:'2026-12-08T11:00:00Z'};
describe('Execution in the real Maintenance detail',()=>{
 let f:ComponentFixture<MaintenanceExecutionComponent>;const api=vi.fn(),write=signal(true),toast={success:vi.fn()};
 const assign=signal(false),actor=signal(23);
 beforeEach(()=>{
  write.set(true);assign.set(false);actor.set(23);api.mockReset().mockImplementation((c,m,operation)=>of(operation.kind==='assignees'?assigneePage:executionPlanned));toast.success.mockReset();
  TestBed.configureTestingModule({providers:[{provide:NbToastrService,useValue:toast},{provide:ProfessionalAuthService,useValue:{profile:()=>({userId:actor()}),canAssignMaintenance:()=>assign(),canReadMaintenance:()=>true,canExecuteMaintenance:()=>write(),maintenanceExecution:api}}]});
  f=TestBed.createComponent(MaintenanceExecutionComponent);f.componentRef.setInput('maintenance',record);f.componentRef.setInput('companyId',2);f.detectChanges();
 });
 afterEach(()=>f.destroy());const text=()=>f.nativeElement.textContent;
 function start(){const c=f.componentInstance;c.open();c.form.controls.assignee.setValue('23');c.review();f.detectChanges();}
 function inProgress(){api.mockReturnValue(of(executionStarted));f.componentInstance.load();f.detectChanges();}
 it('offers start only for planned writers and fetches candidates on explicit opening',()=>{
  expect(text()).toContain('Démarrer');expect(api).toHaveBeenCalledTimes(1);start();expect(text()).toContain('technician@example.test');
  expect(api.mock.calls.filter(a=>a[2].kind==='write')).toHaveLength(0);f.componentInstance.cancel();write.set(false);f.detectChanges();expect(text()).not.toContain('Démarrer');
 });
 it('confirms only after API success and blocks repeated submissions',()=>{
  start();const pending=new Subject<ExecutionView>();api.mockReturnValueOnce(pending);f.componentInstance.confirm();f.componentInstance.confirm();
  expect(toast.success).not.toHaveBeenCalled();expect(api.mock.calls.filter(a=>a[2].kind==='write')).toHaveLength(1);
  pending.next(executionStarted);f.detectChanges();expect(toast.success).toHaveBeenCalledTimes(1);expect(text()).toContain('En cours');
 });
 it('validates closure fields, preserves zero and shows read-only results/history',()=>{
  inProgress();const c=f.componentInstance;c.open();expect(c.command()).toBeNull();
  c.form.patchValue({completion_report:'Contrôle terminé',action_taken:'Nettoyage effectué',outcome:'RESOLVED',cost:'0',downtime_minutes:'0'});c.review();f.detectChanges();
  expect(c.draft()).toMatchObject({action:'COMPLETE',cost:0,downtime_minutes:0});api.mockReturnValueOnce(of(executionCompleted));c.confirm();f.detectChanges();
  expect(text()).toContain('Résolu');expect(text()).toContain('2 événement(s)');expect(text()).toContain('Terminé');expect(f.nativeElement.querySelector('form')).toBeNull();expect(text()).not.toContain('Clôturer l’intervention');
 });
 it.each([409,403,503])('shows HTTP %s and never repeats the write or claims success',status=>{
  start();api.mockReturnValueOnce(throwError(()=>new HttpErrorResponse({status})));f.componentInstance.confirm();f.detectChanges();
  expect(text()).toContain(status===409?'suivi a changé':status===403?'non autorisé':'non confirmée');expect(f.componentInstance.view()).toBeNull();expect(toast.success).not.toHaveBeenCalled();
  expect(api.mock.calls.filter(a=>a[2].kind==='write')).toHaveLength(1);
 });
 it('keeps legacy and cancelled states read-only without inventing history',()=>{
  api.mockReturnValue(of({...executionPlanned,status:'in_progress'}));f.componentInstance.load();f.detectChanges();expect(text()).toContain('historique');expect(f.componentInstance.canComplete()).toBe(false);
  api.mockReturnValue(of({...executionPlanned,status:'cancelled'}));f.componentInstance.load();f.detectChanges();expect(text()).toContain('État terminal');expect(text()).not.toContain('Démarrer');
 });
 it('discards late responses after changing intervention/company',()=>{
  start();const pending=new Subject<ExecutionView>();api.mockReturnValueOnce(pending);f.componentInstance.confirm();
  api.mockReturnValue(of({...executionPlanned,maintenance_id:9}));f.componentRef.setInput('maintenance',{...record,id:9});f.detectChanges();pending.next(executionStarted);f.detectChanges();expect(toast.success).not.toHaveBeenCalled();expect(f.componentInstance.view()?.maintenance_id).toBe(9);
 });
 it('keeps single-page candidates compact, and allows navigating forwards and backwards',()=>{
  const c=f.componentInstance;assign.set(true);f.detectChanges();c.open(true);f.detectChanges();expect(f.nativeElement.querySelector('.candidate-pagination')).toBeNull();
  api.mockReturnValueOnce(of({...assigneePage,has_more:true}));c.loadAssignees(1);f.detectChanges();expect(f.nativeElement.querySelector('.candidate-pagination')).not.toBeNull();
  api.mockReturnValueOnce(of({...assigneePage,page:2}));c.loadAssignees(2);f.detectChanges();expect(c.assignees()?.page).toBe(2);expect(c.form.controls.assignee.value).toBe('');
  const buttons=f.nativeElement.querySelectorAll('.candidate-pagination button');expect(buttons[0].disabled).toBe(false);expect(buttons[1].disabled).toBe(true);
  api.mockReturnValueOnce(of({...assigneePage,has_more:true}));buttons[0].click();f.detectChanges();expect(api.mock.lastCall?.[2]).toEqual({kind:'assignees',page:1});
 });
 it('shows field-specific accessible validation and Unicode-aware counters',()=>{
  inProgress();const c=f.componentInstance;c.open();c.form.patchValue({completion_report:' ',action_taken:'x'.repeat(5001),outcome:'',cost:'25 00',downtime_minutes:'-2'});c.review();f.detectChanges();
  expect(c.draft()).toBeNull();expect(f.nativeElement.querySelector('#report-error').textContent).toContain('obligatoire');
  expect(f.nativeElement.querySelector('#actions-error').textContent).toContain('5 000');expect(f.nativeElement.querySelector('#cost-error').textContent).toContain('trois chiffres');
  expect(f.nativeElement.querySelector('#downtime-error').textContent).toContain('entier');expect(f.nativeElement.querySelectorAll('[aria-invalid="true"]')).toHaveLength(5);
  c.form.controls.completion_report.setValue('🔧');f.detectChanges();expect(f.nativeElement.querySelector('#report-count').textContent).toContain('1 / 5 000');
 });
 it('reviews the complete closure with formatted values and writes normalized cost only after confirmation',()=>{
  inProgress();const c=f.componentInstance;c.open();c.form.patchValue({completion_report:'Investigation à poursuivre',action_taken:'Inspection effectuée',outcome:'UNRESOLVED',cost:'25\u202f000.123456',downtime_minutes:'120'});c.review();f.detectChanges();
  expect(c.draft()).toMatchObject({cost:25000.123456,outcome:'UNRESOLVED'});expect(text()).toContain('25\u202f000,123456');expect(text()).toContain('120 min');expect(text()).toContain('Non résolu');expect(text()).toContain('ne sera pas clôturée automatiquement');
  expect(api.mock.calls.filter(a=>a[2].kind==='write')).toHaveLength(0);const pending=new Subject<ExecutionView>();api.mockReturnValueOnce(pending);c.confirm();expect(toast.success).not.toHaveBeenCalled();
  expect(api.mock.lastCall?.[2].body.cost).toBe(25000.123456);expect(api.mock.lastCall?.[2].body.outcome).toBe('UNRESOLVED');
 });
 it('keeps explicit start review actions and a single confirmed toast without inline duplication',()=>{
  start();expect(text()).toContain('Intervention #8');expect(text()).toContain('Confirmer le démarrage');expect(text()).toContain('Modifier');expect(text()).toContain('Annuler');
  api.mockReturnValueOnce(of(executionStarted));f.componentInstance.confirm();f.detectChanges();expect(toast.success).toHaveBeenCalledExactlyOnceWith('Intervention démarrée.','Maintenance');
  expect(text()).not.toContain('Intervention démarrée.');
 });

 it('shows seconds in execution and timeline, preserving exact UTC instants in closed technical details',()=>{
  api.mockReturnValue(of(executionCompleted));f.componentInstance.load();f.detectChanges();
  const times=[...f.nativeElement.querySelectorAll('time')] as HTMLTimeElement[];
  expect(times.length).toBe(4);for(const time of times){expect(time.textContent).not.toContain('.123456');expect(time.textContent).toContain('UTC');expect(time.getAttribute('datetime')).toContain('.123456Z');}
  const details=f.nativeElement.querySelector('.execution-source') as HTMLDetailsElement;expect(details.open).toBe(false);expect(details.textContent).toContain(executionCompleted.completed_at);
  details.querySelector('summary')!.click();expect(details.open).toBe(true);expect(details.querySelectorAll('code')).toHaveLength(4);
 });

 it('separates administrator assignment from own execution and denies acting for another user',()=>{
  const c=f.componentInstance;actor.set(17);assign.set(true);f.detectChanges();
  expect(c.canAssign()).toBe(true);expect(c.canStart()).toBe(false);expect(c.canComplete()).toBe(false);
  c.open(true);c.form.controls.assignee.setValue('23');c.review();
  expect(c.draft()).toMatchObject({action:'ASSIGN',expected_version:1,assignee_user_id:23});
  c.cancel();actor.set(23);assign.set(false);f.detectChanges();
  expect(c.canAssign()).toBe(false);expect(c.canStart()).toBe(true);c.open();
  expect(f.nativeElement.querySelector('#execution-assignee')).toBeNull();
  inProgress();actor.set(17);f.detectChanges();expect(c.canComplete()).toBe(false);
 });

});
