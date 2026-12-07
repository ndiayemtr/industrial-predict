import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { Component, ChangeDetectionStrategy, computed, effect, inject, input, signal, untracked, OnDestroy } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { P101AnalysisRequest, P101AnalysisResponse } from '../../models/p101-analysis.model';
import { R102Page, R102Record } from '../../models/r102-history.model';
import { SimulationEquipment } from '../../models/p101-simulation.model';
import { R102TrackingComponent } from './r102-tracking.component';

@Component({selector:'app-r102-history',standalone:true,imports:[UserIdentityPipe,R102TrackingComponent],changeDetection:ChangeDetectionStrategy.OnPush,
  templateUrl:'./r102-history.component.html',styleUrl:'./p101-analysis.component.scss'})
export class R102HistoryComponent implements OnDestroy {
  readonly equipment=input<SimulationEquipment|null>(null);
  readonly outcome=input<P101AnalysisResponse|null>(null);
  readonly analysisRequest=input<P101AnalysisRequest|null>(null);
  private readonly auth=inject(ProfessionalAuthService);
  readonly readable=computed(()=>!!this.equipment() && !!this.auth.canReadR102?.(this.equipment()!.companyId));
  readonly eligible=computed(()=>{
    const e=this.equipment(), r=this.outcome(), request=this.analysisRequest();
    return !!e && !!request && !!this.auth.canRecordR102?.(e.companyId) && r?.status==='COMPUTED'
      && request.company_id===e.companyId && request.site_id===e.siteId && r.equipment_id===e.id
      && r.target_measurement_id===request.target_measurement_id && r.recommendation?.status==='RECOMMENDED'
      && r.recommendation.evidence['sensor_id']===request.sensor_id
      && typeof r.recommendation.evidence['business_sha256']==='string'
      && /^[a-f0-9]{64}$/.test(r.recommendation.evidence['business_sha256']);
  });
  readonly loading=signal(false); readonly saving=signal(false); readonly detailBusy=signal(false);
  readonly history=signal<R102Page|null>(null); readonly detail=signal<R102Record|null>(null);
  readonly notice=signal(''); readonly error=signal(''); readonly historyError=signal('');
  private epoch=0; private subscriptions=new Subscription();
  constructor() {
    effect(()=>{
      this.equipment(); this.outcome(); this.analysisRequest(); this.readable();
      untracked(()=>{
        this.epoch++; this.subscriptions.unsubscribe(); this.subscriptions=new Subscription();
        this.history.set(null);this.detail.set(null);this.loading.set(false);this.saving.set(false);this.detailBusy.set(false);
        this.notice.set('');this.error.set('');this.historyError.set('');
        if(this.readable()) this.load(1);
      });
    });
  }
  private failure(error:unknown):string {
    const status=error instanceof HttpErrorResponse ? error.status : null;
    return status===409 ? 'Résultat non éligible ou devenu obsolète. Relancez P101 avant d’enregistrer.'
      : status===401 ? 'Session expirée. Reconnectez-vous.' : status===403 ? 'Accès refusé dans cette entreprise.'
      : status===503 || status===404 ? 'Persistance indisponible. L’analyse P101/R102 reste utilisable.'
      : 'Opération non confirmée : réponse invalide ou erreur serveur. Vous pouvez consulter l’historique avant de réessayer.';
  }
  load(page:number):void {
    const e=this.equipment(); if(!e || !this.readable() || this.loading())return;
    const epoch=this.epoch;this.loading.set(true);this.historyError.set('');
    this.subscriptions.add(this.auth.r102History(e.companyId,e.id,{kind:'list',page}).subscribe({
      next:value=>{if(epoch!==this.epoch)return;this.loading.set(false);
        if('items' in value)this.history.set(value);else {this.history.set(null);this.historyError.set('Historique invalide.');}},
      error:error=>{if(epoch===this.epoch){this.loading.set(false);this.history.set(null);this.historyError.set(this.failure(error));}},
    }));
  }
  save():void {
    const e=this.equipment(), request=this.analysisRequest(), hash=this.outcome()?.recommendation?.evidence['business_sha256'];
    if(!e || !request || typeof hash!=='string' || !this.eligible() || this.saving() || this.loading() || this.detailBusy())return;
    const epoch=this.epoch;this.saving.set(true);this.notice.set('');this.error.set('');
    this.subscriptions.add(this.auth.r102History(e.companyId,e.id,{kind:'record',body:{analysis:request,expected_business_sha256:hash}}).subscribe({
      next:value=>{if(epoch!==this.epoch)return;this.saving.set(false);
        if(!('created' in value)){this.error.set('Enregistrement non confirmé.');return;}
        this.notice.set(value.created ? `Recommandation enregistrée : #${value.record.id}.` : `Recommandation déjà enregistrée : #${value.record.id}.`);
        this.detail.set(value.record);this.load(1);},
      error:error=>{if(epoch===this.epoch){this.saving.set(false);this.error.set(this.failure(error));}},
    }));
  }
  open(id:number):void {
    const e=this.equipment();if(!e || !this.readable() || this.detailBusy() || this.saving())return;
    const epoch=this.epoch;this.detailBusy.set(true);this.detail.set(null);this.error.set('');
    this.subscriptions.add(this.auth.r102History(e.companyId,e.id,{kind:'detail',id}).subscribe({
      next:value=>{if(epoch!==this.epoch)return;this.detailBusy.set(false);
        if('snapshot' in value)this.detail.set(value);else this.error.set('Détail invalide.');},
      error:error=>{if(epoch===this.epoch){this.detailBusy.set(false);this.error.set(this.failure(error));}},
    }));
  }
  show(value:unknown):string {return JSON.stringify(value);}
  ngOnDestroy():void {this.epoch++;this.subscriptions.unsubscribe();}
}
