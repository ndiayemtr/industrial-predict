import { effectivenessFixture } from './maintenance-effectiveness.fixture';
import { effectivenessLabels,parseEffectiveness,parseEffectivenessPage,validateEffectivenessCommand } from './maintenance-effectiveness.model';
describe('R102.5 response contracts',()=>{
  for(const state of Object.keys(effectivenessLabels) as (keyof typeof effectivenessLabels)[])it(`accepts explicit ${state}`,()=>expect(parseEffectiveness(effectivenessFixture(state),2,8).outcome).toBe(state));
  it('rejects foreign company and maintenance',()=>{expect(()=>parseEffectiveness(effectivenessFixture(),3,8)).toThrow();expect(()=>parseEffectiveness(effectivenessFixture(),2,9)).toThrow();});
  it('refuses positive conclusions with missing evidence',()=>{const v=effectivenessFixture();v.evidence.limitations=['SYNTHETIC_SOURCE'];expect(()=>parseEffectiveness(v,2,8)).toThrow();});
  it('rejects altered intervention boundaries, fingerprints and outcome',()=>{
    const v=effectivenessFixture();v.evidence.periods.before.end_at='2026-12-02T12:00:00Z';expect(()=>parseEffectiveness(v,2,8)).toThrow();
    expect(()=>parseEffectiveness({...effectivenessFixture(),evidence_sha256:'invalid'},2,8)).toThrow();
    const x=effectivenessFixture();x.evidence.outcome='INEFFECTIVE';expect(()=>parseEffectiveness(x,2,8)).toThrow();
  });
  it('requires ordered bounded history and requested page',()=>{
    const v=effectivenessFixture();expect(parseEffectivenessPage({items:[v],page:1,has_more:false},2,8,1).items).toEqual([v]);
    expect(()=>parseEffectivenessPage({items:[v,v],page:1,has_more:false},2,8,1)).toThrow();
    expect(()=>parseEffectivenessPage({items:[],page:2,has_more:false},2,8,1)).toThrow();
  });
  it('validates configurable windows and rejects evidence injection',()=>{
    validateEffectivenessCommand({expected_version:2,before_hours:72,after_hours:72});
    for(const before_hours of [0,721,1.5,NaN])expect(()=>validateEffectivenessCommand({expected_version:2,before_hours,after_hours:72})).toThrow();
    expect(()=>validateEffectivenessCommand({...{expected_version:2,before_hours:72,after_hours:72},outcome:'EFFECTIVE'} as never)).toThrow();
  });
});
