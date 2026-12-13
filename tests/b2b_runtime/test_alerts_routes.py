"""Real local-professional route assembly; existing isolated session fixture."""
from unittest.mock import Mock
import pytest
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline
from app.services import alerts
from app.schemas.alerts import AlertIndicators


@pytest.fixture
def admitted(mounted, monkeypatch):
    mounted.state.permissions.extend(['assets:read','measurements:read'])
    read=Mock(return_value=AlertIndicators(total=0,new=0,acknowledged=0,critical_new=None))
    monkeypatch.setattr(alerts,'read',read)
    mounted.alerts_read=read
    return mounted


def test_list_detail_indicators_real_assembly(admitted):
    for suffix in ('','/1','/indicators'):
        response=admitted.request('GET','/api/v1/alerts'+suffix)
        assert response.status_code==200,response.text
    assert admitted.alerts_read.call_count==3 and admitted.state.committed==0
    assert admitted.request('GET','/alerts/1').status_code==200


@pytest.mark.parametrize('permission',['assets:read','measurements:read','predictions:read'])
def test_each_read_permission_required(admitted,permission):
    admitted.state.permissions.remove(permission)
    assert admitted.request('GET','/api/v1/alerts').status_code==403
    admitted.alerts_read.assert_not_called()


def test_no_session_and_foreign_scope(admitted):
    assert admitted.request('GET','/api/v1/alerts',authenticated=False).status_code==401
    assert admitted.request('GET','/api/v1/alerts',headers={'X-Company-ID':'999'}).status_code==403
    assert admitted.request('GET','/api/v1/alerts',headers={'Origin':'https://foreign.invalid'}).status_code==403
    admitted.alerts_read.assert_not_called()


def test_read_only_account_cannot_acknowledge(admitted):
    if 'maintenance:write' in admitted.state.permissions: admitted.state.permissions.remove('maintenance:write')
    assert admitted.request('POST','/api/v1/alerts/1/acknowledgement',json={}).status_code==403
    admitted.alerts_read.assert_not_called()
    assert admitted.state.committed==0


def test_ack_uses_verified_actor_commits_once_and_requires_fresh_permissions(admitted, monkeypatch):
    ack=Mock();monkeypatch.setattr(alerts,'acknowledge',ack)
    assert admitted.request('POST','/api/v1/alerts/1/acknowledgement',json={}).status_code==200
    assert ack.call_args.args[1:4]==(101,1,17)
    assert admitted.state.committed==1
    def revoke(*args): admitted.state.permissions.remove('maintenance:write')
    ack.side_effect=revoke
    assert admitted.request('POST','/api/v1/alerts/1/acknowledgement',json={}).status_code==403
    assert admitted.state.committed==1


def test_ack_body_cannot_supply_actor_date_or_company(admitted):
    for body in ({'actor_user_id':8},{'acknowledged_at':'2026-12-01T00:00:00Z'},{'company_id':999}):
        assert admitted.request('POST','/api/v1/alerts/1/acknowledgement',json=body).status_code==422
    assert admitted.state.committed==0


def test_duplicate_query_and_unsafe_methods_rejected(admitted):
    assert admitted.request('GET','/api/v1/alerts?status=NEW&status=ACKNOWLEDGED').status_code==403
    assert admitted.request('DELETE','/api/v1/alerts/1').status_code==404
