import { ComponentFixture, TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Subject, of } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { historyRecord, historyPage } from '../../models/r102-history.fixture';
import { R102Result } from '../../models/r102-history.model';
import { R102HistoryComponent } from './r102-history.component';
import { pendingTracking } from '../../models/r102-tracking.fixture';

describe('R102 explicit recording and history in the P101 panel',()=>{
  let fixture:ComponentFixture<R102HistoryComponent>,component:R102HistoryComponent;
  const granted=signal(true), readable=signal(true),api=vi.fn();
  const request={company_id:2,site_id:3,sensor_id:5,target_measurement_id:29,cutoff_utc:'2026-11-11T08:00:00Z'};
  beforeEach(()=>{
    granted.set(true);readable.set(true);api.mockReset().mockReturnValue(of(historyPage));
    TestBed.configureTestingModule({providers:[{provide:ProfessionalAuthService,useValue:{
      canReadR102:()=>readable(),canRecordR102:()=>granted(),r102History:api,
      canTakeR102:()=>granted(),r102Tracking:()=>of(pendingTracking)}}]});
    fixture=TestBed.createComponent(R102HistoryComponent);component=fixture.componentInstance;
    fixture.componentRef.setInput('equipment',{companyId:2,siteId:3,id:4,label:'Groupe'});
    fixture.componentRef.setInput('outcome',historyRecord.snapshot);
    fixture.componentRef.setInput('analysisRequest',request);fixture.detectChanges();
  });
  afterEach(()=>fixture.destroy());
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
