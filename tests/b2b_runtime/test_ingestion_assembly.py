"""Existing professional assembly: opt-in machine channel and unchanged generic refusals."""
from contextlib import nullcontext
import json
from unittest.mock import Mock
import pytest
from fastapi import FastAPI
import httpx
from app.local_auth_runtime import install_local_professional
from app.core.b2b_browser import BrowserAuthProfile
from b2b_runtime.test_runtime import case, offline, SECRET


@pytest.mark.parametrize('enabled', [False,True])
def test_machine_channel_is_explicit_and_generic_writes_stay_closed(case,tmp_path,monkeypatch,enabled):
    origin='https://localhost:4443'
    (tmp_path/'index.html').write_text('<html>offline</html>')
    (tmp_path/'local-auth-profile.json').write_text(json.dumps(dict(profile='local-auth',origin=origin)))
    monkeypatch.setattr('app.local_auth_runtime.create_route_runtime',lambda **kw:case.runtime)
    monkeypatch.setattr('app.ingestion_activation.qualify',lambda c:None)
    monkeypatch.setattr('app.ingestion_activation.qualify_management',lambda c:None)
    case.sql.engine.connect=lambda:nullcontext(None)
    service=Mock();service.admit.return_value=({'state':'COMPLETED'},False)
    monkeypatch.setattr('app.services.ingestion.IngestionService',lambda **kw:service)
    app=FastAPI();app.state.sql_runtime=case.sql
    install_local_professional(app,sql=case.sql,profile=BrowserAuthProfile(origin,Mock(return_value=None)),build=tmp_path,ingestion=enabled,ingestion_management=enabled)
    async def exercise():
      async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=origin) as client:
        body=dict(schema_version='ingestion-v1',batch_key='b1',events=[dict(event_id='e1',sensor_ref='temp',observed_at='2026-12-22T12:00:00Z',value=65,unit='°C',quality='good')])
        response=await client.post('/api/v1/ingestion/batches',json=body,headers={'Authorization':'Bearer test-machine-token'})
        assert response.status_code==(201 if enabled else 404),response.text
        assert (await client.post('/api/v1/measurements',json={})).status_code==403
        assert (await client.patch('/api/v1/measurements/1',json={})).status_code==403
        assert (await client.post('/api/v1/ingestion/sources',json={})).status_code==404
        assert (await client.get('/api/v1/ingestion/batches')).status_code==404
        assert (await client.get('/data-acquisition?company_id=101')).status_code==200
        protected=await client.get('/api/v1/ingestion-management/sources',headers={'Origin':origin,'X-Company-ID':'101','Authorization':'Bearer '+SECRET})
        assert protected.status_code==(403 if enabled else 404)
        missing=await client.get('/api/v1/ingestion-management/sources',headers={'Origin':origin,'X-Company-ID':'101'})
        assert missing.status_code==(401 if enabled else 404)
        provenance='/api/v1/ingestion-management/measurements/43/provenance'
        assert (await client.get(provenance,headers={'Origin':origin,'X-Company-ID':'101'})).status_code==(401 if enabled else 404)
        assert (await client.get(provenance,headers={'Origin':origin,'X-Company-ID':'101','Authorization':'Bearer '+SECRET})).status_code==(403 if enabled else 404)
        for path in ('/api/v1/ingestion-management/refusals','/api/v1/ingestion-management/refusals/00000000-0000-0000-0000-000000000001'):
            assert (await client.get(path,headers={'Origin':origin,'X-Company-ID':'101'})).status_code==(401 if enabled else 404)
            assert (await client.get(path,headers={'Origin':origin,'X-Company-ID':'101','Authorization':'Bearer '+SECRET})).status_code==(403 if enabled else 404)
            assert (await client.post(path,headers={'Origin':origin,'X-Company-ID':'101'},json={})).status_code==404
        csv='/api/v1/ingestion-management/csv/preview'
        assert (await client.post(csv,headers={'Origin':origin,'X-Company-ID':'101'},json={})).status_code==(401 if enabled else 404)
        assert (await client.post(csv,headers={'Origin':origin,'X-Company-ID':'101','Authorization':'Bearer '+SECRET},json={})).status_code==(403 if enabled else 404)
    case.client.loop.run_until_complete(exercise())
    assert case.state.committed==0
