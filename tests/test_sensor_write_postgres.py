"""Real session authorization + HTTP + application SQL role, disposable PG schema.

Only test-engine SQL is redirected to a UUID schema; no public data changes.
There is no second database/container/environment or application auth shortcut.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import os
import json
from pathlib import Path
import re
import sys
from threading import Event
import time
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event, select, text, inspect
from sqlalchemy.orm import Session, sessionmaker

from app.api.routes.sensor_write import create_sensor_write_router, ProfessionalSensorCreate
from app.api.routes.professional_business import create_professional_business_router
from app.application_session_store import PostgresApplicationSessionStore
from app.b2b_runtime import B2BRouteRuntime
from app.core.authorization import VerifiedIdentity, AccountState
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import AdmissionDecision, Outcome, Reason
from app.core.database_runtime import SqlRuntime
from app.models import Company, Site, Equipment, Sensor
from app.models.professional_account import LocalUserRecord, ExternalIdentityRecord, MembershipRecord, MembershipPermissionRecord
from app.models.application_session import ApplicationSessionRecord
from app.services.sensor_write import SensorWriteService
from app.sensor_write_activation import SQL_PATH, qualify

ORIGIN = 'https://127.0.0.1:4443'
BASE = dict(name='SYNTHETIC sensor',code='SEN-WRITE-TEST',sensor_type='temperature',unit='°C',equipment_id=1)


@pytest.fixture(scope='module')
def engines():
    if os.environ.get('SEN_WRITE_POSTGRES_QUALIFY') != '1':
        pytest.skip('Explicit Sensors PostgreSQL qualification required')
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'infra/development'))
    import manage,auth_mvp
    config=manage.load_config('D:/integration/industrial-predict/development/config.json')
    owner=auth_mvp.engine(config,'admin'); app=auth_mvp.engine(config,'app')
    with owner.connect() as c:
        auth_mvp.identity(c,config,'admin',revision='rbac_042_permissions')
    yield owner,app
    app.dispose(); owner.dispose()


@pytest.fixture
def scope(engines, request, tmp_path, monkeypatch):
    owner,app_engine=engines
    schema='senwrite_test_'+uuid4().hex
    assert re.fullmatch(r'senwrite_test_[a-f0-9]{32}',schema)
    models=(Company,Site,Equipment,Sensor,LocalUserRecord,ExternalIdentityRecord,MembershipRecord,MembershipPermissionRecord,ApplicationSessionRecord)
    with owner.begin() as c:
        c.exec_driver_sql(f'CREATE SCHEMA {schema} AUTHORIZATION ui47_migrator')
        c.exec_driver_sql('SET LOCAL ROLE ui47_migrator')
        c.exec_driver_sql(f'GRANT USAGE ON SCHEMA {schema} TO ui47_app')
        conn=c.execution_options(schema_translate_map={None:schema})
        Company.metadata.create_all(conn,tables=[m.__table__ for m in models],checkfirst=False)
        c.exec_driver_sql(f'CREATE TABLE {schema}.alembic_version (version_num text PRIMARY KEY)')
        c.exec_driver_sql(f"INSERT INTO {schema}.alembic_version VALUES ('rbac_042_permissions')")
        c.exec_driver_sql(f'GRANT SELECT ON ALL TABLES IN SCHEMA {schema} TO ui47_app')
        # Reproduce the existing session lock/DML contract on disposable tables.
        for table in ('local_users','external_identities','company_memberships','membership_permissions'):
            identifier='membership_id' if table=='membership_permissions' else 'id'
            c.exec_driver_sql(f'GRANT UPDATE ({identifier}) ON {schema}.{table} TO ui47_app')
        c.exec_driver_sql(f'GRANT INSERT,UPDATE ON {schema}.application_sessions TO ui47_app')
        c.exec_driver_sql(f'GRANT UPDATE (id) ON {schema}.sites,{schema}.equipments TO ui47_app')
        c.exec_driver_sql(SQL_PATH.read_text(encoding='utf-8').replace('public.',schema+'.'), execution_options={'no_parameters':True})
    callbacks=[]
    def cleanup():
        for callback in callbacks:
            if event.contains(app_engine,'before_cursor_execute',callback):
                event.remove(app_engine,'before_cursor_execute',callback)
        with owner.begin() as c:
            c.exec_driver_sql(f'DROP SCHEMA {schema} CASCADE')
        assert schema not in inspect(owner).get_schema_names()
    request.addfinalizer(cleanup)
    owner_test=owner.execution_options(schema_translate_map={None:schema})
    with Session(owner_test) as db:
        for i in (1,2):
            db.add(Company(id=i,name='SYNTHETIC',code=f'C{i}')); db.flush()
            db.add(Site(id=i,company_id=i,name='SYNTHETIC',code=f'S{i}')); db.flush()
            db.add(Equipment(id=i,site_id=i,name='SYNTHETIC',code=f'E{i}',equipment_type='pump')); db.flush()
        for user,company,role,grant in ((1,1,'company_admin',True),(2,1,'technician',True),(3,1,'reader',False),(4,2,'company_admin',True)):
            db.add(LocalUserRecord(id=user,state='active')); db.flush()
            db.add(ExternalIdentityRecord(id=user,user_id=user,issuer='https://session.example.test',subject=f'user-{user}'))
            db.add(MembershipRecord(id=user,user_id=user,company_id=company,role=role,state='active')); db.flush()
            for p in ('companies:read','assets:read'):
                db.add(MembershipPermissionRecord(membership_id=user,role=role,permission=p))
            if grant:
                db.execute(text(f'INSERT INTO {schema}.sensor_write_grants VALUES (:id,true,true)'),dict(id=user))
        db.commit()
    # Only this engine's connections rewrite explicit public SQL. ORM compilation
    # uses the same UUID schema; assertions forbid unredirected business SQL.
    def redirect(conn,cursor,statement,parameters,context,executemany):
        statement=statement.replace('public.',schema+'.').replace('search_path = public',f'search_path = {schema}')
        def value(item):
            if isinstance(item,str):
                return schema if item=='public' else item.replace('public.',schema+'.')
            return item
        if isinstance(parameters,dict):
            parameters={k:value(v) for k,v in parameters.items()}
        elif isinstance(parameters,tuple):
            parameters=tuple(value(v) for v in parameters)
        return statement,parameters
    event.listen(app_engine,'before_cursor_execute',redirect,retval=True)
    callbacks.append(redirect)
    engine=app_engine.execution_options(schema_translate_map={None:schema})
    with engine.connect() as c:
        qualify(c)  # Actual extension qualification, with the effective app role.
    sql=SqlRuntime(engine,sessionmaker(bind=engine,autoflush=False))
    def guard(candidate):
        assert candidate is sql
    identities={i:VerifiedIdentity(i,'https://session.example.test',f'user-{i}',AccountState.ACTIVE) for i in (1,2,3,4)}
    identity=[identities[1]]
    admission=NS(admit=lambda:AdmissionDecision(Outcome.READY,Reason.VALID,identity[0]))
    sessions=PostgresApplicationSessionStore(sql,admission_provider=admission,locking='postgresql',clock=lambda:datetime.now(timezone.utc))
    tokens={}
    for i in identities:
        identity[0]=identities[i]
        tokens[i]=sessions.create().secret
    runtime=B2BRouteRuntime(sql=sql,sessions=sessions)
    profile=BrowserAuthProfile(ORIGIN,guard)
    from app.local_auth_runtime import install_local_professional
    (tmp_path/'index.html').write_text('<html>Synthetic Sensors test</html>')
    (tmp_path/'local-auth-profile.json').write_text(json.dumps(dict(profile='local-auth',origin=ORIGIN)))
    monkeypatch.setattr('app.local_auth_runtime.create_route_runtime',lambda **kwargs:runtime)
    web=FastAPI(); web.state.sql_runtime=sql
    install_local_professional(web,sql=sql,profile=profile,build=tmp_path,sensors_write=True,locking='postgresql')
    service=web.state.sensor_write_service
    def request(method,path='/api/v1/sensors',*,user=1,company=1,headers=None,**kwargs):
        h={'Origin':ORIGIN,'Sec-Fetch-Site':'same-origin','X-Company-ID':str(company)}
        if user: h['Authorization']='Bearer '+tokens[user]
        h.update(headers or {})
        with TestClient(web,base_url=ORIGIN) as client:
            return client.request(method,path,headers=h,**kwargs)
    x=NS(schema=schema,owner=owner,owner_test=owner_test,sql=sql,runtime=runtime,service=service,web=web,request=request)
    yield x


def count(x,table):
    assert table in ('sensors','sensor_write_audit')
    with x.owner.connect() as c:
        return c.exec_driver_sql(f'SELECT count(*) FROM {x.schema}.{table}').scalar_one()


def test_http_committed_create_read_patch_and_stale_version(scope):
    x=scope
    created=x.request('POST',json=BASE); assert created.status_code==201,created.text
    first=created.json(); path=f"/api/v1/sensors/{first['id']}"
    loaded=x.request('GET',path); assert loaded.status_code==200,loaded.text
    assert loaded.json()==first
    changed=x.request('PATCH',path,json={'name':'Changed','description':None},headers={'If-Match':first['write_version']})
    assert changed.status_code==200,changed.text
    again=x.request('GET',path).json(); assert again['name']=='Changed' and again['write_version']!=first['write_version']
    assert count(x,'sensors')==1 and count(x,'sensor_write_audit')==2
    stale=x.request('PATCH',path,json={'name':'LOST'},headers={'If-Match':first['write_version']})
    assert stale.status_code==409 and stale.json()['detail']['code']=='SENSOR_STALE_VERSION'
    assert x.request('GET',path).json()==again and count(x,'sensor_write_audit')==2
    assert x.request('PATCH',path,json={'name':'No version'}).status_code==428
    duplicate=x.request('POST',json=BASE)
    assert duplicate.status_code==409 and duplicate.json()['detail']['code']=='SENSOR_CODE_CONFLICT'
    assert count(x,'sensors')==1


@pytest.mark.parametrize('user,company,equipment,status',[(None,1,1,401),(3,1,1,403),(1,2,2,403),(1,1,2,403),(4,2,1,403)])
def test_denied_commands_never_write(scope,user,company,equipment,status):
    response=scope.request('POST',user=user,company=company,json=BASE|{'equipment_id':equipment})
    assert response.status_code==status,response.text
    assert count(scope,'sensors')==count(scope,'sensor_write_audit')==0


def test_foreign_sensor_and_immutable_fields(scope):
    x=scope; created=x.request('POST',json=BASE).json(); path=f"/api/v1/sensors/{created['id']}"
    assert x.request('PATCH',path,user=4,company=2,json={'name':'Foreign'},headers={'If-Match':created['write_version']}).status_code==404
    for field,value in [('equipment_id',2),('sensor_type','other'),('unit','other'),('name',None)]:
        assert x.request('PATCH',path,json={field:value},headers={'If-Match':created['write_version']}).status_code==422
    assert x.request('GET',path).json()==created


def test_two_authenticated_writers_same_version_only_one_commit(scope):
    x=scope; row=x.request('POST',json=BASE).json(); path=f"/api/v1/sensors/{row['id']}"
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda user:x.request('PATCH',path,user=user,json={'name':f'Writer {user}'},headers={'If-Match':row['write_version']}),(1,2)))
    assert sorted(r.status_code for r in results)==[200,409],[r.text for r in results]
    assert count(x,'sensor_write_audit')==2


def test_two_authenticated_creates_unique_code(scope):
    x=scope
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda user:x.request('POST',user=user,json=BASE),(1,2)))
    assert sorted(r.status_code for r in results)==[201,409],[r.text for r in results]
    assert count(x,'sensors')==count(x,'sensor_write_audit')==1


def test_audit_failure_rolls_back_whole_sensor(scope):
    x=scope
    def fail(conn,cursor,statement,parameters,context,executemany):
        if 'sensor_write_audit' in statement and statement.lstrip().startswith('INSERT'):
            raise RuntimeError('Injected audit failure')
    event.listen(x.sql.engine,'before_cursor_execute',fail)
    try:
        response=x.request('POST',json=BASE)
        assert response.status_code==503
    finally:
        event.remove(x.sql.engine,'before_cursor_execute',fail)
    assert count(x,'sensors')==count(x,'sensor_write_audit')==0
    assert x.request('POST',json=BASE).status_code==201


def test_before_commit_authorization_is_rechecked(scope,monkeypatch):
    x=scope; original=x.runtime._allowed; calls=[]
    def allowed(caller,company,permissions):
        calls.append(1)
        return len(calls)<2 and original(caller,company,permissions)
    monkeypatch.setattr(x.runtime,'_allowed',allowed)
    response=x.request('POST',json=BASE)
    assert response.status_code==403 and len(calls)==2
    assert count(x,'sensors')==count(x,'sensor_write_audit')==0


def test_commit_acknowledgement_lost_no_retry_and_durable_audit(scope):
    x=scope
    from sqlalchemy.exc import OperationalError
    def lost(session):
        raise OperationalError('hidden',{},RuntimeError('Simulated acknowledgement lost'))
    event.listen(x.sql._factory,'after_commit',lost)
    try:
        response=x.request('POST',json=BASE)
        assert response.status_code==503,response.text
        assert 'hidden' not in response.text and 'SQL' not in response.text
    finally:
        event.remove(x.sql._factory,'after_commit',lost)
    assert count(x,'sensors')==count(x,'sensor_write_audit')==1
    assert x.request('POST',json=BASE).status_code==409
    assert count(x,'sensors')==1


def test_application_role_cannot_delete_change_immutable_fields_or_grant_itself(scope):
    x=scope
    from sqlalchemy.exc import ProgrammingError
    for sql in ('DELETE FROM public.sensors','UPDATE public.sensors SET equipment_id=2',
                'UPDATE public.sensors SET sensor_type=\'x\'',
                'INSERT INTO public.sensor_write_grants VALUES (3,true,true)',
                'UPDATE public.sensor_write_grants SET can_create=true',
                'DELETE FROM public.sensor_write_audit'):
        with x.sql.engine.connect() as c:
            with pytest.raises(ProgrammingError):
                c.exec_driver_sql(sql)


def test_qualification_rejects_widened_sensor_acl(scope):
    x=scope
    with x.owner.begin() as c:
        c.exec_driver_sql('SET LOCAL ROLE ui47_migrator')
        c.exec_driver_sql(f'GRANT DELETE ON {x.schema}.sensors TO ui47_app')
    with x.sql.engine.connect() as c, pytest.raises(ValueError):
        qualify(c)


def test_explicit_grant_revoked_before_request_refuses_write(scope):
    x=scope
    with x.owner.begin() as c:
        c.exec_driver_sql(f'UPDATE {x.schema}.sensor_write_grants SET can_create=false,can_update=false WHERE membership_id=1')
    result=x.request('GET','/api/v1/sensors/write-capabilities')
    assert result.status_code==200 and result.json()==dict(company_id=1,can_create=False,can_update=False)
    assert x.request('POST',json=BASE).status_code==403
    assert count(x,'sensors')==0


@pytest.mark.parametrize('method,path', [('DELETE','/api/v1/sensors/1'),('PUT','/api/v1/sensors/1'),
    ('POST','/api/v1/sites'),('PATCH','/api/v1/equipments/1'),('POST','/api/v1/measurements')])
def test_other_business_writes_and_sensor_delete_keep_read_only_guard(scope,method,path):
    response=scope.request(method,path,json={})
    assert response.status_code==403 and response.json()=={'detail':'READ_ONLY_WORKSPACE'}


@pytest.mark.parametrize('headers', [{'Origin':'https://foreign.invalid'},{'Sec-Fetch-Site':'cross-site'}])
def test_write_requires_same_origin(scope,headers):
    response=scope.request('POST',json=BASE,headers=headers)
    assert response.status_code==403 and count(scope,'sensors')==0


def test_grant_revocation_serializes_with_in_flight_authenticated_write(scope,monkeypatch):
    x=scope; admitted=Event(); release=Event(); revoker_started=Event(); pid=[]
    original=x.service._grant; first=[True]
    def pause(db,caller,company):
        result=original(db,caller,company)
        if first[0]:
            first[0]=False; admitted.set(); assert release.wait(15)
        return result
    monkeypatch.setattr(x.service,'_grant',pause)
    def revoke():
        with x.owner.begin() as c:
            pid.append(c.exec_driver_sql('SELECT pg_backend_pid()').scalar_one()); revoker_started.set()
            c.exec_driver_sql(f'UPDATE {x.schema}.sensor_write_grants SET can_create=false,can_update=false WHERE membership_id=1')
    with ThreadPoolExecutor(max_workers=2) as pool:
        writer=pool.submit(x.request,'POST',json=BASE)
        assert admitted.wait(10)
        revocation=pool.submit(revoke); assert revoker_started.wait(5)
        try:
            deadline=time.monotonic()+5; blocked=False
            while time.monotonic()<deadline:
                with x.owner.connect() as c:
                    blocked=bool(c.execute(text('SELECT pg_blocking_pids(:pid)'),dict(pid=pid[0])).scalar_one())
                if blocked: break
                time.sleep(.02)
            assert blocked, 'Native grant revocation must wait for the authorized user lock'
        finally:
            release.set()
        result=writer.result(timeout=15); revocation.result(timeout=15)
    assert result.status_code==201,result.text
    assert x.request('POST',json=BASE|{'code':'AFTER-REVOCATION'}).status_code==403
    assert count(x,'sensors')==count(x,'sensor_write_audit')==1
