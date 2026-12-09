// Tests only. Never imported by the application.
import { EffectivenessView,EffectivenessOutcome } from './maintenance-effectiveness.model';
export function effectivenessFixture(outcome:EffectivenessOutcome='EFFECTIVE'):EffectivenessView {
  return {id:1,maintenance_id:8,company_id:2,equipment_id:4,sequence:1,actor_user_id:17,actor_label:'operator@example.test',
    evaluated_at:'2026-12-09T12:00:00Z',rules_version:'r102-effectiveness-v1',outcome,evidence_sha256:'a'.repeat(64),evidence:{
      schema_version:'r102-effectiveness-evidence-v1',outcome,company_id:2,site_id:3,observed_at:'2026-12-09T12:00:00Z',p101_version:'p101-dev-stat-v1',
      intervention:{maintenance_id:8,equipment_id:4,started_at:'2026-12-01T12:00:00+00:00',completed_at:'2026-12-01T13:00:00+00:00',execution_version:2,declared_outcome:'RESOLVED'},
      periods:{before:{start_at:'2026-11-28T12:00:00+00:00',end_at:'2026-12-01T12:00:00+00:00',end_exclusive:true,start_inclusive:true},after:{start_at:'2026-12-01T13:00:00+00:00',end_at:'2026-12-04T13:00:00+00:00',end_exclusive:true,start_inclusive:false}},
      limitations:outcome==='INSUFFICIENT_DATA'?['P101_PROVENANCE_UNAVAILABLE']:[],indicators:outcome==='INSUFFICIENT_DATA'?[]:[{sensor_id:5,before_count:2,after_count:2,before_alert_fraction:1,after_alert_fraction:outcome==='EFFECTIVE'?0:outcome==='PARTIALLY_EFFECTIVE'?.5:1,before_value_mean:100,after_value_mean:20,unit:'°C'}],
      samples:[],criteria:{comparison:'per_sensor_alert_fraction'},interpretation:'Observation rétrospective, causalité non démontrée.',
    }};
}
