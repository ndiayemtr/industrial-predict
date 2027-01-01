"""Targeted end-to-end evidence in a disposable schema on the daily DEV server."""
import base64
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from uuid import uuid4
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select,text
from sqlalchemy.exc import DBAPIError
from ingestion.test_postgres import isolated,source,command,count,NOW
from ingestion.test_management_postgres import management,config
from app.api.routes.ingestion import create_ingestion_router
from app.models.ingestion import IngestionRefusal
from app.services.ingestion_refusals import record_api
from app.services.ingestion import IngestionError


@pytest.fixture(scope='module')
def journal(management):
    m=management
    from ingestion_migrate import render
    sql=render('ing_0003_csv_sources:ing_0004_refusals').replace('public.',f'"{m.x.name}".').replace('BEGIN;','').replace('COMMIT;','')
    with m.x.owner.begin() as c:
        c.exec_driver_sql(f'SET LOCAL search_path TO "{m.x.name}",pg_catalog')
        c.exec_driver_sql(sql)
        c.exec_driver_sql(f'GRANT SELECT, INSERT ON "{m.x.name}".ingestion_refusals TO ui47_app')
    return m


def test_api_late_rollback_logged_once_without_measures_or_payload(journal):
    m=journal; x=m.x; sid,token=source(x)
    app=FastAPI();app.state.ingestion_service=x.service
    app.include_router(create_ingestion_router(service=x.service,profile=SimpleNamespace(origin='https://localhost:4443')))
    cmd=command(stamp=NOW-timedelta(seconds=30))
    cmd=cmd.model_copy(update={'events':[cmd.events[0],cmd.events[0].model_copy(update={'sensor_ref':'PRIVATE_FOREIGN','event_id':'PRIVATE_EVENT'})]})
    before=count(x)
    with TestClient(app,base_url='https://localhost:4443') as client:
        result=client.post('/api/v1/ingestion/batches',headers={'Authorization':'Bearer '+token},json=cmd.model_dump(mode='json'))
        assert result.status_code==403
        rid=result.json()['detail']['correlation_id']
        with x.operator() as db:
            row=db.get(IngestionRefusal,rid)
            assert row.source_id==sid and row.company_id==1 and row.channel=='REST_JSON'
            assert row.diagnostics['position']==2
            assert 'PRIVATE' not in str(row.diagnostics) and token not in str(row.diagnostics)
        assert count(x)==before
        # Source id spoofing and wrong secret never create tenant evidence.
        result=client.post('/api/v1/ingestion/batches',headers={'Authorization':'Bearer '+token[:-3]+'BAD'},json=cmd.model_dump(mode='json'))
        assert result.status_code==401
        with x.operator() as db:assert db.get(IngestionRefusal,result.json()['detail']['correlation_id']) is None


def test_csv_preview_200_errors_confirm_and_envelope_refusals(journal):
    m=journal
    result=m.service.write(m.reference,1,'create',command=config())
    sid=result['source']['id'];before=count(m.x)
    headers={'Origin':'https://localhost:4443','X-Company-ID':'1','Authorization':'Bearer '+m.secret}
    cmd=dict(source_id=sid,profile='csv-v1-comma-dot',filename='PRIVATE.csv',content_base64=base64.b64encode(b'sensor_ref,observed_at,value,unit,quality\ntemp,2026-12-22T12:00:00Z,PRIVATE,deg,good\n').decode())
    with TestClient(m.app,base_url='https://localhost:4443') as client:
        preview=client.post('/api/v1/ingestion-management/csv/preview',headers=headers,json=cmd)
        assert preview.status_code==200 and not preview.json()['can_confirm'],preview.text
        assert preview.json()['refusal_recorded'] is True and preview.json()['refusal_id']
        result=client.post('/api/v1/ingestion-management/csv/confirm',headers=headers,json=cmd)
        assert result.status_code==409
        rid=result.json()['detail']['correlation_id']
        detail=client.get('/api/v1/ingestion-management/refusals/'+rid,headers=headers)
        assert detail.status_code==200 and detail.json()['refusal']['channel']=='CSV_CONFIRM'
        assert 'PRIVATE' not in detail.text
        result=client.post('/api/v1/ingestion-management/csv/preview',headers=headers,json={})
        assert result.status_code==422
        with m.x.operator() as db:
            rows=db.execute(select(IngestionRefusal).where(IngestionRefusal.source_id==sid)).scalars().all()
            assert {r.channel for r in rows}=={'CSV_PREVIEW','CSV_CONFIRM'}
            assert next(r for r in rows if r.channel=='CSV_PREVIEW').diagnostics['errors'][0]['row']==2
            assert db.get(IngestionRefusal,result.json()['detail']['correlation_id']).source_id is None
    assert count(m.x)==before


def test_pagination_filters_rbac_tenant_isolation_and_immutability(journal):
    m=journal;sid,token=source(m.x)
    for _ in range(3):record_api(m.x.service,token,422,IngestionError(422,'INGESTION_UNIT_MISMATCH',position=1).detail)
    headers={'Origin':'https://localhost:4443','X-Company-ID':'1','Authorization':'Bearer '+m.secret}
    path='/api/v1/ingestion-management/refusals'
    with TestClient(m.app,base_url='https://localhost:4443') as client:
        query=dict(source_id=sid,channel='REST_JSON',code='INGESTION_UNIT_MISMATCH',page_size=2)
        first=client.get(path,headers=headers,params=query);assert first.status_code==200,first.text
        page=first.json();assert page['total']==3 and len(page['items'])==2 and page['pages']==2
        second=client.get(path,headers=headers,params={**query,'page':2}).json()
        assert len(second['items'])==1 and not {x['id'] for x in page['items']} & {x['id'] for x in second['items']}
        rid=page['items'][0]['id'];stamp=page['items'][0]['received_at']
        assert client.get(path,headers=headers,params={**query,'end_time':stamp}).json()['total']<3
        for query in ({'page_size':101},{'start_time':'2026-01-01'},{'channel':'CSV'},{'code':'PRIVATE'},{'start_time':stamp,'end_time':stamp},{'unexpected':'value'}):
            assert client.get(path,headers=headers,params=query).status_code==422
        other={**headers,'Authorization':'Bearer '+m.foreign,'X-Company-ID':'2'}
        assert client.get(path+'/'+rid,headers=other).status_code==404
        assert client.get(path,headers=other,params={'source_id':sid}).status_code==404
        assert client.get(path,headers={**headers,'X-Company-ID':'2'}).status_code==403
        assert client.get(path,headers={'X-Company-ID':'1'}).status_code==401
        # Existing reader permissions suffice; removal takes effect server-side without new grants.
        with m.x.operator() as db:db.execute(text("DELETE FROM membership_permissions WHERE membership_id=1 AND permission IN ('memberships:manage','permissions:manage')"))
        try:
            assert client.get(path,headers=headers).status_code==200
            with m.x.operator() as db:db.execute(text("DELETE FROM membership_permissions WHERE membership_id=1 AND permission='measurements:read'"))
            assert client.get(path,headers=headers).status_code==403
        finally:
            with m.x.operator() as db:
                for permission in ('memberships:manage','permissions:manage','measurements:read'):
                    db.execute(text("INSERT INTO membership_permissions(membership_id,permission,role) VALUES(1,:p,'company_admin')"),dict(p=permission))
    for sql in ('UPDATE ingestion_refusals SET code=code','DELETE FROM ingestion_refusals','TRUNCATE ingestion_refusals'):
        with pytest.raises(DBAPIError):
            with m.x.operator() as db:db.execute(text(sql))
