"""Read-only origin projection: company predicates and R102 permission gate."""
from datetime import datetime,timezone
from unittest.mock import Mock
import pytest
from core.test_professional_business import data,case,authenticate
from app.api.routes import professional_business as business
from app.services.r102_intervention import read_maintenance_origin
from app.models.r102_record import R102Record
from app.models.r102_intervention import R102MaintenanceLink
from app.services.r102_history import READ

def test_origin_query_is_bounded_and_read_only(data):
    R102Record.__table__.create(data.bind);R102MaintenanceLink.__table__.create(data.bind)
    now=datetime.now(timezone.utc)
    data.add(R102Record(id=501,company_id=101,equipment_id=101,sensor_id=101,target_measurement_id=101,rule_id='R102-THERMAL-P101',rule_version='1.0.0',synthetic=True,author_user_id=1,recorded_at=now,deduplication_key='a'*64,snapshot={}))
    data.add(R102MaintenanceLink(recommendation_id=501,company_id=101,equipment_id=101,maintenance_id=101,tracking_version=1,created_by_user_id=1,created_at=now,creation_payload={}))
    data.flush()
    assert read_maintenance_origin(data,company_id=101,equipment_id=101,maintenance_id=101)==dict(recommendation_id=501,company_id=101,equipment_id=101,site_id=101,source_synthetic=True)
    assert read_maintenance_origin(data,company_id=102,equipment_id=101,maintenance_id=101) is None
    assert read_maintenance_origin(data,company_id=101,equipment_id=102,maintenance_id=101) is None
    assert read_maintenance_origin(data,company_id=101,equipment_id=101,maintenance_id=102) is None

@pytest.mark.parametrize('allowed',[False,True])
def test_origin_only_exposed_after_additional_r102_read_authorization(case,monkeypatch,allowed):
    monkeypatch.setattr('app.b2b_runtime.event.listen',Mock());monkeypatch.setattr('app.b2b_runtime.event.remove',Mock())
    case.app.include_router(business.create_professional_business_router(runtime=case.runtime,profile=case.profile))
    token=authenticate(case,1).json()['session_token'];headers={'X-Company-ID':'101'}
    monkeypatch.setattr(business,'read_business',Mock(return_value={'id':17,'equipment_id':101}))
    read=Mock(return_value=dict(recommendation_id=4,company_id=101,equipment_id=101,site_id=202,source_synthetic=True))
    monkeypatch.setattr('app.services.r102_intervention.read_maintenance_origin',read)
    original=case.runtime._allowed
    monkeypatch.setattr(case.runtime,'_allowed',lambda caller,company,permissions:allowed if permissions==READ else original(caller,company,permissions))
    response=case.request('GET','/api/v1/maintenance/17',token=token,headers=headers)
    assert response.status_code==200
    assert ('r102_origin' in response.json()) is allowed
    assert read.call_count==int(allowed)
    assert case.request('GET','/api/v1/maintenance/17',token=token,headers={'X-Company-ID':'102'}).status_code==403
    assert read.call_count==int(allowed)
