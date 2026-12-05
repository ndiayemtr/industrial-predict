"""HTTP admission/serialization in the existing AUTH-MVP assembly, SQL doubles."""
from unittest.mock import Mock
import pytest
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline
from p101_integration.test_r102_history import case as history_case
from app.services.r102_history import R102HistoryService, RecordConflict
from app.core.caller_session import CallerForbidden


@pytest.fixture
def contract(history_case):
    result=history_case.service.record(reference='test',equipment_id=4,company_id=2,request=history_case.request)
    # Mounted runtime uses company101/equipment303; adapt the trusted service double consistently.
    payload=result.model_dump(mode='json')
    row=payload['record'];row.update(company_id=101,equipment_id=303)
    row['snapshot']['equipment_id']=303
    row['snapshot']['recommendation']['evidence']['equipment_id']=303
    return history_case.request.model_dump(mode='json') | {'analysis':history_case.request.analysis.model_dump(mode='json') | {'company_id':101,'site_id':202}},payload


def test_real_routes_serialize_record_list_and_detail(mounted,contract,monkeypatch):
    body,result=contract
    # Return typed objects so POST selects the actual HTTP201/200 contract.
    from app.schemas.r102_record import RecordResult
    writer=Mock(return_value=RecordResult.model_validate(result))
    monkeypatch.setattr(R102HistoryService,'record',writer)
    response=mounted.request('POST','r102-recommendations',json=body)
    assert response.status_code==201 and response.json()==result
    writer.return_value=writer.return_value.model_copy(update={'created':False})
    assert mounted.request('POST','r102-recommendations',json=body).status_code==200
    reader=Mock(return_value=dict(items=[result['record']],total=1,page=1,page_size=20,pages=1))
    monkeypatch.setattr(R102HistoryService,'read',reader)
    assert mounted.request('GET','r102-recommendations?page=1&page_size=20').json()['total']==1
    reader.return_value=result['record']
    assert mounted.request('GET','r102-recommendations/1').json()['recorded_at'].endswith('Z')
    assert reader.call_args.kwargs['company_id']==101 and reader.call_args.kwargs['equipment_id']==303


@pytest.mark.parametrize('fault,status',[('origin',403),('no_session',401),('query',403),('client_advice',422)])
def test_record_admission_and_untrusted_fields(mounted,contract,monkeypatch,fault,status):
    body,_=contract
    writer=Mock();monkeypatch.setattr(R102HistoryService,'record',writer)
    kwargs={'json':body};suffix='r102-recommendations'
    if fault=='origin':kwargs['headers']={'Origin':'https://foreign.invalid'}
    elif fault=='no_session':kwargs['authenticated']=False
    elif fault=='query':suffix+='?unexpected=1'
    else:kwargs['json']=body|{'recommendation':{}}
    assert mounted.request('POST',suffix,**kwargs).status_code==status
    writer.assert_not_called()


@pytest.mark.parametrize('error,status',[(RecordConflict('R102_STALE_ANALYSIS'),409),(CallerForbidden(),403),
    (LookupError(),404),(RuntimeError('private sql diagnostic'),503)])
def test_failures_are_explicit_and_do_not_leak_private_details(mounted,contract,monkeypatch,error,status):
    body,_=contract;monkeypatch.setattr(R102HistoryService,'record',Mock(side_effect=error))
    response=mounted.request('POST','r102-recommendations',json=body)
    assert response.status_code==status and 'private sql' not in response.text


def test_real_history_service_refuses_missing_read_grants(mounted):
    assert mounted.request('GET','r102-recommendations').status_code==403
    assert mounted.state.committed==0


def test_real_record_service_refuses_missing_write_grant_before_analysis(mounted,contract):
    body,_=contract
    mounted.state.permissions.extend(['assets:read','measurements:read'])
    mounted.state.permissions.remove('maintenance:write')
    assert mounted.request('POST','r102-recommendations',json=body).status_code==403
    assert 'scope' not in mounted.state.calls and mounted.state.committed==0
