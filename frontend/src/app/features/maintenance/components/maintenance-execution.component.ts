import { ChangeDetectionStrategy,Component,computed,effect,inject,input,output,signal,untracked,OnDestroy } from '@angular/core';
import { FormControl,FormGroup,ReactiveFormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';
import { HttpErrorResponse } from '@angular/common/http';
import { NbToastrService } from '@nebular/theme';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { MaintenanceRead } from '../models/maintenance.model';
import { ExecutionView,AssigneePage,ExecutionCommand,validateExecutionCommand } from '../models/maintenance-execution.model';
import { interventionText } from '../../predictions/models/r102-intervention.model';
import { MaintenanceBadgeComponent } from './maintenance-badge.component';
import { UserIdentityPipe } from '../../../shared/identity/user-identity.pipe';
import { IconComponent } from '../../../shared/ui/icon/icon.component';
import { maintenanceAmount,maintenanceMinutes,maintenanceTime,parseMaintenanceCost } from '../utils/maintenance-presentation';

@Component({selector:'app-maintenance-execution',standalone:true,imports:[ReactiveFormsModule,MaintenanceBadgeComponent,UserIdentityPipe,IconComponent],
 templateUrl:'./maintenance-execution.component.html',styleUrl:'./maintenance-execution.component.scss',changeDetection:ChangeDetectionStrategy.OnPush})
export class MaintenanceExecutionComponent implements OnDestroy {
 readonly maintenance=input.required<MaintenanceRead>();readonly companyId=input.required<number>();readonly changed=output<void>();
 private readonly auth=inject(ProfessionalAuthService);private readonly toast=inject(NbToastrService,{optional:true});
 readonly readable=computed(()=>this.auth.canReadMaintenance(this.companyId()));readonly writable=computed(()=>this.auth.canExecuteMaintenance(this.companyId()));
 readonly assignable=computed(()=>this.auth.canAssignMaintenance(this.companyId()));
 readonly actor=computed(()=>this.auth.profile()?.userId);
 readonly latestAssignment=computed(()=>this.view()?.assignments?.at(-1));
 readonly assigning=signal(false);
 readonly useToast=!!this.toast;
 readonly view=signal<ExecutionView|null>(null);readonly assignees=signal<AssigneePage|null>(null);readonly loading=signal(false);readonly candidatesLoading=signal(false);
 readonly saving=signal(false);readonly editing=signal(false);readonly draft=signal<ExecutionCommand|null>(null);readonly error=signal('');readonly notice=signal('');
 readonly formatTime=maintenanceTime;
 readonly amount=maintenanceAmount;readonly minutes=maintenanceMinutes;
 readonly textLength=(value:string)=>Array.from(value).length;
 readonly outcomes={RESOLVED:'Résolu',PARTIALLY_RESOLVED:'Partiellement résolu',UNRESOLVED:'Non résolu'};
 readonly form=new FormGroup({assignee:new FormControl('',{nonNullable:true}),completion_report:new FormControl('',{nonNullable:true}),action_taken:new FormControl('',{nonNullable:true}),outcome:new FormControl('',{nonNullable:true}),downtime_minutes:new FormControl('',{nonNullable:true}),cost:new FormControl('',{nonNullable:true})});
 private epoch=0;private requests=new Subscription();
 constructor(){effect(()=>{this.maintenance();this.companyId();this.readable();this.writable();this.assignable();this.actor();untracked(()=>{
  this.epoch++;this.requests.unsubscribe();this.requests=new Subscription();this.view.set(null);this.assignees.set(null);this.loading.set(false);this.candidatesLoading.set(false);this.saving.set(false);this.editing.set(false);this.draft.set(null);this.error.set('');this.notice.set('');this.form.reset();if(this.readable())this.load();
 });});}
 canAssign():boolean {const v=this.view(),m=this.maintenance();return !!v&&this.assignable()&&!this.loading()&&!this.saving()&&!v.managed&&v.status==='planned'&&m.started_at===null&&m.completed_at===null;}
 canStart():boolean {const v=this.view(),m=this.maintenance();return !!v&&this.writable()&&!this.loading()&&!this.saving()&&v.version===0&&!v.managed&&v.status==='planned'&&this.latestAssignment()?.assignee_user_id===this.actor()&&m.started_at===null&&m.completed_at===null;}
 canComplete():boolean {const v=this.view();return !!v&&this.writable()&&!this.loading()&&!this.saving()&&v.managed&&v.version===1&&v.status==='in_progress'&&v.assignee_user_id===this.actor();}
 load():void {
  if(!this.readable()||this.loading()||this.saving())return;
  const epoch=this.epoch,m=this.maintenance();this.loading.set(true);this.view.set(null);
  this.requests.add(this.auth.maintenanceExecution(this.companyId(),m.id,{kind:'read'}).subscribe({next:value=>{
   if(epoch!==this.epoch)return;this.loading.set(false);
   if(!('events' in value)||value.equipment_id!==m.equipment_id){this.error.set('Suivi invalide. Rechargez la fiche.');return;}this.view.set(value);
  },error:error=>{if(epoch===this.epoch){this.loading.set(false);this.error.set(this.message(error));}}}));
 }
 open(assignment=false):void {if(!this.canAssign()&&!this.canStart()&&!this.canComplete())return;this.assigning.set(assignment);this.editing.set(true);this.draft.set(null);this.form.reset();this.error.set('');if(assignment&&this.canAssign())this.loadAssignees(1);}
 loadAssignees(page:number):void {
  if(!this.canAssign()||this.candidatesLoading())return;
  const epoch=this.epoch;this.candidatesLoading.set(true);this.assignees.set(null);this.form.controls.assignee.setValue('');
  this.requests.add(this.auth.maintenanceExecution(this.companyId(),this.maintenance().id,{kind:'assignees',page}).subscribe({next:value=>{
   if(epoch!==this.epoch)return;this.candidatesLoading.set(false);if('items' in value)this.assignees.set(value);else this.error.set('Responsables non confirmés.');
  },error:error=>{if(epoch===this.epoch){this.candidatesLoading.set(false);this.error.set(this.message(error));}}}));
 }
 command():ExecutionCommand|null {
  try {
   const f=this.form.getRawValue();let c:ExecutionCommand;
   if(Object.keys(this.validationErrors()).length)return null;
   if(this.assigning()&&this.canAssign()){
    if(!/^[1-9][0-9]*$/.test(f.assignee)||!this.assignees()?.items.some(x=>x.user_id===Number(f.assignee)))return null;
    c={action:'ASSIGN',expected_version:this.latestAssignment()?.version??0,assignee_user_id:Number(f.assignee)};
   }else if(this.canStart()){
    c={action:'START',expected_version:0,assignee_user_id:this.actor()!,expected_assignment_version:this.latestAssignment()!.version};
   }else if(this.canComplete()){
    const report=interventionText(f.completion_report,5000,true),actions=interventionText(f.action_taken,5000,true);
    if(!report||!actions||!['RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED'].includes(f.outcome))return null;
    const outcome=f.outcome;if(outcome!=='RESOLVED'&&outcome!=='PARTIALLY_RESOLVED'&&outcome!=='UNRESOLVED')return null;
    if(f.downtime_minutes&&!/^\d+$/.test(f.downtime_minutes))return null;

    c={action:'COMPLETE',expected_version:1,completion_report:report,action_taken:actions,outcome,
     downtime_minutes:f.downtime_minutes===''?null:Number(f.downtime_minutes),cost:parseMaintenanceCost(f.cost)};
   }else return null;
   validateExecutionCommand(c);return c;
  }catch{return null;}
 }
 validationErrors():Record<string,string> {
  const f=this.form.getRawValue(),errors:Record<string,string>={};
  if(this.assigning()&&this.canAssign()){
   if(!/^[1-9][0-9]*$/.test(f.assignee)||!this.assignees()?.items.some(x=>x.user_id===Number(f.assignee)))errors['assignee']='Sélectionnez un responsable dans la liste autorisée.';
  }else if(this.canComplete()){
   for(const field of ['completion_report','action_taken'] as const){
    try{if(!interventionText(f[field],5000,true))errors[field]='Ce champ est obligatoire et ne peut pas contenir seulement des espaces.';}
    catch{errors[field]=this.textLength(f[field])>5000?'Limite de 5 000 caractères dépassée.':'Ce texte contient des caractères non autorisés.';}
   }
   if(!['RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED'].includes(f.outcome))errors['outcome']='Sélectionnez le résultat de l’intervention.';
   if(f.downtime_minutes&&(!/^\d+$/.test(f.downtime_minutes)||!Number.isSafeInteger(Number(f.downtime_minutes))||Number(f.downtime_minutes)>2147483647))errors['downtime_minutes']='Indiquez un nombre entier de minutes entre 0 et 2 147 483 647, ou laissez vide.';
   try{parseMaintenanceCost(f.cost);}catch(error){errors['cost']=error instanceof Error?error.message:'Montant invalide.';}
  }
  return errors;
 }
 fieldError(field:keyof typeof this.form.controls):string {
  return this.form.controls[field].touched?(this.validationErrors()[field]??''):'';
 }
 assigneeLabel(id:number):string|null {return this.assignees()?.items.find(p=>p.user_id===id)?.label??null;}
 review():void {this.form.markAllAsTouched();const c=this.command();if(c)this.draft.set(c);}
 cancel():void {if(!this.saving()){this.editing.set(false);this.draft.set(null);}}
 confirm():void {
  const body=this.draft();if(!body||this.saving()||!this.command())return;
  const epoch=this.epoch;this.saving.set(true);this.error.set('');
  this.requests.add(this.auth.maintenanceExecution(this.companyId(),this.maintenance().id,{kind:'write',body}).subscribe({next:value=>{
   if(epoch!==this.epoch)return;this.saving.set(false);this.editing.set(false);this.draft.set(null);
   if(!('events' in value)||(body.action==='ASSIGN'?value.assignments?.at(-1)?.version!==body.expected_version+1:value.version!==body.expected_version+1)||value.equipment_id!==this.maintenance().equipment_id){this.view.set(null);this.error.set('Transition non confirmée. Rechargez la fiche.');return;}
   this.view.set(value);this.notice.set(body.action==='START'?'Intervention démarrée.':'Intervention clôturée.');this.toast?.success(this.notice(),'Maintenance');this.changed.emit();
  },error:error=>{if(epoch===this.epoch){this.saving.set(false);this.editing.set(false);this.draft.set(null);this.view.set(null);this.error.set(this.message(error));}}}));
 }
 reload():void {if(!this.saving())this.changed.emit();}
 private message(error:unknown):string {
  const status=error instanceof HttpErrorResponse?error.status:0;
  return status===409?'Le suivi a changé ou la transition est refusée. Rechargez la fiche avant de réessayer.'
   :status===403?'Action ou responsable non autorisé dans cette entreprise.'
   :status===401?'Session expirée. Reconnectez-vous.'
   :'Suivi indisponible ou opération non confirmée. Rechargez la fiche ; aucune nouvelle tentative automatique.';
 }
 ngOnDestroy():void {this.epoch++;this.requests.unsubscribe();}
}
