import { ExecutionView,AssigneePage } from './maintenance-execution.model';
// Test-only contracts. Never imported by the real application.
export const executionPlanned:ExecutionView={maintenance_id:8,company_id:2,equipment_id:4,status:'planned',version:0,managed:false,
 assignee_user_id:null,assignee_label:null,started_by_user_id:null,started_at:null,completed_by_user_id:null,completed_at:null,completion_report:null,action_taken:null,outcome:null,downtime_minutes:null,cost:null,events:[]};
export const executionStarted:ExecutionView={...executionPlanned,status:'in_progress',version:1,managed:true,assignee_user_id:23,assignee_label:'technician@example.test',started_by_user_id:17,started_at:'2026-12-08T12:00:00.123456Z',
 events:[{version:1,action:'START',from_status:'planned',to_status:'in_progress',actor_user_id:17,actor_label:'admin@example.test',occurred_at:'2026-12-08T12:00:00.123456Z',payload:{assignee_user_id:23}}]};
export const completionBody={action:'COMPLETE' as const,expected_version:1 as const,completion_report:'Contrôle terminé',action_taken:'Nettoyage effectué',outcome:'RESOLVED' as const,downtime_minutes:0,cost:0};
export const executionCompleted:ExecutionView={...executionStarted,status:'completed',version:2,completed_by_user_id:17,completed_at:'2026-12-08T12:01:00.123456Z',completion_report:completionBody.completion_report,action_taken:completionBody.action_taken,outcome:completionBody.outcome,downtime_minutes:0,cost:0,
 events:[...executionStarted.events,{version:2,action:'COMPLETE',from_status:'in_progress',to_status:'completed',actor_user_id:17,actor_label:'admin@example.test',occurred_at:'2026-12-08T12:01:00.123456Z',payload:{completion_report:completionBody.completion_report,action_taken:completionBody.action_taken,outcome:completionBody.outcome,downtime_minutes:0,cost:0}}]};
export const assigneePage:AssigneePage={maintenance_id:8,company_id:2,page:1,has_more:false,items:[{user_id:23,label:'technician@example.test'}]};
