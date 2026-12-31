import { authExactKeys as keys,authJsonRecord as record } from '../../auth/professional-auth.model';
import { measurementInstant } from '../../measurements/utils/measurement-time';
import { interventionText } from '../../predictions/models/r102-intervention.model';
import { validIdentityLabel } from '../../../shared/identity/user-identity';
import { MaintenanceStatus } from './maintenance.model';
export type Outcome='RESOLVED'|'PARTIALLY_RESOLVED'|'UNRESOLVED';
export type ExecutionCommand={action:'START';expected_version:0;assignee_user_id:number;expected_assignment_version?:number}|{action:'ASSIGN';expected_version:number;assignee_user_id:number}|{action:'COMPLETE';expected_version:1;completion_report:string;action_taken:string;outcome:Outcome;downtime_minutes:number|null;cost:number|null};
export interface ExecutionEvent {version:number;action:'START'|'COMPLETE';from_status:'planned'|'in_progress';to_status:'in_progress'|'completed';actor_user_id:number;actor_label:string|null;occurred_at:string;payload:Record<string,unknown>;}
export interface Assignment {version:number;assignee_user_id:number;assignee_label:string|null;actor_user_id:number;actor_label:string|null;assigned_at:string;}
export interface ExecutionView {assignments?:Assignment[];maintenance_id:number;company_id:number;equipment_id:number;status:MaintenanceStatus;version:number;managed:boolean;assignee_user_id:number|null;assignee_label:string|null;started_by_user_id:number|null;started_at:string|null;completed_by_user_id:number|null;completed_at:string|null;completion_report:string|null;action_taken:string|null;outcome:Outcome|null;downtime_minutes:number|null;cost:number|null;events:ExecutionEvent[];}
export interface AssigneePage {maintenance_id:number;company_id:number;page:number;has_more:boolean;items:{user_id:number;label:string|null}[];}
export type ExecutionOperation={kind:'read'}|{kind:'assignees';page:number}|{kind:'write';body:ExecutionCommand};
const id=(v:unknown):v is number=>typeof v==='number'&&Number.isSafeInteger(v)&&v>0&&v<=2147483647;
const label=(v:unknown)=>v===null||validIdentityLabel(v);
const amount=(v:unknown)=>v===null||typeof v==='number'&&Number.isFinite(v)&&v>=0;
const minutes=(v:unknown)=>v===null||typeof v==='number'&&Number.isInteger(v)&&v>=0&&v<=2147483647;
const outcome=(v:unknown):v is Outcome=>v==='RESOLVED'||v==='PARTIALLY_RESOLVED'||v==='UNRESOLVED';
const text=(v:unknown)=>typeof v==='string'&&!!v&&interventionText(v,5000,true)===v;
function instant(v:unknown):v is string {if(typeof v!=='string'||!/(Z|\+00:00)$/.test(v))return false;measurementInstant(v);return true;}
export function validateExecutionCommand(c:ExecutionCommand):void {
 if(!record(c))throw new TypeError('Commande invalide');
 if(c.action==='ASSIGN'&&keys(c,['action','expected_version','assignee_user_id'])&&Number.isSafeInteger(c.expected_version)&&c.expected_version>=0&&c.expected_version<2147483647&&id(c.assignee_user_id))return;
 if(c.action==='START'&&(keys(c,['action','expected_version','assignee_user_id'])||keys(c,['action','expected_version','assignee_user_id','expected_assignment_version'])&&id(c.expected_assignment_version))&&c.expected_version===0&&id(c.assignee_user_id))return;
 if(c.action==='COMPLETE'&&keys(c,['action','expected_version','completion_report','action_taken','outcome','downtime_minutes','cost'])&&c.expected_version===1
  &&text(c.completion_report)&&text(c.action_taken)&&outcome(c.outcome)&&minutes(c.downtime_minutes)&&amount(c.cost))return;
 throw new TypeError('Commande invalide');
}
export function parseAssignees(v:unknown,company:number,mid:number,page:number):AssigneePage {
 if(!record(v)||!keys(v,['maintenance_id','company_id','page','has_more','items'])||v['company_id']!==company||v['maintenance_id']!==mid||v['page']!==page
  ||typeof v['has_more']!=='boolean'||!Array.isArray(v['items'])||v['items'].length>50)throw new TypeError('Responsables invalides');
 const items:{user_id:number;label:string|null}[]=[];
 for(const item of v['items']){
  if(!record(item)||!keys(item,['user_id','label'])||!id(item['user_id'])||!label(item['label'])||typeof item['label']!=='string'&&item['label']!==null||items.some(i=>i.user_id===item['user_id']))throw new TypeError('Responsable invalide');
  items.push({user_id:item['user_id'],label:item['label']});
 }
 if(v['has_more']&&items.length!==50)throw new TypeError('Pagination incohérente');
 return {maintenance_id:mid,company_id:company,page,has_more:v['has_more'],items};
}
export function parseExecution(v:unknown,company:number,mid:number):ExecutionView {
 const fail=():never=>{throw new TypeError('Suivi non confirmé');};
 const base=['maintenance_id','company_id','equipment_id','status','version','managed','assignee_user_id','assignee_label','started_by_user_id','started_at','completed_by_user_id','completed_at','completion_report','action_taken','outcome','downtime_minutes','cost','events'];
 if(!record(v)||!(keys(v,base)||keys(v,[...base,'assignments']))||v['company_id']!==company||v['maintenance_id']!==mid||!id(v['equipment_id'])
  ||!['planned','in_progress','completed','cancelled'].includes(String(v['status']))||typeof v['managed']!=='boolean'
  ||!minutes(v['downtime_minutes'])||!amount(v['cost'])||v['action_taken']!==null&&typeof v['action_taken']!=='string'||!Array.isArray(v['events']))return fail();
 if(v['managed']){
  if(!(v['version']===1&&v['status']==='in_progress'||v['version']===2&&v['status']==='completed')||!id(v['assignee_user_id'])||!id(v['started_by_user_id'])||!instant(v['started_at'])||!label(v['assignee_label']))return fail();
  if(v['version']===1&&(v['completed_at']!==null||v['completed_by_user_id']!==null||v['completion_report']!==null||v['outcome']!==null))return fail();
  if(v['version']===2&&(!id(v['completed_by_user_id'])||!instant(v['completed_at'])||measurementInstant(v['completed_at'])<measurementInstant(v['started_at'])||!text(v['completion_report'])||!text(v['action_taken'])||!outcome(v['outcome'])))return fail();
 }else if(v['version']!==0||['assignee_user_id','assignee_label','started_by_user_id','started_at','completed_by_user_id','completed_at','completion_report','outcome'].some(k=>v[k]!==null))return fail();
 if(v['assignments']!==undefined){
  if(!Array.isArray(v['assignments']))return fail();
  for(const [i,a] of v['assignments'].entries()){
   if(!record(a)||!keys(a,['version','assignee_user_id','assignee_label','actor_user_id','actor_label','assigned_at'])||a['version']!==i+1||!id(a['assignee_user_id'])||!id(a['actor_user_id'])||!label(a['assignee_label'])||!label(a['actor_label'])||!instant(a['assigned_at']))return fail();
  }
 }
 const events:ExecutionEvent[]=[];
 for(const [index,e] of v['events'].entries()){
  if(!record(e)||!keys(e,['version','action','from_status','to_status','actor_user_id','actor_label','occurred_at','payload'])||e['version']!==index+1||!id(e['actor_user_id'])||!label(e['actor_label'])||!instant(e['occurred_at'])||!record(e['payload']))return fail();
  const payload=e['payload'];
  if(index===0){if(e['action']!=='START'||e['from_status']!=='planned'||e['to_status']!=='in_progress'||e['actor_user_id']!==v['started_by_user_id']||e['occurred_at']!==v['started_at']||!keys(e['payload'],['assignee_user_id'])||e['payload']['assignee_user_id']!==v['assignee_user_id'])return fail();}
  else if(index===1){
   if(e['action']!=='COMPLETE'||e['from_status']!=='in_progress'||e['to_status']!=='completed'||e['actor_user_id']!==v['completed_by_user_id']||e['occurred_at']!==v['completed_at']||!keys(e['payload'],['completion_report','action_taken','outcome','downtime_minutes','cost'])||['completion_report','action_taken','outcome','downtime_minutes','cost'].some(k=>payload[k]!==v[k]))return fail();
  }else return fail();
  // Exact enum/label types are reconstructed only after the checks above.
  events.push({version:index+1,action:index===0?'START':'COMPLETE',from_status:index===0?'planned':'in_progress',to_status:index===0?'in_progress':'completed',actor_user_id:e['actor_user_id'],actor_label:typeof e['actor_label']==='string'?e['actor_label']:null,occurred_at:e['occurred_at'],payload:e['payload']});
 }
 if(events.length!==v['version'])return fail();
 // JSON is parsed afresh after structural/coherence validation; no unchecked cast.
 return JSON.parse(JSON.stringify({...v,events}));
}
