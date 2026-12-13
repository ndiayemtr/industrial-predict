import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Subject, BehaviorSubject, of } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { historyRecord, historyPage } from '../../models/r102-history.fixture';
import { R102Result } from '../../models/r102-history.model';
import { R102HistoryComponent } from './r102-history.component';
import { pendingTracking } from '../../models/r102-tracking.fixture';

describe('R102 explicit recording and history in the P101 panel',()=>{
  let fixture:ComponentFixture<R102HistoryComponent>,component:R102HistoryComponent;
  const params=new BehaviorSubject(convertToParamMap({}));
  const granted=signal(true), readable=signal(true),api=vi.fn();
  const request={company_id:2,site_id:3,sensor_id:5,target_measurement_id:29,cutoff_utc:'2026-11-11T08:00:00Z'};
  beforeEach(()=>{
    Object.defineProperty(HTMLElement.prototype,'scrollIntoView',{configurable:true,writable:true,value:vi.fn()});
    params.next(convertToParamMap({}));granted.set(true);readable.set(true);api.mockReset().mockReturnValue(of(historyPage));
    TestBed.configureTestingModule({providers:[{provide:ActivatedRoute,useValue:{queryParamMap:params.asObservable()}},{provide:ProfessionalAuthService,useValue:{
      canReadR102:()=>readable(),canRecordR102:()=>granted(),r102History:api,
      canTakeR102:()=>granted(),r102Tracking:()=>of(pendingTracking)}}]});
    fixture=TestBed.createComponent(R102HistoryComponent);component=fixture.componentInstance;
    fixture.componentRef.setInput('equipment',{companyId:2,siteId:3,id:4,label:'Groupe'});
    fixture.componentRef.setInput('outcome',historyRecord.snapshot);
    fixture.componentRef.setInput('analysisRequest',request);fixture.detectChanges();
  });
  afterEach(()=>{fixture.destroy();vi.unstubAllGlobals();});
  const text=()=>fixture.nativeElement.textContent;
  it('offers explicit recording only with an eligible result and write grant',()=>{
    expect(text()).toContain('Enregistrer la recommandation');
    granted.set(false);fixture.detectChanges();expect(text()).not.toContain('Enregistrer la recommandation');
    granted.set(true);fixture.componentRef.setInput('outcome',null);fixture.detectChanges();
    expect(text()).not.toContain('Enregistrer la recommandation');
  });
  it.each([true,false])('waits for a confirmed response, then refreshes history (created=%s)',created=>{
    const pending=new Subject<R102Result>();api.mockReturnValueOnce(pending).mockReturnValueOnce(of(historyPage));
    component.save();component.save();fixture.detectChanges();
    expect(component.saving()).toBe(true);expect(component.notice()).toBe('');
    expect(api.mock.calls.filter(args=>args[2].kind==='record')).toHaveLength(1);
    pending.next({created,record:historyRecord});fixture.detectChanges();
    expect(component.saving()).toBe(false);expect(component.notice()).toContain(created?'Recommandation enregistrée':'déjà enregistrée');
    expect(api.mock.calls.at(-1)?.[2]).toEqual({kind:'list',page:1});
    expect(text()).toContain('Vérifier la mesure et le capteur');expect(text()).toContain('Confirmer la mesure cible');
    expect(text()).toContain('Limites');expect(text()).toContain('Provenance');expect(text()).toContain('synthétiques');
  });
  it.each([409,503,403])('never claims success on HTTP %s',status=>{
    const pending=new Subject<R102Result>();api.mockReturnValueOnce(pending);component.save();
    pending.error(new HttpErrorResponse({status}));fixture.detectChanges();
    expect(component.notice()).toBe('');expect(component.error()).not.toBe('');expect(component.saving()).toBe(false);
  });
  it('uses a structured history with readable UTC dates and classifies qualification by declared source, not id',()=>{
    const qualification={...historyRecord,id:1900004101,snapshot:{...historyRecord.snapshot,provenance_source:'r102-4-a-synthetic-pg-qualification-20261207-1900004101'}};
    component.history.set({...historyPage,items:[qualification]});fixture.detectChanges();
    expect(fixture.nativeElement.querySelectorAll('tbody tr')).toHaveLength(1);expect(text()).toContain('qualification PostgreSQL');
    expect(text()).toContain('02/12/2026 à 16:00:00 UTC');expect(api).toHaveBeenCalledTimes(1);
    expect(component.qualification({...qualification,snapshot:historyRecord.snapshot})).toBe(false);
  });
  it('returns from Maintenance to the exact bounded recommendation without per-row reads',()=>{
    api.mockReturnValueOnce(of(historyPage)).mockReturnValueOnce(of({...historyRecord,id:4}));
    params.next(convertToParamMap({r102_id:'4'}));fixture.detectChanges();
    expect(component.detail()?.id).toBe(4);expect(api.mock.calls.at(-1)?.[2]).toEqual({kind:'detail',id:4});
    api.mockClear();api.mockReturnValue(of(historyPage));params.next(convertToParamMap({r102_id:'https://foreign.invalid'}));fixture.detectChanges();
    expect(component.error()).toContain('invalide');expect(api.mock.calls.filter(args=>args[2].kind==='detail')).toHaveLength(0);
  });
  it.each([true,false])('reveals the requested recommendation only after the real detail arrives (reduced motion=%s)',reduced=>{
    vi.stubGlobal('matchMedia',vi.fn(()=>({matches:reduced})));
    const pending=new Subject<typeof historyRecord>();
    api.mockReturnValueOnce(of(historyPage)).mockReturnValueOnce(pending);
    params.next(convertToParamMap({r102_id:'4',company_id:'2',site_id:'3',equipment_id:'4'}));fixture.detectChanges();
    const scroll=HTMLElement.prototype.scrollIntoView;
    expect(scroll).not.toHaveBeenCalled();expect(fixture.nativeElement.querySelector('.requested-record')).toBeNull();
    pending.next({...historyRecord,id:4});fixture.detectChanges();TestBed.tick();fixture.detectChanges();
    const panel:HTMLElement=fixture.nativeElement.querySelector('.requested-record');
    expect(panel).not.toBeNull();expect(panel.getAttribute('tabindex')).toBe('-1');
    expect(scroll).toHaveBeenCalledExactlyOnceWith({block:'start',behavior:reduced?'instant':'smooth'});
    fixture.detectChanges();expect(scroll).toHaveBeenCalledTimes(1);
    expect(api.mock.calls.filter(args=>args[2].kind==='record')).toHaveLength(0);
    expect(api.mock.calls.at(-1)?.slice(0,2)).toEqual([2,4]);
  });
  it('does not scroll after denied access or an unrelated manual consultation',()=>{
    api.mockReturnValueOnce(of(historyRecord));component.open(historyRecord.id);fixture.detectChanges();
    expect(HTMLElement.prototype.scrollIntoView).not.toHaveBeenCalled();
    readable.set(false);params.next(convertToParamMap({r102_id:'4'}));fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.requested-record')).toBeNull();
    expect(HTMLElement.prototype.scrollIntoView).not.toHaveBeenCalled();
  });
  function sourceRecord(target:Record<string,unknown>={measurement_id:29,value:65,unit:'°C'}) {
    return {...historyRecord,snapshot:{...historyRecord.snapshot,recommendation:{...historyRecord.snapshot.recommendation!,
      evidence:{...historyRecord.snapshot.recommendation!.evidence,p101_details:{target,asset:{company_id:2,equipment_id:4,sensor_id:5},extra_source_field:'preserved'}}}}};
  }
  it('presents source P101 values without rounding, recomputing or dropping technical fields',()=>{
    const record=sourceRecord(),before=JSON.stringify(record);component.detail.set(record);fixture.detectChanges();
    const card:HTMLElement=fixture.nativeElement.querySelector('[aria-labelledby="p101-evidence-title"]');
    const facts=[...card.querySelectorAll('dd')].map(node=>node.textContent);
    expect(facts).toEqual(['65 °C','40 °C','25 °C','4.47213595499958 °C','10','Anomalie statistique détectée']);
    const technical=card.querySelector<HTMLDetailsElement>('details')!;expect(technical.open).toBe(false);
    expect(technical.querySelector('summary')?.textContent).toBe('Détails techniques P101');
    expect(JSON.parse(technical.querySelector('pre')!.textContent!)).toEqual(record.snapshot);
    technical.open=true;fixture.detectChanges();expect(JSON.stringify(record)).toBe(before);
    expect(api).toHaveBeenCalledTimes(1);expect(card.textContent).toContain('ni une prédiction de défaillance');
  });
  it('does not reconstruct the target or guess its unit when old snapshots lack details',()=>{
    const facts=component.p101Facts(historyRecord);expect(facts[0].value).toBe('Non disponible');
    expect(facts[1].value).toBe('40 (unité non disponible)');expect(facts[2].value).toBe('25 (unité non disponible)');
    expect(facts[4].value).toBe('10');
  });
  it.each([{measurement_id:999,value:65,unit:'°C'},{measurement_id:29,value:'65',unit:'°C'},{measurement_id:29,value:null,unit:'°C'}])('never displays an unavailable or mismatched target %s',target=>{
    expect(component.p101Facts(sourceRecord(target))[0].value).toBe('Non disponible');
  });
  it('keeps zero values and the reported alert rather than inferring detection from statistics',()=>{
    const record=sourceRecord({measurement_id:29,value:0,unit:'°C'});expect(component.p101Facts(record)[0].value).toBe('0 °C');
    const noAlert={...record,snapshot:{...record.snapshot,status:'COMPUTED' as const,score:0 as const,is_alert:false,
      reference_ids:[19,20],statistics:{mean:40,sample_std:1,absolute_deviation:25,threshold:4}}};
    expect(component.p101Facts(noAlert)[5].value).toBe('Aucune anomalie statistique détectée');
  });
  it('reports unavailable detection and statistics without replacing missing results',()=>{
    const snapshot={equipment_id:4,target_measurement_id:29,protocol_version:'p101-dev-stat-v1',persisted:false as const,
      provenance_source:'declared-source',synthetic:true,status:'ABSTAINED' as const,reason:'ZERO_STD',reference_count:10};
    const facts=component.p101Facts({...historyRecord,snapshot});expect(facts[1].value).toBe('Non disponible');
    expect(facts[4].value).toBe('10');expect(facts[5].value).toBe('Non disponible');
  });
  it('separates declared provenance from technical evidence without claiming physical authenticity',()=>{
    const record=sourceRecord(),provenance=record.snapshot.recommendation.provenance;
    component.detail.set(record);fixture.detectChanges();
    const card=fixture.nativeElement.querySelector('[aria-labelledby="r102-provenance-title"]');
    expect(card.textContent).toContain('Données synthétiques de recette');
    expect(card.querySelector('details').open).toBe(false);expect(JSON.parse(card.querySelector('pre').textContent)).toEqual(provenance);
    component.detail.set({...record,synthetic:false,snapshot:{...record.snapshot,synthetic:false,recommendation:{...record.snapshot.recommendation,provenance:{...provenance,synthetic:false}}}});fixture.detectChanges();
    expect(card.textContent).toContain('Données déclarées non synthétiques');expect(card.textContent).toContain('n’atteste pas à elle seule leur authenticité');
    expect(card.querySelector('.synthetic')).toBeNull();
  });
  it('keeps long references and consultation labels intact in a keyboard-accessible scrolling table',()=>{
    component.history.set({...historyPage,items:[{...historyRecord,id:1900004102}]});fixture.detectChanges();
    const table:HTMLElement=fixture.nativeElement.querySelector('.history-table');table.focus();expect(document.activeElement).toBe(table);
    const reference=table.querySelector<HTMLElement>('.history-reference')!,button=table.querySelector<HTMLElement>('.history-action button')!;
    expect(reference.textContent).toBe('#1900004102');expect(button.textContent).toBe('Consulter');
    expect(getComputedStyle(reference).whiteSpace).toBe('nowrap');expect(getComputedStyle(button).whiteSpace).toBe('nowrap');
  });
  it('opens the stored detail without replacing the live analysis',()=>{
    api.mockReturnValueOnce(of(historyRecord));component.open(1);fixture.detectChanges();
    expect(component.detail()?.snapshot).toEqual(historyRecord.snapshot);
    expect(api.mock.calls.at(-1)?.[2]).toEqual({kind:'detail',id:1});
    expect(text()).toContain('Auteur Utilisateur nº17');expect(text()).toContain('Preuves P101');
    expect(fixture.nativeElement.querySelector('app-r102-tracking')).not.toBeNull();
    expect(text()).toContain('Suivi de maintenance');expect(text()).toContain('Prendre en charge');
  });
  it('announces empty and unavailable history without hiding the analysis',()=>{
    api.mockReturnValueOnce(of({...historyPage,items:[],total:0,pages:0}));component.load(1);fixture.detectChanges();
    expect(text()).toContain('Aucune recommandation enregistrée');
    const pending=new Subject();api.mockReturnValueOnce(pending);component.load(1);
    pending.error(new HttpErrorResponse({status:503}));fixture.detectChanges();
    expect(text()).toContain('Persistance indisponible');expect(component.eligible()).toBe(true);
  });
  it('discards late detail after a scope or authorization change',()=>{
    const pending=new Subject();api.mockReturnValueOnce(pending);component.open(1);
    readable.set(false);fixture.detectChanges();pending.next(historyRecord);
    expect(component.detail()).toBeNull();expect(component.history()).toBeNull();
  });
  it('waits for a pending page before allowing save and always refreshes afterward',()=>{
    const pending=new Subject<typeof historyPage>();api.mockReturnValueOnce(pending);component.load(1);
    component.save();expect(api.mock.calls.filter(args=>args[2].kind==='record')).toHaveLength(0);
    pending.next(historyPage);
    api.mockReturnValueOnce(of({created:true,record:historyRecord})).mockReturnValueOnce(of(historyPage));
    component.save();expect(component.notice()).toContain('enregistrée');
    expect(api.mock.calls.at(-1)?.[2]).toEqual({kind:'list',page:1});
  });
  it('never offers saving a result from a different equipment context',()=>{
    fixture.componentRef.setInput('equipment',{companyId:2,siteId:3,id:99,label:'Autre'});fixture.detectChanges();
    expect(component.eligible()).toBe(false);component.save();
    expect(api.mock.calls.filter(args=>args[2].kind==='record')).toHaveLength(0);
  });
});
