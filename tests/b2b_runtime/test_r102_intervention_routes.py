from unittest.mock import Mock
import pytest
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case,offline
from app.services.r102_intervention import R102InterventionService
from app.services.r102_history import RecordConflict

PATH='r102-recommendations/1/maintenance'
VIEW=dict(recommendation_id=1,company_id=101,equipment_id=303,decision_status='ACTION_REQUIRED',tracking_version=1,source_synthetic=True,intervention=None)
BODY=dict(expected_tracking_version=1,title='Contrôle thermique',maintenance_type='preventive',priority='low')


def test_full_route_mount_and_origin_contract(mounted,monkeypatch):
    op=Mock(return_value=VIEW);monkeypatch.setattr(R102InterventionService,'execute',op)
    assert mounted.request('GET',PATH).json()==VIEW
    op.return_value=VIEW|dict(intervention=dict(maintenance_id=77,title=BODY['title'],maintenance_type='preventive',priority='low',status='planned',planned_at=None,created_by_user_id=17,creator_label=None,created_at='2026-12-08T08:00:00Z'))
    assert mounted.request('POST',PATH,json=BODY).status_code==201
    assert op.call_args.kwargs['company_id']==101 and op.call_args.kwargs['equipment_id']==303
    assert op.call_args.kwargs['command'].priority=='low'


@pytest.mark.parametrize('fault,expected',[('session',401),('origin',403),('query',403),('actor',422),('status',422),('version',422)])
def test_rejected_admission_never_invokes_creation(mounted,monkeypatch,fault,expected):
    op=Mock();monkeypatch.setattr(R102InterventionService,'execute',op);kwargs=dict(json=BODY);path=PATH
    if fault=='session':kwargs['authenticated']=False
    elif fault=='origin':kwargs['headers']={'Origin':'https://foreign.invalid'}
    elif fault=='query':path+='?unexpected=1'
    else:kwargs['json']=BODY|({'actor_user_id':99} if fault=='actor' else {'status':'completed'} if fault=='status' else {'expected_tracking_version':False})
    assert mounted.request('POST',path,**kwargs).status_code==expected;op.assert_not_called()


def test_duplicate_is_409_and_unauthorized_runtime_stays_closed(mounted,monkeypatch):
    assert mounted.request('POST',PATH,json=BODY).status_code==403
    monkeypatch.setattr(R102InterventionService,'execute',Mock(side_effect=RecordConflict('R102_INTERVENTION_EXISTS')))
    assert mounted.request('POST',PATH,json=BODY).status_code==409


@pytest.mark.parametrize('method',['PATCH','DELETE','PUT'])
def test_new_path_does_not_enable_execution_or_generic_mutation(mounted,method):
    assert mounted.request(method,PATH,json=BODY).status_code==404
