"""Sensitive UI operations on existing PostgreSQL in the same disposable schema harness."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from uuid import uuid4
import base64
import pytest
from sqlalchemy import event,text,select
from sqlalchemy.exc import DBAPIError
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.b2b_runtime import create_route_runtime
from app.application_session_store import session_reference
from app.services.ingestion_management import IngestionManagementService
from app.services.ingestion import IngestionError
from app.schemas.ingestion import SourceCommand,canonical
from app.models.ingestion import IngestionSource
from app.api.routes.ingestion_management import create_ingestion_management_router
from ingestion.test_postgres import isolated,command


@pytest.fixture(scope='module')
def management(isolated):
    x=isolated
    tables=['local_users','external_identities','company_memberships','membership_permissions','local_credentials','application_sessions']
    secret=base64.urlsafe_b64encode(b'm'*32).rstrip(b'=').decode()
    foreign=base64.urlsafe_b64encode(b'n'*32).rstrip(b'=').decode()
    reference=session_reference(secret);other=session_reference(foreign)
    with x.owner.begin() as c:
        c.exec_driver_sql(f'SET LOCAL search_path TO "{x.name}",pg_catalog')
        for table in tables:
            c.exec_driver_sql(f'CREATE TABLE "{x.name}".{table} (LIKE public.{table} INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING INDEXES)')
        sql=(Path(__file__).resolve().parents[2]/'backend/ingestion_migrations/management_writer_csv.sql').read_text(encoding='utf-8').replace('public.',f'"{x.name}".')
        c.execute(text(sql))
        c.exec_driver_sql(f'GRANT EXECUTE ON FUNCTION "{x.name}".ing012_manage_source_v1(text,integer,text,text,integer,jsonb,text) TO ui47_app')
        for table in tables:
            c.exec_driver_sql(f'GRANT SELECT ON "{x.name}".{table} TO ui47_app')
        for table,column in [('local_users','id'),('external_identities','id'),('company_memberships','id'),('membership_permissions','membership_id'),('application_sessions','secret_digest')]:
            c.exec_driver_sql(f'GRANT UPDATE({column}) ON "{x.name}".{table} TO ui47_app')
        stamp=c.exec_driver_sql('SELECT clock_timestamp()').scalar_one()-timedelta(minutes=1)
        for uid,ref in [(1,reference),(2,other)]:
            credential=uuid4()
            c.execute(text("INSERT INTO local_users(id,state) VALUES(:id,'active')"),dict(id=uid))
            c.execute(text("INSERT INTO external_identities(id,user_id,issuer,subject) VALUES(:id,:id,'urn:industrial-predict:local-password:v1',:subject)"),dict(id=uid,subject=str(credential)))
            c.execute(text("INSERT INTO local_credentials(user_id,credential_id,external_identity_id,email,password_hash) VALUES(:id,:credential,:id,:email,'$argon2id$isolated')"),dict(id=uid,credential=credential,email=f'isolated{uid}@example.invalid'))
            c.execute(text("INSERT INTO company_memberships(id,user_id,company_id,state,role) VALUES(:id,:id,:id,'active','company_admin')"),dict(id=uid))
            for permission in ['companies:read','assets:read','measurements:read','memberships:manage','permissions:manage']:
                c.execute(text("INSERT INTO membership_permissions(membership_id,permission,role) VALUES(:id,:permission,'company_admin')"),dict(id=uid,permission=permission))
            c.execute(text('''INSERT INTO application_sessions(secret_digest,csrf_digest,user_id,external_identity_id,
                authenticated_at,created_at,last_activity_at,absolute_expires_at,idle_timeout_seconds,absolute_timeout_seconds,contract_version)
                VALUES(:digest,:csrf,:id,:id,:stamp,:stamp,:stamp,:expiry,3600,28800,'b2b-session-v1')'''),dict(digest=ref.digest,csrf='b'*64,id=uid,stamp=stamp,expiry=stamp+timedelta(hours=8)))
        c.execute(text("INSERT INTO company_memberships(id,user_id,company_id,state,role) VALUES(3,2,1,'active','company_admin')"))
        for permission in ['companies:read','assets:read','measurements:read','memberships:manage','permissions:manage']:
            c.execute(text("INSERT INTO membership_permissions(membership_id,permission,role) VALUES(3,:permission,'company_admin')"),dict(permission=permission))
    def rewrite(conn,cursor,statement,parameters,context,executemany):
        # Every schema-qualified runtime query is redirected before execution; no public DML.
        return statement.replace('public.',f'"{x.name}".').replace('search_path = public',f'search_path = "{x.name}",pg_catalog').replace('search_path TO "public"',f'search_path TO "{x.name}"'),parameters
    event.listen(x.app_engine,'before_cursor_execute',rewrite,retval=True)
    runtime=create_route_runtime(sql=x.runtime,locking='postgresql')
    service=IngestionManagementService(runtime,lambda sql:None)
    app=FastAPI();app.state.sql_runtime=x.runtime;app.state.b2b_auth_runtime=runtime;app.state.ingestion_management_service=service
    app.include_router(create_ingestion_management_router(runtime=runtime,service=service,profile=SimpleNamespace(origin='https://localhost:4443',check=lambda s:None)))
    try:
        yield SimpleNamespace(x=x,runtime=runtime,service=service,app=app,reference=reference,other=other,secret=secret,foreign=foreign)
    finally:event.remove(x.app_engine,'before_cursor_execute',rewrite)


def config(company=1,sensor=1):
    return SourceCommand.model_validate(dict(company_id=company,name='UI SYNTHETIC source',data_origin='synthetic_test',
        mapping={'temp':dict(sensor_id=sensor,unit='°C')},permissions=['measurements:ingest','ingestion:read']))


def test_actual_browser_session_create_rotate_revoke_and_confidential_reads(management):
    m=management
    with TestClient(m.app,base_url='https://localhost:4443') as client:
        client.headers.update({'Authorization':'Bearer '+m.secret,'X-Company-ID':'1','Origin':'https://localhost:4443'})
        result=client.post('/api/v1/ingestion-management/sources',json=config().model_dump())
        assert result.status_code==200, result.text
        value=result.json();sid=value['source']['id'];token=value['token'];assert value['source']['mapping'][0]['sensor_name']=='SYNTHETIC temperature'
        listing=client.get('/api/v1/ingestion-management/sources');assert listing.status_code==200
        assert token not in listing.text and 'secret_digest' not in listing.text
        detail=client.get('/api/v1/ingestion-management/sources/'+sid);assert 'token' not in detail.json()
        assert client.post('/api/v1/ingestion-management/sources/'+sid+'/rotate',json={'expected_version':1,'confirmed':False}).status_code==422
        rotation=client.post('/api/v1/ingestion-management/sources/'+sid+'/rotate',json={'expected_version':1,'confirmed':True})
        assert rotation.status_code==200,rotation.text
        renewed=rotation.json()['token'];assert renewed!=token
        with pytest.raises(IngestionError):m.x.service.admit(token,command(),100)
        assert client.post('/api/v1/ingestion-management/sources/'+sid+'/rotate',json={'expected_version':1,'confirmed':True}).status_code==409
        revoke=client.post('/api/v1/ingestion-management/sources/'+sid+'/revoke',json={'expected_version':2,'confirmed':True})
        assert revoke.status_code==200 and 'token' not in revoke.json()
        with pytest.raises(IngestionError):m.x.service.receipt(renewed,str(uuid4()))
        with m.x.operator() as db:
            stored=db.get(IngestionSource,sid);assert token not in str(stored.audit) and renewed not in str(stored.audit)


def test_foreign_sources_scope_and_csrf_are_refused(management):
    m=management
    result=m.service.write(m.reference,1,'create',command=config());sid=result['source']['id']
    from app.core.caller_session import CallerForbidden
    with pytest.raises(CallerForbidden):m.service.write(m.reference,2,'create',command=config(2,2))
    with pytest.raises(IngestionError):m.service.read(m.other,2,'sources',{},sid=sid)
    with pytest.raises(IngestionError):m.service.write(m.reference,1,'create',command=config(1,2))
    with TestClient(m.app,base_url='https://localhost:4443') as client:
        client.headers.update({'Authorization':'Bearer '+m.secret,'X-Company-ID':'1'})
        assert client.post('/api/v1/ingestion-management/sources',json=config().model_dump()).status_code==403
        assert client.get('/api/v1/ingestion-management/sources?page=1&page=2').status_code==403


def test_management_permission_revocation_blocks_bounded_sql_itself(management):
    m=management
    # Remove only one local fixture grant, never a public membership permission.
    with m.x.operator() as db:db.execute(text("DELETE FROM membership_permissions WHERE membership_id=1 AND permission='permissions:manage'"))
    from app.core.caller_session import CallerForbidden
    with pytest.raises(CallerForbidden):m.service.write(m.reference,1,'create',command=config())
    with m.x.runtime.session() as db:
        db.execute(text(f'SET LOCAL search_path TO "{m.x.name}",pg_catalog'))
        with pytest.raises(DBAPIError):db.execute(text('''SELECT public.ing012_manage_source_v1(:ref,1,'create',:id,0,CAST(:config AS jsonb),:digest)'''),dict(ref=m.reference.digest,id=str(uuid4()),config=canonical(config().model_dump()),digest='d'*64))
    # Read still available with the three explicit industrial reads.
    assert m.service.read(m.reference,1,'sources',{})['can_manage'] is False
    with m.x.operator() as db:db.execute(text("INSERT INTO membership_permissions VALUES(1,'permissions:manage','company_admin')"))


def test_history_filters_names_receipt_and_human_read_after_technical_revocation(management):
    m=management;created=m.service.write(m.reference,1,'create',command=config());sid=created['source']['id'];token=created['token']
    receipt,_=m.x.service.admit(token,command(stamp=datetime(2026,12,22,11,59,tzinfo=timezone.utc)),100)
    listing=m.service.read(m.reference,1,'batches',{'source_id':sid,'status':'COMPLETED'})
    assert listing['counts']['inserted']==1 and listing['items'][0]['source_name']=='UI SYNTHETIC source'
    m.service.write(m.reference,1,'revoke',sid=sid,expected=1)
    detail=m.service.read(m.reference,1,'batches',{},sid=receipt['batch_id'])
    assert detail['source']['state']=='REVOKED' and detail['receipt']['lines'][0]['context']['sensor_name']=='SYNTHETIC temperature'
    with pytest.raises(IngestionError):m.service.read(m.other,2,'batches',{},sid=receipt['batch_id'])
    with pytest.raises(IngestionError):m.service.read(m.reference,1,'batches',{'status':'FAILED'})


def test_management_recheck_rolls_back_without_delivering_secret(management,monkeypatch):
    m=management;original=m.runtime._caller;calls=[]
    with m.x.operator() as db:before=db.execute(text('SELECT count(*) FROM ingestion_sources')).scalar_one()
    from app.core.caller_session import CallerForbidden
    def deny(db,reference,now):
        calls.append(1)
        if len(calls)==2:raise CallerForbidden()
        return original(db,reference,now)
    monkeypatch.setattr(m.runtime,'_caller',deny)
    with pytest.raises(CallerForbidden):m.service.write(m.reference,1,'create',command=config())
    with m.x.operator() as db:assert db.execute(text('SELECT count(*) FROM ingestion_sources')).scalar_one()==before


def test_two_managers_cannot_rotate_the_same_version_twice(management):
    from concurrent.futures import ThreadPoolExecutor
    m=management;created=m.service.write(m.reference,1,'create',command=config());sid=created['source']['id']
    def rotate(reference):
        try:return m.service.write(reference,1,'rotate',sid=sid,expected=1)
        except IngestionError as error:return error.status
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(rotate,ref) for ref in (m.reference,m.other)]
        results=[f.result(timeout=15) for f in futures]
    assert sum(isinstance(x,dict) for x in results)==1 and 409 in results
    assert m.service.read(m.reference,1,'sources',{},sid=sid)['source']['version']==2


def test_measurement_provenance_is_scoped_original_and_read_only(management):
    m=management;created=m.service.write(m.reference,1,'create',command=config());sid=created['source']['id']
    receipt,_=m.x.service.admit(created['token'],command(stamp=datetime(2026,12,22,11,58,tzinfo=timezone.utc)),100)
    mid=receipt['lines'][0]['measurement_id']
    m.service.write(m.reference,1,'revoke',sid=sid,expected=1)
    captured=[]
    def capture(conn,cursor,statement,parameters,context,executemany):captured.append(statement.lstrip().upper())
    event.listen(m.x.app_engine,'before_cursor_execute',capture)
    try:
        value=m.service.read(m.reference,1,'measurement-provenance',{},sid=mid)
        historical=m.service.read(m.reference,1,'measurement-provenance',{},sid=900)
        assert value['documented'] is True and value['provenance']['batch_id']==receipt['batch_id']
        assert value['provenance']['channel']=='REST_JSON' and value['provenance']['source_state']=='REVOKED'
        assert value['provenance']['declared_origin']=='synthetic_test' and value['provenance']['qualification']=='NOT_QUALIFIED'
        assert historical==dict(measurement_id=900,company_id=1,documented=False,provenance=None)
        assert not any(s.startswith(('INSERT','UPDATE','DELETE','TRUNCATE','ALTER','CREATE')) for s in captured)
    finally:event.remove(m.x.app_engine,'before_cursor_execute',capture)
    with pytest.raises(IngestionError) as exc:m.service.read(m.other,2,'measurement-provenance',{},sid=mid)
    assert exc.value.status==404
    with pytest.raises(IngestionError) as exc:m.service.read(m.reference,1,'measurement-provenance',{},sid=2147483647)
    assert exc.value.status==404


def test_measurement_provenance_http_requires_read_permissions_and_session(management):
    m=management
    with TestClient(m.app,base_url='https://localhost:4443') as client:
        client.headers.update({'Origin':'https://localhost:4443','X-Company-ID':'1'})
        assert client.get('/api/v1/ingestion-management/measurements/900/provenance').status_code==401
        client.headers['Authorization']='Bearer '+m.secret
        assert client.get('/api/v1/ingestion-management/measurements/900/provenance').json()['documented'] is False
        with m.x.operator() as db:db.execute(text("DELETE FROM membership_permissions WHERE membership_id=1 AND permission='measurements:read'"))
        try:
            response=client.get('/api/v1/ingestion-management/measurements/900/provenance')
            assert response.status_code==403 and 'provenance' not in response.json()
        finally:
            with m.x.operator() as db:db.execute(text("INSERT INTO membership_permissions VALUES(1,'measurements:read','company_admin')"))
