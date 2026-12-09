import { TestBed } from '@angular/core/testing';
import { MaintenanceBadgeComponent } from './maintenance-badge.component';
describe('Maintenance badges shared by list, detail and timeline',()=>{
 it.each([['status','planned','warning','Planifiée'],['status','in_progress','info','En cours'],['status','completed','success','Terminée'],['status','cancelled','basic','Annulée'],['priority','low','basic','Basse'],['priority','medium','info','Moyenne'],['priority','high','warning','Haute'],['priority','critical','danger','Critique'],['outcome','RESOLVED','success','Résolu'],['outcome','PARTIALLY_RESOLVED','warning','Partiellement résolu'],['outcome','UNRESOLVED','danger','Non résolu']])('labels and colors %s %s',(kind,value,tone,label)=>{
  const f=TestBed.createComponent(MaintenanceBadgeComponent);f.componentRef.setInput('kind',kind);f.componentRef.setInput('value',value);f.detectChanges();
  expect(f.nativeElement.querySelector('.tone-'+tone)?.textContent).toBe(label);f.destroy();
 });
});
