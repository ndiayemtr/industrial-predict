// Isolated contract data only. Never imported by the application.
import { InterventionCommand, InterventionView } from './r102-intervention.model';
export const interventionBody:InterventionCommand={expected_tracking_version:1,title:'Vérifier le refroidissement',
  maintenance_type:'preventive',priority:'low',description:null,planned_at:null};
export const withoutIntervention:InterventionView={recommendation_id:1,company_id:2,equipment_id:4,
  decision_status:'ACTION_REQUIRED',tracking_version:1,source_synthetic:true,intervention:null};
export const withIntervention:InterventionView={...withoutIntervention,intervention:{maintenance_id:71,
  title:interventionBody.title,maintenance_type:'preventive',priority:'low',status:'planned',planned_at:null,
  created_by_user_id:17,creator_label:'actor@example.test',created_at:'2026-12-08T08:00:00Z'}};
