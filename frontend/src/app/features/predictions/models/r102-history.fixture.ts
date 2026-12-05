// Test-only serialized record; never used by the live application.
import { fastapiRecipeResponse } from './p101-r102-fastapi.fixture';
import { parseR102Record } from './r102-history.model';
export const historyHash='d'.repeat(64);
export const historySnapshot={...fastapiRecipeResponse,recommendation:{...fastapiRecipeResponse.recommendation,
  evidence:{...fastapiRecipeResponse.recommendation.evidence,business_sha256:historyHash}}};
export const historyRecord=parseR102Record({id:1,company_id:2,equipment_id:4,sensor_id:5,target_measurement_id:29,
  rule_id:'R102-THERMAL-P101',rule_version:'1.0.0',synthetic:true,author_user_id:17,
  recorded_at:'2026-12-02T16:00:00Z',snapshot:historySnapshot},2,4);
export const historyPage={items:[historyRecord],total:1,page:1,page_size:20,pages:1};
