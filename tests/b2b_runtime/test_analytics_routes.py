from unittest.mock import Mock
import pytest
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline
from app.services import analytics

@pytest.fixture
def admitted(mounted,monkeypatch):
    mounted.state.permissions.extend(['companies:read','assets:read','measurements:read'])
    call=Mock(return_value={'scope':{'company_id':101}});monkeypatch.setattr(analytics,'read',call)
    mounted.analytics_read=call;return mounted

def test_actual_assembly_read_only_and_shell(admitted):
    assert admitted.request('GET','/api/v1/analytics?company_id=101&start_time=x&end_time=y').status_code==200
    assert admitted.request('GET','/analytics').status_code==200
    assert admitted.state.committed==0 and admitted.analytics_read.call_args.args[1]==101

@pytest.mark.parametrize('permission',['companies:read','assets:read','measurements:read','predictions:read'])
def test_every_permission_before_business(admitted,permission):
    admitted.state.permissions.remove(permission)
    assert admitted.request('GET','/api/v1/analytics').status_code==403
    admitted.analytics_read.assert_not_called()

def test_identity_origin_duplicates_and_unsafe_methods(admitted):
    assert admitted.request('GET','/api/v1/analytics',authenticated=False).status_code==401
    assert admitted.request('GET','/api/v1/analytics',headers={'X-Company-ID':'999'}).status_code==403
    assert admitted.request('GET','/api/v1/analytics',headers={'Origin':'https://foreign.invalid'}).status_code==403
    assert admitted.request('GET','/api/v1/analytics?company_id=101&company_id=101').status_code==403
    for method in ('POST','PATCH','DELETE'):assert admitted.request(method,'/api/v1/analytics').status_code in (403,404,405)
    admitted.analytics_read.assert_not_called();assert admitted.state.committed==0
