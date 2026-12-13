import { authJsonRecord } from '../../../auth/professional-auth.model';
import { ActivatedRoute } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { formatMeasurementUtc } from '../../../measurements/utils/measurement-time';
import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { Component, ChangeDetectionStrategy, computed, effect, inject, input, signal, untracked, OnDestroy, afterRenderEffect, ElementRef, viewChild } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Subscription, map, of } from 'rxjs';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { P101AnalysisRequest, P101AnalysisResponse } from '../../models/p101-analysis.model';
import { R102Page, R102Record } from '../../models/r102-history.model';
import { SimulationEquipment } from '../../models/p101-simulation.model';
import { R102TrackingComponent } from './r102-tracking.component';

@Component({selector:'app-r102-history',standalone:true,imports:[UserIdentityPipe,R102TrackingComponent],changeDetection:ChangeDetectionStrategy.OnPush,
  templateUrl:'./r102-history.component.html',styleUrls:['./p101-analysis.component.scss','./r102-history.component.scss']})
export class R102HistoryComponent implements OnDestroy {
  readonly equipment=input<SimulationEquipment|null>(null);
  readonly outcome=input<P101AnalysisResponse|null>(null);
  readonly analysisRequest=input<P101AnalysisRequest|null>(null);
  private readonly auth=inject(ProfessionalAuthService);
  private readonly route=inject(ActivatedRoute,{optional:true});
  private readonly requested=toSignal(this.route?.queryParamMap.pipe(map(params=>params.get('r102_id')))??of(null),{initialValue:null});
  readonly formatTime=formatMeasurementUtc;
  qualification(record:R102Record):boolean { return record.synthetic&&/^r102-.*pg-qualification-/.test(record.snapshot.provenance_source); }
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
  private readonly detailPanel=viewChild<ElementRef<HTMLElement>>('detailPanel');
  private revealed='';
  requestedRecord(id:number):boolean { return this.requested()===String(id); }
  constructor() {
    afterRenderEffect(()=>{
      const record=this.detail(), panel=this.detailPanel()?.nativeElement;
      if(!record || !panel || !this.requestedRecord(record.id) || !this.readable())return;
      const key=`${this.epoch}:${record.company_id}:${record.id}`;
      if(this.revealed===key)return;
      this.revealed=key;
      panel.focus({preventScroll:true});
      panel.scrollIntoView({block:'start',behavior:globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
    });
    effect(()=>{
      this.equipment(); this.outcome(); this.analysisRequest(); this.readable();const requested=this.requested();
      untracked(()=>{
        this.epoch++; this.subscriptions.unsubscribe(); this.subscriptions=new Subscription();
        this.history.set(null);this.detail.set(null);this.loading.set(false);this.saving.set(false);this.detailBusy.set(false);
        this.notice.set('');this.error.set('');this.historyError.set('');
        if(this.readable()) {
          this.load(1);
          if(requested!==null) {
            if(/^[1-9][0-9]*$/.test(requested)&&Number.isSafeInteger(Number(requested))&&Number(requested)<=2147483647)this.open(Number(requested));
            else this.error.set('Référence de recommandation invalide dans le lien.');
          }
        }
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
  p101Facts(record:R102Record):{label:string;value:string}[] {
    const snapshot=record.snapshot,evidence=snapshot.recommendation?.evidence;
    const details=evidence?.['p101_details'];
    const candidate=authJsonRecord(details)?details['target']:null;
    const asset=authJsonRecord(details)?details['asset']:null;
    const sameAsset=asset===undefined||asset===null||authJsonRecord(asset)&&asset['company_id']===record.company_id
      &&asset['equipment_id']===record.equipment_id&&asset['sensor_id']===record.sensor_id;
    const target=authJsonRecord(candidate)&&candidate['measurement_id']===snapshot.target_measurement_id&&sameAsset?candidate:null;
    const unit=target&&typeof target['unit']==='string'&&target['unit'].trim()
      &&target['unit'].length<=30&&!/[\x00-\x1f\x7f]/.test(target['unit'])?target['unit']:null;
    const number=(value:unknown):string=>typeof value==='number'&&Number.isFinite(value)?String(value):'Non disponible';
    const quantity=(value:unknown):string=>{
      const text=number(value);return text==='Non disponible'?text:unit?`${text} ${unit}`:`${text} (unité non disponible)`;
    };
    const statistics=snapshot.status==='COMPUTED'?snapshot.statistics:null;
    return [
      {label:`Mesure cible #${snapshot.target_measurement_id}`,value:quantity(target?.['value'])},
      {label:'Moyenne de référence',value:quantity(statistics?.mean)},
      {label:'Écart absolu',value:quantity(statistics?.absolute_deviation)},
      {label:'Seuil statistique',value:quantity(statistics?.threshold)},
      {label:'Nombre de références',value:snapshot.status==='COMPUTED'?String(snapshot.reference_ids.length)
        :snapshot.status==='ABSTAINED'?number(snapshot.reference_count):'Non disponible'},
      {label:'Résultat de détection',value:snapshot.status==='COMPUTED'
        ?snapshot.is_alert?'Anomalie statistique détectée':'Aucune anomalie statistique détectée':'Non disponible'},
    ];
  }
  provenanceNature(record:R102Record):string {
    return record.snapshot.synthetic===true?'Données synthétiques de recette'
      :record.snapshot.synthetic===false?'Données déclarées non synthétiques':'Nature non disponible';
  }
  show(value:unknown):string {return JSON.stringify(value,null,2);}
  ngOnDestroy():void {this.epoch++;this.subscriptions.unsubscribe();}
}
