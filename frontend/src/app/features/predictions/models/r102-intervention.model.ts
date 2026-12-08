import { authExactKeys as keys, authJsonRecord as record } from '../../auth/professional-auth.model';
import { measurementInstant } from '../../measurements/utils/measurement-time';
import { validIdentityLabel } from '../../../shared/identity/user-identity';
import { MaintenanceType, MaintenancePriority, MaintenanceStatus } from '../../maintenance/models/maintenance.model';
import { TrackingStatus } from './r102-tracking.model';

export interface InterventionCommand {
  expected_tracking_version: number;
  title: string;
  maintenance_type: MaintenanceType;
  priority: MaintenancePriority;
  description: string | null;
  planned_at: string | null;
}
export interface LinkedIntervention {
  maintenance_id: number; title: string; maintenance_type: MaintenanceType;
  priority: MaintenancePriority; status: MaintenanceStatus; planned_at: string | null;
  created_by_user_id: number; creator_label: string | null; created_at: string;
}
export interface InterventionView {
  recommendation_id: number; company_id: number; equipment_id: number;
  decision_status: TrackingStatus; tracking_version: number; source_synthetic: boolean;
  intervention: LinkedIntervention | null;
}
export type InterventionOperation = {kind:'read'} | {kind:'create';body:InterventionCommand};
const id=(v: unknown):v is number=>typeof v==='number' && Number.isSafeInteger(v) && v>0 && v<=2147483647;
const kind=(v: unknown):v is MaintenanceType=>v==='preventive'||v==='corrective'||v==='predictive';
const priority=(v: unknown):v is MaintenancePriority=>v==='low'||v==='medium'||v==='high'||v==='critical';
function instant(v:unknown):v is string {
  if(typeof v!=='string')return false;
  measurementInstant(v);return true;
}
export function interventionText(raw:unknown,max:number,multiline=false):string|null {
  if(raw===null || raw===undefined)return null;
  if(typeof raw!=='string')throw new TypeError('Texte invalide');
  const value=raw.replace(/\r\n?/g,'\n');
  if((multiline?/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/:/[\x00-\x1f\x7f]/).test(value))throw new TypeError('Texte invalide');
  const normalized=value.replace(/^[\p{White_Space}\uFEFF]+|[\p{White_Space}\uFEFF]+$/gu,'');
  if(Array.from(normalized).length>max)throw new TypeError('Texte trop long');
  return normalized||null;
}
export function validateInterventionCommand(value:InterventionCommand):void {
  if(!record(value)||!keys(value,['expected_tracking_version','title','maintenance_type','priority','description','planned_at'])
    || ![1,2].includes(value.expected_tracking_version)||typeof value.expected_tracking_version!=='number'
    || !kind(value.maintenance_type)||!priority(value.priority)
    || !interventionText(value.title,255)||interventionText(value.title,255)!==value.title
    || interventionText(value.description,2000,true)!==value.description
    || value.planned_at!==null&&!instant(value.planned_at))throw new TypeError('Intervention invalide');
}
export function parseIntervention(value:unknown,company:number,equipment:number,recommendation:number):InterventionView {
  const fail=():never=>{throw new TypeError('Intervention non confirmée');};
  if(!record(value)||!keys(value,['recommendation_id','company_id','equipment_id','decision_status','tracking_version','source_synthetic','intervention'])
    ||value['recommendation_id']!==recommendation||value['company_id']!==company||value['equipment_id']!==equipment
    ||typeof value['source_synthetic']!=='boolean')return fail();
  const decision=value['decision_status'],version=value['tracking_version'];
  if(!(decision==='PENDING'&&version===0||decision==='UNDER_REVIEW'&&version===1
    ||(decision==='ACTION_REQUIRED'||decision==='REJECTED')&&(version===1||version===2)))return fail();
  let intervention:LinkedIntervention|null=null;
  if(value['intervention']!==null){
    const link=value['intervention'];
    if(decision!=='ACTION_REQUIRED'||!record(link)||!keys(link,['maintenance_id','title','maintenance_type','priority','status','planned_at','created_by_user_id','creator_label','created_at'])
      ||!id(link['maintenance_id'])||!id(link['created_by_user_id'])||!kind(link['maintenance_type'])||!priority(link['priority'])
      ||!(link['status']==='planned'||link['status']==='in_progress'||link['status']==='completed'||link['status']==='cancelled')
      ||typeof link['title']!=='string'||interventionText(link['title'],255)!==link['title']||!link['title']
      ||!instant(link['created_at'])||!/(Z|\+00:00)$/.test(link['created_at'])
      ||link['planned_at']!==null&&!instant(link['planned_at'])
      ||link['creator_label']!==null&&!validIdentityLabel(link['creator_label']))return fail();
    intervention={maintenance_id:link['maintenance_id'],title:link['title'],maintenance_type:link['maintenance_type'],
      priority:link['priority'],status:link['status'],planned_at:link['planned_at'],created_by_user_id:link['created_by_user_id'],
      creator_label:link['creator_label'],created_at:link['created_at']};
  }
  return {recommendation_id:recommendation,company_id:company,equipment_id:equipment,
    decision_status:decision,tracking_version:version,source_synthetic:value['source_synthetic'],intervention};
}
