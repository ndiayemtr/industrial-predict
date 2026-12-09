"""Actual local-auth mounting and filtering, synthetic session admission only."""
from unittest.mock import Mock
import pytest
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline
from app.services.maintenance_effectiveness import MaintenanceEffectivenessService
from app.services.r102_history import RecordConflict

PATH='/api/v1/maintenance/8/effectiveness'
BODY=dict(expected_version=2,before_hours=72,after_hours=72)


def view():
    return dict(id=1,maintenance_id=8,company_id=101,equipment_id=303,sequence=1,
                actor_user_id=17,actor_label=None,evaluated_at='2026-12-09T12:00:00Z',rules_version='r102-effectiveness-v1',
                outcome='INSUFFICIENT_DATA',evidence_sha256='a'*64,evidence=dict(outcome='INSUFFICIENT_DATA'))


def test_routes_reach_specific_handler_and_abstention_remains_explicit(mounted,monkeypatch):
    op=Mock(return_value=dict(items=[],page=1,has_more=False))
    monkeypatch.setattr(MaintenanceEffectivenessService,'execute',op)
    assert mounted.request('GET',PATH+'?page=1').status_code==200
    assert op.call_args.kwargs['company_id']==101
    op.return_value=view()
    response=mounted.request('POST',PATH,json=BODY)
    assert response.status_code==201 and response.json()['outcome']=='INSUFFICIENT_DATA'
    assert response.headers['cache-control']=='no-store'
    assert mounted.request('GET',PATH+'/1').json()['id']==1
    assert op.call_args.kwargs['evaluation_id']==1


@pytest.mark.parametrize('fault,code',[('session',401),('origin',403),('query',403),('actor',422),('outcome',422),('boolean',422),('duplicate',403)])
def test_admission(mounted,monkeypatch,fault,code):
    op=Mock();monkeypatch.setattr(MaintenanceEffectivenessService,'execute',op)
    kwargs=dict(json=BODY);path=PATH
    if fault=='session':kwargs['authenticated']=False
    elif fault=='origin':kwargs['headers']={'Origin':'https://foreign.invalid'}
    elif fault=='query':path+='?company_id=999'
    elif fault=='duplicate':path+='?page=1&page=2'
    else:kwargs['json']=BODY|({'actor_user_id':99} if fault=='actor' else {'outcome':'EFFECTIVE'} if fault=='outcome' else {'before_hours':True})
    assert mounted.request('POST',path,**kwargs).status_code==code
    op.assert_not_called()


@pytest.mark.parametrize('method',['PUT','PATCH','DELETE'])
def test_mutations_stay_closed(mounted,method):
    assert mounted.request(method,PATH,json=BODY).status_code==404


def test_real_runtime_permissions_company_and_error_mapping(mounted,monkeypatch):
    assert mounted.request('POST',PATH,json=BODY).status_code==403
    assert mounted.request('GET',PATH,headers={'X-Company-ID':'999'}).status_code==403
    monkeypatch.setattr(MaintenanceEffectivenessService,'execute',Mock(side_effect=RecordConflict('MAINTENANCE_CHANGED_DURING_EVALUATION')))
    assert mounted.request('POST',PATH,json=BODY).status_code==409
    monkeypatch.setattr(MaintenanceEffectivenessService,'execute',Mock(side_effect=LookupError()))
    assert mounted.request('GET',PATH+'/999').status_code==404
