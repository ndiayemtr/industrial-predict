import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { Outcome } from '../models/maintenance-execution.model';
import { MaintenanceStatus, MaintenancePriority } from '../models/maintenance.model';

@Component({selector:'app-maintenance-badge',standalone:true,changeDetection:ChangeDetectionStrategy.OnPush,
 template:`<span class="badge" [class]="'badge tone-'+tone()">{{ label() }}</span>`,
 styleUrl:'./maintenance-badge.component.scss'})
export class MaintenanceBadgeComponent {
 readonly kind=input.required<'status'|'priority'|'outcome'>();
 readonly value=input.required<MaintenanceStatus|MaintenancePriority|Outcome>();
 readonly label=computed(()=>({planned:'Planifiée',in_progress:'En cours',completed:'Terminée',cancelled:'Annulée',low:'Basse',medium:'Moyenne',high:'Haute',critical:'Critique',RESOLVED:'Résolu',PARTIALLY_RESOLVED:'Partiellement résolu',UNRESOLVED:'Non résolu'})[this.value()]);
 readonly tone=computed(()=>{
  const tones:Partial<Record<MaintenanceStatus|MaintenancePriority|Outcome,string>>=this.kind()==='status'
   ?{planned:'warning',in_progress:'info',completed:'success',cancelled:'basic'}
   :this.kind()==='outcome'?{RESOLVED:'success',PARTIALLY_RESOLVED:'warning',UNRESOLVED:'danger'}
   :{low:'basic',medium:'info',high:'warning',critical:'danger'};
  return tones[this.value()]??'basic';
 });
}
