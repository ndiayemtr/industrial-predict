"""Real mounted AUTH-MVP route order and middleware, synthetic admission."""
from unittest.mock import Mock
import pytest
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case,offline
from app.services.maintenance_execution import MaintenanceExecutionService
from app.services.r102_history import RecordConflict

PATH='/api/v1/maintenance/8/execution-assignees'
BODY=dict(action='START',expected_version=0,assignee_user_id=17)

def test_read_candidates_reaches_specific_handler(mounted,monkeypatch):
    op=Mock(return_value=dict(company_id=101,maintenance_id=8,page=1,has_more=False,items=[]))
    monkeypatch.setattr(MaintenanceExecutionService,'execute',op)
    assert mounted.request('GET',PATH+'?page=1').status_code==200
    assert op.call_args.kwargs['company_id']==101 and op.call_args.kwargs['maintenance_id']==8

@pytest.mark.parametrize('fault,code',[('session',401),('origin',403),('query',403),('actor',422),('date',422),('boolean',422)])
def test_write_admission_rejects_untrusted_fields_and_origin(mounted,monkeypatch,fault,code):
    op=Mock();monkeypatch.setattr(MaintenanceExecutionService,'execute',op)
    kwargs=dict(json=BODY);path='/api/v1/maintenance/8/execution'
    if fault=='session':kwargs['authenticated']=False
    elif fault=='origin':kwargs['headers']={'Origin':'https://foreign.invalid'}
    elif fault=='query':path+='?company=99'
    else:kwargs['json']=BODY|({'actor_user_id':99} if fault=='actor' else {'started_at':'2026-12-08T12:00:00Z'} if fault=='date' else {'assignee_user_id':True})
    assert mounted.request('POST',path,**kwargs).status_code==code;op.assert_not_called()

def test_conflict_maps_409(mounted,monkeypatch):
    monkeypatch.setattr(MaintenanceExecutionService,'execute',Mock(side_effect=RecordConflict('MAINTENANCE_VERSION_CONFLICT')))
    assert mounted.request('POST','/api/v1/maintenance/8/execution',json=BODY).status_code==409

@pytest.mark.parametrize('method',['PUT','PATCH','DELETE'])
def test_generic_mutations_stay_closed(mounted,method):
    assert mounted.request(method,'/api/v1/maintenance/8/execution',json=BODY).status_code==404


def test_actual_runtime_refuses_insufficient_permissions_and_other_company(mounted):
    assert mounted.request('POST','/api/v1/maintenance/8/execution',json=BODY).status_code==403
    assert mounted.request('GET',PATH,headers={'X-Company-ID':'999'}).status_code==403


def test_full_execution_read_and_start_contract_are_serialized_without_generic_route_interception(mounted,monkeypatch):
    view=dict(maintenance_id=8,company_id=101,equipment_id=303,status='planned',version=0,managed=False,
        assignee_user_id=None,assignee_label=None,started_by_user_id=None,started_at=None,completed_by_user_id=None,completed_at=None,
        completion_report=None,action_taken=None,outcome=None,downtime_minutes=None,cost=None,events=[],assignments=[])
    op=Mock(return_value=view);monkeypatch.setattr(MaintenanceExecutionService,'execute',op)
    response=mounted.request('GET','/api/v1/maintenance/8/execution')
    assert response.status_code==200 and response.json()==view and response.headers['cache-control']=='no-store'
    started='2026-12-08T12:00:00Z'
    op.return_value=view|dict(status='in_progress',version=1,managed=True,assignee_user_id=17,started_by_user_id=17,started_at=started,
        events=[dict(version=1,action='START',from_status='planned',to_status='in_progress',actor_user_id=17,actor_label=None,occurred_at=started,payload=dict(assignee_user_id=17))])
    response=mounted.request('POST','/api/v1/maintenance/8/execution',json=BODY)
    assert response.status_code==200 and response.json()['events'][0]['actor_user_id']==17
    assert op.call_args.kwargs['command'].action=='START'
