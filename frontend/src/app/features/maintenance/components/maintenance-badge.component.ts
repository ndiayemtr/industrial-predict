import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { MaintenanceStatus, MaintenancePriority } from '../models/maintenance.model';

@Component({selector:'app-maintenance-badge',standalone:true,changeDetection:ChangeDetectionStrategy.OnPush,
 template:`<span class="badge" [class]="'badge tone-'+tone()">{{ label() }}</span>`,
 styleUrl:'./maintenance-badge.component.scss'})
export class MaintenanceBadgeComponent {
 readonly kind=input.required<'status'|'priority'>();
 readonly value=input.required<MaintenanceStatus|MaintenancePriority>();
 readonly label=computed(()=>({planned:'Planifiée',in_progress:'En cours',completed:'Terminée',cancelled:'Annulée',low:'Basse',medium:'Moyenne',high:'Haute',critical:'Critique'})[this.value()]);
 readonly tone=computed(()=>{
  const tones:Partial<Record<MaintenanceStatus|MaintenancePriority,string>>=this.kind()==='status'
   ?{planned:'info',in_progress:'warning',completed:'success',cancelled:'basic'}
   :{low:'basic',medium:'info',high:'warning',critical:'danger'};
  return tones[this.value()]??'basic';
 });
}
