import { parseIntervention,validateInterventionCommand,interventionText } from './r102-intervention.model';
import { interventionBody,withoutIntervention,withIntervention } from './r102-intervention.fixture';
describe('R102 intervention strict contract',()=>{
  it('accepts the actual summary shape, scopes and current creator identity',()=>{
    for(const value of [withoutIntervention,withIntervention])expect(parseIntervention(JSON.parse(JSON.stringify(value)),2,4,1)).toEqual(value);
  });
  it.each([
    {...withoutIntervention,company_id:3}, {...withIntervention,decision_status:'REJECTED'},
    {...withIntervention,intervention:{...withIntervention.intervention,maintenance_id:0}},
    {...withIntervention,intervention:{...withIntervention.intervention,creator_label:' ' }},
    {...withoutIntervention,decision_status:'UNDER_REVIEW',tracking_version:2},
    {...withoutIntervention,extra:true}, {...withoutIntervention,intervention:undefined},
  ])('refuses misleading/foreign views %#',value=>{expect(()=>parseIntervention(value,2,4,1)).toThrow();});
  it('requires explicit priority/type and refuses actor, status and execution fields',()=>{
    validateInterventionCommand(interventionBody);
    for(const field of ['actor_user_id','status','equipment_id','completed_at'])expect(()=>validateInterventionCommand({...interventionBody,[field]:1})).toThrow();
    expect(()=>validateInterventionCommand(JSON.parse(JSON.stringify({...interventionBody,priority:''})))).toThrow();
    expect(()=>validateInterventionCommand({...interventionBody,planned_at:'2026-12-08T08:00:00'})).toThrow();
  });
  it('uses Unicode codepoint limits and normalized multiline text',()=>{
    expect(interventionText(' 🔧'.trim().repeat(255),255)).toHaveLength(510);
    expect(()=>interventionText('🔧'.repeat(256),255)).toThrow();
    expect(interventionText(' \ufeffmotif\r\nsuite ',2000,true)).toBe('motif\nsuite');
  });
});
