import { parseR102Record, parseR102Page, parseR102Result } from './r102-history.model';
import { historyRecord, historyPage } from './r102-history.fixture';
import { parseP101Response } from './p101-analysis.model';
describe('R102 immutable record contract',()=>{
  it('accepts real confirmations and duplicates without changing the snapshot',()=>{
    expect(parseR102Result({created:true,record:historyRecord},2,4).record).toEqual(historyRecord);
    expect(parseR102Result({created:false,record:historyRecord},2,4).created).toBe(false);
    expect(parseR102Page(historyPage,2,4,1)).toEqual(historyPage);
  });
  it.each([{company_id:999},{equipment_id:99},{target_measurement_id:99},{synthetic:false},
    {recorded_at:'2026-12-02T16:00:00'},{author_user_id:0},{snapshot:{}}])('rejects misleading record %j',changes=>{
    expect(()=>parseR102Record({...historyRecord,...changes},2,4)).toThrow();
  });
  it.each([{total:5},{page:2},{page_size:100},{items:[historyRecord,historyRecord]}])('rejects inconsistent pages %j',changes=>{
    expect(()=>parseR102Page({...historyPage,...changes},2,4,1)).toThrow();
  });
  it('rejects an unconfirmed response',()=>expect(()=>parseR102Result({created:true},2,4)).toThrow());
  it('rejects an invalid recording fingerprint in an otherwise valid live analysis',()=>{
    const snapshot=historyRecord.snapshot, advice=snapshot.recommendation;
    if(!advice)throw new Error('Expected fixture recommendation');
    expect(()=>parseP101Response({...snapshot,recommendation:{...advice,evidence:{...advice.evidence,business_sha256:'invalid'}}},4,29)).toThrow();
  });
});
