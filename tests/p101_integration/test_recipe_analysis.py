"""Existing P101 HTTP/service/evaluator with the real recipe verifier and SQL doubles."""
from dataclasses import replace
from datetime import datetime
from unittest.mock import Mock
import pytest
from app.schemas.p101_analysis import AnalysisRequest
from app.services.p101_analysis import P101AnalysisService
from app.services.p101_recipe_provenance import ThermalRecipeVerifier
from p101_integration.test_analysis import case, db, no_live_database, no_writes
from p101_integration import test_analysis as suite
from p101_integration.test_recipe_provenance import source


@pytest.mark.parametrize('tamper', [False, True])
def test_recipe_uses_original_sql_snapshot_and_real_evaluator(case,source,tamper):
    case.db.chain[0].update(company_id=2,site_company_id=2,site_id=3,equipment_site_id=3,
                           equipment_id=4,sensor_equipment_id=4,sensor_id=5)
    sql_rows=[dict(r,timestamp=datetime.fromisoformat(r['timestamp'])) for r in source.rows]
    case.db.target[:]=[sql_rows[-1]]
    case.db.refs[:]=sql_rows[:-1]
    if tamper:
        case.db.refs[0]['value']=999
        source.rows[0]['value']=999
    case.db.session.connection.return_value=case.db.connection
    case.db.session.execute.side_effect=source.session.execute.side_effect
    original=case.db.connection.execute.side_effect
    def execute(sql,*args):
        if "current_setting('transaction_read_only')," in str(sql):
            result=Mock();result.one.return_value=('on','repeatable read');return result
        return original(sql)
    case.db.connection.execute.side_effect=execute
    case.port.member=replace(case.port.member,company_id=2)
    verifier=ThermalRecipeVerifier(source.path,source.digest)
    service=P101AnalysisService(caller_provider=case.provider,connection_context=Mock(),
        provenance_verifier=verifier,clock=lambda:source.now,allow_synthetic=True)
    service._read=case.port.read
    case.service=service
    # The existing FastAPI route retains its service binding.
    from fastapi import FastAPI
    from app.api.routes.p101_analysis import create_p101_analysis_router
    case.app=FastAPI()
    case.app.include_router(create_p101_analysis_router(service=service,session_resolver=lambda _:case.port.reference),prefix='/api/v1')
    case.request=AnalysisRequest(company_id=2,site_id=3,sensor_id=5,target_measurement_id=11,cutoff_utc=source.request.cutoff_utc)
    with suite.TestClient(case.app) as client:
        response=client.post('/api/v1/equipments/4/p101-analysis',json=case.request.model_dump(mode='json'))
    assert response.status_code==(503 if tamper else 200),response.text
    if not tamper:
        body=response.json()
        assert body['status']=='COMPUTED' and body['score']==1 and body['synthetic'] is True
        assert body['statistics']['mean']==40 and len(body['reference_ids'])==10
        assert body['persisted'] is False
        advice = body['recommendation']
        assert advice['status'] == 'RECOMMENDED'
        assert advice['provenance']['synthetic'] is True
        assert advice['evidence']['statistics']['absolute_deviation'] == 25
        assert any('synthétiques' in limit for limit in advice['limits'])
    no_writes(case)
