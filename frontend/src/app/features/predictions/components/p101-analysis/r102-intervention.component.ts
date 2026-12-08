import { MaintenanceBadgeComponent } from '../../../maintenance/components/maintenance-badge.component';
import { formatMeasurementUtc, measurementInstant } from '../../../measurements/utils/measurement-time';
import { Component, ChangeDetectionStrategy, computed, effect, inject, input, signal, untracked, OnDestroy } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { NbCardModule, NbToastrService } from '@nebular/theme';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { R102Record } from '../../models/r102-history.model';
import { InterventionView, InterventionCommand, interventionText, validateInterventionCommand } from '../../models/r102-intervention.model';
import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { IconComponent } from '../../../../shared/ui/icon/icon.component';

@Component({selector:'app-r102-intervention',standalone:true,changeDetection:ChangeDetectionStrategy.OnPush,
  imports:[MaintenanceBadgeComponent,ReactiveFormsModule,RouterLink,NbCardModule,UserIdentityPipe,IconComponent],
  templateUrl:'./r102-intervention.component.html',styleUrl:'./r102-intervention.component.scss'})
export class R102InterventionComponent implements OnDestroy {
  readonly record=input.required<R102Record>();
  readonly trackingVersion=input.required<number>();
  private readonly auth=inject(ProfessionalAuthService);
  private readonly toast=inject(NbToastrService,{optional:true});
  readonly useToast=!!this.toast;
  readonly view=signal<InterventionView|null>(null);
  readonly loading=signal(false);readonly saving=signal(false);readonly editing=signal(false);
  readonly error=signal('');readonly notice=signal('');readonly draft=signal<InterventionCommand|null>(null);
  readonly writable=computed(()=>this.auth.canTakeR102(this.record().company_id));
  readonly readable=computed(()=>this.auth.canReadR102(this.record().company_id));
  readonly formatTime=formatMeasurementUtc;
  readonly types={preventive:'Préventive',corrective:'Corrective',predictive:'Prédictive'};
  readonly priorities={low:'Basse',medium:'Moyenne',high:'Haute',critical:'Critique'};
  readonly statuses={planned:'Planifiée',in_progress:'En cours',completed:'Terminée',cancelled:'Annulée'};
  readonly form=new FormGroup({title:new FormControl('',{nonNullable:true}),
    maintenance_type:new FormControl('',{nonNullable:true}),priority:new FormControl('',{nonNullable:true}),
    description:new FormControl('',{nonNullable:true}),planned_at:new FormControl('',{nonNullable:true})});
  private epoch=0;private requests=new Subscription();
  constructor(){effect(()=>{this.record();this.trackingVersion();this.writable();this.readable();untracked(()=>{
    this.epoch++;this.requests.unsubscribe();this.requests=new Subscription();this.view.set(null);
    this.loading.set(false);this.saving.set(false);this.editing.set(false);this.draft.set(null);
    this.error.set('');this.notice.set('');this.form.reset();if(this.readable())this.load();
  });});}
  canCreate():boolean {const v=this.view();return !!v&&v.decision_status==='ACTION_REQUIRED'
    &&v.tracking_version===this.trackingVersion()&&!v.intervention&&this.writable()&&!this.loading()&&!this.saving();}
  load():void {
    if(!this.readable()||this.loading()||this.saving())return;
    const r=this.record(),epoch=this.epoch;this.loading.set(true);this.view.set(null);
    if(!this.auth.r102Intervention){this.loading.set(false);this.error.set('Création d’intervention indisponible.');return;}
    this.requests.add(this.auth.r102Intervention(r.company_id,r.equipment_id,r.id,{kind:'read'}).subscribe({
      next:value=>{if(epoch!==this.epoch)return;this.loading.set(false);
        if(value.source_synthetic!==r.synthetic||value.tracking_version!==this.trackingVersion()){
          this.error.set('Le suivi a changé. Rechargez le détail de la recommandation.');return;}
        this.view.set(value);},
      error:error=>{if(epoch===this.epoch){this.loading.set(false);this.error.set(this.message(error));}},
    }));
  }
  private message(error:unknown):string {
    const status=error instanceof HttpErrorResponse?error.status:0;
    return status===401?'Session expirée. Reconnectez-vous.':status===403?'Création non autorisée dans cette entreprise.'
      :status===503||status===404?'Intervention indisponible. Aucune création confirmée.'
      :'Création non confirmée. Rechargez le lien avant de réessayer.';
  }
  open():void {if(!this.canCreate())return;this.error.set('');this.notice.set('');
    this.form.reset({title:this.record().snapshot.recommendation?.title??'',maintenance_type:'',priority:'',description:'',planned_at:''});
    this.draft.set(null);this.editing.set(true);}
  cancel():void {if(this.saving())return;this.editing.set(false);this.draft.set(null);}
  command():InterventionCommand|null {
    try {
      const value=this.form.getRawValue(),kind=value.maintenance_type,priority=value.priority;
      if(kind!=='preventive'&&kind!=='corrective'&&kind!=='predictive')return null;
      if(priority!=='low'&&priority!=='medium'&&priority!=='high'&&priority!=='critical')return null;
      const title=interventionText(value.title,255);if(!title)return null;
      const body:InterventionCommand={expected_tracking_version:this.trackingVersion(),title,maintenance_type:kind,
        priority,description:interventionText(value.description,2000,true),
        planned_at:value.planned_at?(value.planned_at.length===16?value.planned_at+':00Z':value.planned_at+'Z'):null};
      validateInterventionCommand(body);return body;
    }catch{return null;}
  }
  fieldError(field:'title'|'maintenance_type'|'priority'|'description'|'planned_at'):string {
    const control=this.form.controls[field];if(!control.touched&&!control.dirty)return '';
    const value=control.value;
    try {
      if(field==='title'&&!interventionText(value,255))return 'Saisissez le titre de l’intervention.';
      if(field==='description')interventionText(value,2000,true);
      if(field==='maintenance_type'&&!['preventive','corrective','predictive'].includes(value))return 'Sélectionnez un type d’intervention.';
      if(field==='priority'&&!['low','medium','high','critical'].includes(value))return 'Évaluez et sélectionnez une priorité.';
      if(field==='planned_at'&&value)measurementInstant(value+(value.length===16?':00Z':'Z'));
    } catch {
      return field==='title'?'Le titre doit contenir au plus 255 caractères, sans saut de ligne.'
        :field==='description'?'La description doit contenir au plus 2000 caractères, sans caractère de contrôle invalide.'
        :'Saisissez une date UTC valide (jour, heure et secondes).';
    }
    return '';
  }
  review():void {this.form.markAllAsTouched();if(this.canCreate()){const body=this.command();if(body)this.draft.set(body);}}
  confirm():void {
    const body=this.draft();if(!body||!this.canCreate())return;
    const r=this.record(),epoch=this.epoch;this.saving.set(true);this.error.set('');this.notice.set('');
    this.requests.add(this.auth.r102Intervention(r.company_id,r.equipment_id,r.id,{kind:'create',body}).subscribe({
      next:value=>{if(epoch!==this.epoch)return;this.saving.set(false);this.editing.set(false);this.draft.set(null);
        if(value.source_synthetic!==r.synthetic||value.tracking_version!==this.trackingVersion()||!value.intervention){
          this.error.set('Création non confirmée. Rechargez le lien.');this.view.set(null);return;}
        this.view.set(value);
        this.notice.set('Intervention créée et liée à la recommandation.');this.toast?.success(this.notice(),'Maintenance');},
      error:error=>{if(epoch!==this.epoch)return;this.saving.set(false);this.editing.set(false);this.draft.set(null);
        this.error.set(error instanceof HttpErrorResponse&&error.status===409
          ?'Une intervention existe déjà ou le suivi a changé. Relecture du lien ; aucune nouvelle création confirmée.'
          :this.message(error));this.load();},
    }));
  }
  retry():void {this.error.set('');this.load();}
  ngOnDestroy():void {this.epoch++;this.requests.unsubscribe();}
}
