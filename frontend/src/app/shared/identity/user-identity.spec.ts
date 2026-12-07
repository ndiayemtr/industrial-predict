import { displayUserIdentity, identityKeys, validIdentityLabel } from './user-identity';
import { UserIdentityPipe } from './user-identity.pipe';
import { parseCompanyUsers } from '../../features/auth/company-users.model';
import { admins } from '../../features/platform/platform.model';
import { parseR102Record } from '../../features/predictions/models/r102-history.model';
import { historyRecord } from '../../features/predictions/models/r102-history.fixture';
import { parseProfessionalProfile } from '../../features/auth/professional-auth.model';
import { TestBed } from '@angular/core/testing';
import { R102HistoryComponent } from '../../features/predictions/components/p101-analysis/r102-history.component';
import { ProfessionalAuthService } from '../../features/auth/professional-auth.service';
import { of } from 'rxjs';

describe('Shared authorized user presentation', () => {
  it('prefers the supplied current name or email, normalizes empty fallbacks and keeps IDs', () => {
    const pipe=new UserIdentityPipe();
    expect(pipe.transform(17,'Ada Lovelace')).toBe('Ada Lovelace');
    expect(pipe.transform(23,'person@example.test')).toBe('person@example.test');
    expect(pipe.transform(17,'  ')).toBe('Utilisateur nº17');
    expect(displayUserIdentity(23,null)).toBe('Utilisateur nº23');
  });
  it('validates only an optional label and never mutates the required keys', () => {
    const keys=['userId'];
    expect(identityKeys({userId:17,displayName:'person@example.test'},keys)).toBe(true);
    expect(keys).toEqual(['userId']);
    for(const displayName of ['',' padded ','x'.repeat(255),'a\nb']) expect(identityKeys({userId:17,displayName},keys)).toBe(false);
    expect(identityKeys({userId:17,displayName:'valid',password_hash:'forbidden'},keys)).toBe(false);
    expect(validIdentityLabel('x'.repeat(241)+'@example.test')).toBe(true);
  });
  it('parses JSON-shaped directory and scoped administrator responses without sharing their scopes', () => {
    const row={userId:17,role:'company_admin',accountState:'active',membershipState:'active',displayName:'person@example.test'};
    const page={companyId:2,items:[row],page:1,page_size:20,total:1,pages:1};
    expect(parseCompanyUsers(JSON.parse(JSON.stringify(page)),2,1).items[0].displayName).toBe(row.displayName);
    expect(()=>parseCompanyUsers(page,3,1)).toThrow();
    expect(admins({companyId:2,items:[{user_id:17,account_state:'active',membership_state:'active',displayName:row.displayName}],page:1,hasMore:false},2,1).items[0].displayName).toBe(row.displayName);
  });
  it('accepts the R102 author outside the immutable snapshot and preserves the legacy response', () => {
    const value={...historyRecord,author_label:'author@example.test'};
    expect(parseR102Record(JSON.parse(JSON.stringify(value)),2,4).author_label).toBe(value.author_label);
    expect(parseR102Record(historyRecord,2,4)).toEqual(historyRecord);
    expect(()=>parseR102Record({...value,secret:'forbidden'},2,4)).toThrow();
  });
  it('accepts a full-length authorized email in the existing self profile field', () => {
    const displayName='x'.repeat(241)+'@example.test';
    expect(parseProfessionalProfile({userId:17,displayName,companies:[{companyId:2,displayName:null,permissions:[]}]}).displayName).toBe(displayName);
  });
  it('renders the current author label in the real stored recommendation detail', () => {
    const record={...historyRecord,author_label:'author@example.test'};
    TestBed.configureTestingModule({providers:[{provide:ProfessionalAuthService,useValue:{canReadR102:()=>true,canRecordR102:()=>false,r102History:()=>of({items:[record],total:1,page:1,pages:1,page_size:20}),canTakeR102:()=>false}}]});
    const f=TestBed.createComponent(R102HistoryComponent);
    f.componentRef.setInput('equipment',{id:4,companyId:2,siteId:3});f.detectChanges();
    f.componentInstance.detail.set(record);f.detectChanges();
    expect(f.nativeElement.textContent).toContain('Auteur author@example.test');
    expect(f.nativeElement.textContent).not.toContain('Auteur #17');f.destroy();
  });
});
