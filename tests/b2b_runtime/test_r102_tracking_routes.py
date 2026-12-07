from unittest.mock import Mock
import pytest
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline
from app.services.r102_tracking import R102TrackingService
from app.services.r102_history import RecordConflict

PENDING=dict(recommendation_id=1,company_id=101,equipment_id=303,status='PENDING',version=0,
    owner_user_id=None,taken_at=None,events=[])
BODY=dict(action='TAKE_OWNERSHIP',expected_version=0)
PATH='r102-recommendations/1/tracking'


def test_real_assembly_resolves_tracking_reads_and_commands(mounted,monkeypatch):
    operation=Mock(return_value=PENDING);monkeypatch.setattr(R102TrackingService,'execute',operation)
    assert mounted.request('GET',PATH).json()==PENDING
    assert mounted.request('POST',PATH,json=BODY).status_code==200
    assert operation.call_args.kwargs['company_id']==101
    assert operation.call_args.kwargs['equipment_id']==303
    assert operation.call_args.kwargs['record_id']==1
    assert operation.call_args.kwargs['command'].expected_version==0


@pytest.mark.parametrize('fault,status', [('session',401),('origin',403),('query',403),('actor',422),('version',422),('action',422)])
def test_tracking_admission_is_not_weakened(mounted,monkeypatch,fault,status):
    op=Mock();monkeypatch.setattr(R102TrackingService,'execute',op)
    kwargs=dict(json=BODY);path=PATH
    if fault=='session':kwargs['authenticated']=False
    elif fault=='origin':kwargs['headers']={'Origin':'https://foreign.invalid'}
    elif fault=='query':path+='?unexpected=1'
    elif fault=='actor':kwargs['json']=BODY|dict(owner_user_id=99)
    elif fault=='version':kwargs['json']=BODY|dict(expected_version=True)
    else:kwargs['json']=BODY|dict(action='REJECTED')
    assert mounted.request('POST',path,**kwargs).status_code==status
    op.assert_not_called()


def test_conflict_is_409_and_private_storage_failures_are_not_exposed(mounted,monkeypatch):
    monkeypatch.setattr(R102TrackingService,'execute',Mock(side_effect=RecordConflict('R102_ALREADY_UNDER_REVIEW')))
    assert mounted.request('POST',PATH,json=BODY).status_code==409
    monkeypatch.setattr(R102TrackingService,'execute',Mock(side_effect=RuntimeError('private details')))
    r=mounted.request('GET',PATH);assert r.status_code==503 and 'private details' not in r.text


def test_real_runtime_refuses_tracking_before_reading_outside_grants(mounted):
    assert mounted.request('GET',PATH).status_code==403
    assert mounted.request('POST',PATH,json=BODY).status_code==403
    assert mounted.state.committed==0


@pytest.mark.parametrize('action',['CONFIRM_ACTION','REJECT'])
def test_decision_command_uses_same_admission_and_normalized_contract(mounted,monkeypatch,action):
    op=Mock(return_value=PENDING);monkeypatch.setattr(R102TrackingService,'execute',op)
    response=mounted.request('POST',PATH,json=dict(action=action,expected_version=1,comment='  motif valide  '))
    assert response.status_code==200
    assert op.call_args.kwargs['command'].comment=='motif valide'
    assert op.call_args.kwargs['command'].action==action


@pytest.mark.parametrize('comment',[None,'','   ','\u00a0'])
def test_http_rejection_blank_is_422_without_service_call(mounted,monkeypatch,comment):
    op=Mock();monkeypatch.setattr(R102TrackingService,'execute',op)
    assert mounted.request('POST',PATH,json=dict(action='REJECT',expected_version=0,comment=comment)).status_code==422
    op.assert_not_called()
