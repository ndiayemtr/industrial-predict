import { parseExecution,parseAssignees,validateExecutionCommand } from './maintenance-execution.model';
import { executionPlanned,executionStarted,executionCompleted,assigneePage,completionBody } from './maintenance-execution.fixture';
describe('Strict Maintenance execution contracts',()=>{
 it.each([executionPlanned,executionStarted,executionCompleted])('validates complete server view %s',view=>{expect(parseExecution(view,2,8)).toEqual(view);});
 it.each([{...executionStarted,company_id:3},{...executionStarted,equipment_id:0},{...executionStarted,version:2},{...executionStarted,assignee_user_id:null},{...executionStarted,events:[]},{...executionCompleted,status:'planned'},{...executionCompleted,completion_report:''},{...executionCompleted,cost:-1},{...executionCompleted,events:[...executionCompleted.events].reverse()},{...executionStarted,actor:99}])('refuses misleading receipt %s',view=>{expect(()=>parseExecution(view,2,8)).toThrow();});
 it('validates explicit start and closure including zero and optional amounts',()=>{
  validateExecutionCommand({action:'START',expected_version:0,assignee_user_id:23});validateExecutionCommand(completionBody);
  validateExecutionCommand({...completionBody,cost:null,downtime_minutes:null});
  expect(()=>validateExecutionCommand({...completionBody,cost:Infinity})).toThrow();
 });
 it.each([{...completionBody,downtime_minutes:1.5},{...completionBody,completion_report:' '},{...completionBody,outcome:'OK'},{...completionBody,completed_at:'2026-12-08T00:00:00Z'}])('refuses invalid command %s',command=>{
  // Simulate untrusted JSON, rather than masking a production contract with a cast.
  expect(()=>validateExecutionCommand(JSON.parse(JSON.stringify(command)))).toThrow();
 });
 it('scopes and bounds assignee pages',()=>{
  expect(parseAssignees(assigneePage,2,8,1)).toEqual(assigneePage);
  expect(()=>parseAssignees(assigneePage,3,8,1)).toThrow();expect(()=>parseAssignees({...assigneePage,items:[...assigneePage.items,...assigneePage.items]},2,8,1)).toThrow();
 });
});
