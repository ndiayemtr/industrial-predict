"""Existing qualified DEV server, disposable schema only; no public DML or sequence use."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
import os
import re
from threading import Event as ThreadEvent
import time
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, text, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import DBAPIError
from app.models.company import Company
from app.models.site import Site
from app.models.equipment import Equipment
from app.models.sensor import Sensor
from app.models.measurement import Measurement
from app.models.ingestion import IngestionSource, IngestionBatch, IngestionLine
from app.core.database_runtime import SqlRuntime
from app.schemas.ingestion import BatchCommand, SourceCommand
from app.services.ingestion import IngestionService, IngestionError, provision, change_credential
from app.api.routes.professional_business import read_business
from app.api.routes.ingestion import create_ingestion_router

NOW = datetime(2026,12,22,12,tzinfo=timezone.utc)


@pytest.fixture(scope='module')
def isolated():
    if os.environ.get('ING012_POSTGRES_QUALIFY') != '1':
        pytest.skip('Explicit isolated PostgreSQL qualification required')
    import manage, auth_mvp
    from ingestion_migrate import render
    config = manage.load_config(os.environ['ING012_DEV_CONFIG'])
    owner = auth_mvp.engine(config, 'admin')
    app_engine = auth_mvp.engine(config, 'app')
    name = 'ing012_test_' + uuid4().hex
    assert re.fullmatch(r'ing012_test_[0-9a-f]{32}', name)
    created = False
    try:
        with owner.begin() as c:
            auth_mvp.identity(c, config, 'admin', revision='rbac_042_permissions')
            c.exec_driver_sql(f'CREATE SCHEMA "{name}"'); created = True
            c.exec_driver_sql(f'SET LOCAL search_path TO "{name}",pg_catalog')
            # Fresh ORM tables create fresh LOCAL sequences. Never LIKE public defaults.
            Company.metadata.create_all(c, tables=[Company.__table__, Site.__table__, Equipment.__table__, Sensor.__table__, Measurement.__table__], checkfirst=False)
            ddl = render().replace('public.', f'"{name}".').replace('BEGIN;', '').replace('COMMIT;', '')
            c.exec_driver_sql(ddl)
            role = c.dialect.identifier_preparer.quote(manage.db_url(config, 'app').username)
            c.exec_driver_sql(f'GRANT USAGE ON SCHEMA "{name}" TO {role}')
            c.exec_driver_sql(f'GRANT SELECT ON ALL TABLES IN SCHEMA "{name}" TO {role}')
            c.exec_driver_sql(f'GRANT INSERT ON "{name}".measurements, "{name}".ingestion_batches, "{name}".ingestion_lines TO {role}')
            for table in ('ingestion_sources', 'sensors', 'equipments', 'sites'):
                c.exec_driver_sql(f'GRANT UPDATE(id) ON "{name}".{table} TO {role}')
            c.exec_driver_sql(f'GRANT USAGE ON ALL SEQUENCES IN SCHEMA "{name}" TO {role}')
            with Session(c) as db:
                for cid in (1,2):
                    db.add(Company(id=cid,name=f'SYNTHETIC ING012 {cid}',code=f'ING{cid}')); db.flush()
                    db.add(Site(id=cid,company_id=cid,name='SYNTHETIC site',code=f'S{cid}')); db.flush()
                    db.add(Equipment(id=cid,site_id=cid,name='SYNTHETIC asset',code=f'E{cid}',equipment_type='pump')); db.flush()
                    db.add(Sensor(id=cid,equipment_id=cid,name='SYNTHETIC temperature',code=f'T{cid}',sensor_type='temperature',unit='°C')); db.flush()
                db.add(Measurement(id=900,sensor_id=1,timestamp=NOW-timedelta(days=1),value=65,quality='good'))
                db.flush()
        runtime = SqlRuntime(app_engine, sessionmaker(bind=app_engine, autoflush=False, expire_on_commit=False))
        @contextmanager
        def operator():
            with owner.begin() as c:
                c.exec_driver_sql(f'SET LOCAL search_path TO "{name}",pg_catalog')
                with Session(c,autoflush=False) as db:
                    yield db
                    db.flush()
        service = IngestionService(sql=runtime,guard=lambda s: None,clock=lambda:NOW,schema=name)
        yield SimpleNamespace(owner=owner, app_engine=app_engine, name=name, operator=operator, service=service, runtime=runtime)
    finally:
        app_engine.dispose()
        if created:
            assert re.fullmatch(r'ing012_test_[0-9a-f]{32}', name)
            with owner.begin() as c:
                c.exec_driver_sql(f'DROP SCHEMA "{name}" CASCADE')
        owner.dispose()


def source(x, company=1, permissions=None, **options):
    config = SourceCommand.model_validate(dict(company_id=company,name='SYNTHETIC ING012 qualification',
        data_origin='synthetic_test',
        mapping={'temp':dict(sensor_id=company,unit='°C')},permissions=permissions or ['measurements:ingest','ingestion:read']) | options)
    with x.operator() as db:
        src, token = provision(db,config,'isolated-test-operator',NOW)
        identifier = src.id
    return identifier, token


def command(key=None, stamp=None, eid=None, value=65, **changes):
    event = dict(event_id=eid or str(uuid4()),sensor_ref='temp',observed_at=(stamp or NOW-timedelta(hours=2)).isoformat(),value=value,unit='°C',quality='suspect') | changes
    return BatchCommand.model_validate(dict(schema_version='ingestion-v1',batch_key=key or str(uuid4()),events=[event]))


def count(x):
    with x.operator() as db:
        return tuple(db.execute(text(f'SELECT count(*) FROM {table}')).scalar_one() for table in ('measurements','ingestion_batches','ingestion_lines'))


def test_real_api_to_business_read_and_receipt(isolated):
    x = isolated; sid, token = source(x)
    app = FastAPI(); app.state.ingestion_service=x.service
    app.include_router(create_ingestion_router(service=x.service,profile=SimpleNamespace(origin='https://localhost:4443')))
    cmd = command(stamp=NOW-timedelta(seconds=1))
    with TestClient(app,base_url='https://localhost:4443') as client:
        client.headers['Authorization']='Bearer '+token
        result=client.post('/api/v1/ingestion/batches',json=cmd.model_dump(mode='json'))
        assert result.status_code==201, result.text
        receipt=result.json(); mid=receipt['lines'][0]['measurement_id']
        assert receipt['counts']==dict(total=1,inserted=1,repeated=0,rejected=0)
        assert client.get('/api/v1/ingestion/batches/'+receipt['batch_id']).json()==receipt
        assert client.post('/api/v1/ingestion/batches',json=cmd.model_dump(mode='json')).status_code==200
    with x.operator() as db:
        item=read_business(db,'measurements',1,{},mid)
        assert item['value']==65 and item['quality']=='suspect' and item['sensor_id']==1
        with pytest.raises(Exception) as exc: read_business(db,'measurements',2,{},mid)
        assert exc.value.status_code==404
        stored=db.get(IngestionSource,sid)
        assert token not in str(stored.config) and token not in stored.secret_digest and token not in str(stored.audit)


def test_event_replay_conflicts_and_history_unchanged(isolated):
    x=isolated; _,token=source(x); cmd=command(stamp=NOW-timedelta(seconds=2))
    a,_=x.service.admit(token,cmd,100)
    before=count(x)
    repeat=cmd.model_copy(update={'batch_key':str(uuid4())})
    b,_=x.service.admit(token,repeat,100)
    assert b['counts']['repeated']==1 and b['lines'][0]['measurement_id']==a['lines'][0]['measurement_id']
    changed=command(key=cmd.batch_key,stamp=NOW-timedelta(seconds=2),eid=cmd.events[0].event_id,value=66)
    with pytest.raises(IngestionError) as exc: x.service.admit(token,changed,100)
    assert exc.value.status==409
    changed=changed.model_copy(update={'batch_key':str(uuid4())})
    with pytest.raises(IngestionError) as exc: x.service.admit(token,changed,100)
    assert exc.value.detail['code']=='INGESTION_EVENT_CONFLICT'
    before=count(x)
    with pytest.raises(IngestionError) as exc: x.service.admit(token,command(stamp=NOW-timedelta(days=1)),100)
    assert exc.value.status==409 and count(x)==before
    with x.operator() as db:
        assert db.get(Measurement,900).value==65
        assert db.execute(select(IngestionLine).where(IngestionLine.measurement_id==900)).first() is None


def test_atomic_late_rejection_and_db_failure(isolated,monkeypatch):
    x=isolated; _,token=source(x); cmd=command(stamp=NOW-timedelta(seconds=3))
    bad=cmd.events[0].model_copy(update={'event_id':'bad','sensor_ref':'foreign'})
    cmd=cmd.model_copy(update={'events':[cmd.events[0],bad]}); before=count(x)
    with pytest.raises(IngestionError): x.service.admit(token,cmd,100)
    assert count(x)==before
    from app.repositories.ingestion_repository import IngestionRepository
    def fail(*args): raise RuntimeError('injected failure after all writes, before commit')
    monkeypatch.setattr(IngestionRepository,'receipt',fail)
    with pytest.raises(RuntimeError): x.service.admit(token,command(stamp=NOW-timedelta(seconds=3)),100)
    assert count(x)==before


def test_revocation_rotation_permissions_scope(isolated):
    x=isolated; sid,token=source(x,permissions=['ingestion:read'])
    with pytest.raises(IngestionError) as exc: x.service.admit(token,command(),100)
    assert exc.value.status==403
    sid,token=source(x)
    forged=token[:-1]+('A' if token[-1]!='A' else 'B')
    with pytest.raises(IngestionError) as exc: x.service.admit(forged,command(),100)
    assert exc.value.status==401
    with x.operator() as db: rotated=change_credential(db,sid,1,'operator',NOW,revoke=False)
    with pytest.raises(IngestionError) as exc: x.service.admit(token,command(),100)
    assert exc.value.status==401
    receipt,_=x.service.admit(rotated,command(stamp=NOW-timedelta(seconds=4)),100)
    _,foreign=source(x,company=2)
    with pytest.raises(IngestionError) as exc: x.service.receipt(foreign,receipt['batch_id'])
    assert exc.value.status==404
    with x.operator() as db: change_credential(db,sid,1,'operator',NOW,revoke=True)
    with pytest.raises(IngestionError) as exc: x.service.receipt(rotated,receipt['batch_id'])
    assert exc.value.status==401
    config=SourceCommand.model_validate(dict(company_id=1,name='foreign',data_origin='synthetic_test',mapping={'temp':dict(sensor_id=2,unit='°C')},permissions=['ingestion:read']))
    with pytest.raises(IngestionError):
        with x.operator() as db: provision(db,config,'operator',NOW)


def test_limits_units_time_and_degraded_quality(isolated):
    x=isolated; _,token=source(x,max_rows=1,max_bytes=1024,batches_per_minute=1)
    for cmd,bytes_,code in ((command(stamp=NOW-timedelta(days=31)),100,422),(command(unit='K'),100,422),(command(),1025,413)):
        with pytest.raises(IngestionError) as exc: x.service.admit(token,cmd,bytes_)
        assert exc.value.status==code
    result,_=x.service.admit(token,command(stamp=NOW-timedelta(seconds=5),quality='bad'),100)
    assert result['lines'][0]['measure']['quality']=='bad'
    with pytest.raises(IngestionError) as exc: x.service.admit(token,command(),100)
    assert exc.value.status==429


def test_immutable_evidence_and_restricted_app_acl(isolated):
    x=isolated
    with x.operator() as db:
        assert db.execute(text('SELECT count(*) FROM ingestion_lines')).scalar_one()>0
    for sql in ('UPDATE ingestion_lines SET position=position','DELETE FROM ingestion_batches','TRUNCATE ingestion_lines', 'UPDATE measurements SET value=999 WHERE id IN (SELECT measurement_id FROM ingestion_lines)'):
        with pytest.raises(DBAPIError):
            with x.operator() as db: db.execute(text(sql))
    with x.runtime.session() as db:
        db.execute(text(f'SET LOCAL search_path TO "{x.name}",pg_catalog'))
        with pytest.raises(DBAPIError): db.execute(text("UPDATE ingestion_sources SET name='forbidden'"))


def test_duplicate_events_inside_batch(isolated):
    x=isolated; _,token=source(x); cmd=command(stamp=NOW-timedelta(seconds=6))
    result,_=x.service.admit(token,cmd.model_copy(update={'events':[cmd.events[0],cmd.events[0]]}),100)
    assert result['counts']==dict(total=2,inserted=1,repeated=1,rejected=0)


def test_concurrent_sources_same_sensor_and_concurrent_batch_replay(isolated):
    x=isolated; _,one=source(x); _,two=source(x)
    started=ThreadEvent();release=ThreadEvent();blocked=ThreadEvent()
    from app.repositories.ingestion_repository import IngestionRepository
    from unittest.mock import patch
    original=IngestionRepository.historical
    def slow(repo,sensor,stamp):
        if not started.is_set():
            started.set(); assert release.wait(8)
        return original(repo,sensor,stamp)
    def submit(token,cmd):
        try: return x.service.admit(token,cmd,100)
        except IngestionError as error: return error.status
    cmd=command(stamp=NOW-timedelta(seconds=7))
    with patch.object(IngestionRepository,'historical',slow),ThreadPoolExecutor(max_workers=2) as pool:
        first=pool.submit(submit,one,cmd); assert started.wait(8)
        second=pool.submit(submit,two,command(stamp=NOW-timedelta(seconds=7)))
        try:
            deadline=time.monotonic()+2
            while time.monotonic()<deadline:
                with x.owner.connect() as c:
                    waiting=c.execute(text("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type='Lock' AND query LIKE '%pg_advisory_xact_lock(71012%'")).scalar_one()
                if waiting:
                    blocked.set();break
                time.sleep(.02)
            assert blocked.is_set(), 'PostgreSQL advisory lock wait must be observed'
        finally: release.set()
        assert isinstance(first.result(timeout=10),tuple)
        assert second.result(timeout=10)==409
    _,token=source(x); cmd=command(stamp=NOW-timedelta(seconds=8))
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(submit,token,cmd) for _ in range(2)]
        results=[f.result(timeout=10) for f in futures]
    assert sorted(r[1] for r in results)==[False,True]
    assert results[0][0]['batch_id']==results[1][0]['batch_id']


def test_authorization_recheck_failure_rolls_back_all_writes(isolated,monkeypatch):
    from app.services import ingestion as service_module
    x=isolated; _,token=source(x); before=count(x)
    original=service_module.authenticate; calls=[]
    def fresh(repo,provided,permission):
        calls.append(1)
        if len(calls)==2:
            raise IngestionError(403,'INGESTION_PERMISSION_REQUIRED')
        return original(repo,provided,permission)
    monkeypatch.setattr(service_module,'authenticate',fresh)
    with pytest.raises(IngestionError): x.service.admit(token,command(stamp=NOW-timedelta(seconds=9)),100)
    assert len(calls)==2 and count(x)==before


def test_commit_failure_has_no_success_or_partial_measurements(isolated,monkeypatch):
    x=isolated; _,token=source(x); before=count(x)
    def fail_commit(db): raise RuntimeError('isolated injected commit failure')
    monkeypatch.setattr(Session,'commit',fail_commit)
    with pytest.raises(RuntimeError): x.service.admit(token,command(stamp=NOW-timedelta(seconds=10)),100)
    assert count(x)==before


def test_revocation_waits_for_admission_then_prevents_replay(isolated):
    from app.repositories.ingestion_repository import IngestionRepository
    from unittest.mock import patch
    x=isolated; sid,token=source(x)
    ready=ThreadEvent();release=ThreadEvent();revoke_started=ThreadEvent();pid=[]
    original=IngestionRepository.receipt
    def held(repo,batch):
        result=original(repo,batch);ready.set();assert release.wait(8);return result
    def revoke():
        with x.operator() as db:
            pid.append(db.execute(text('SELECT pg_backend_pid()')).scalar_one());revoke_started.set()
            change_credential(db,sid,1,'operator',NOW,revoke=True)
    with patch.object(IngestionRepository,'receipt',held),ThreadPoolExecutor(max_workers=2) as pool:
        admission=pool.submit(x.service.admit,token,command(stamp=NOW-timedelta(seconds=11)),100)
        assert ready.wait(8)
        revocation=pool.submit(revoke);assert revoke_started.wait(8)
        try:
            deadline=time.monotonic()+2;waiting=False
            while time.monotonic()<deadline:
                with x.owner.connect() as c:
                    waiting=c.execute(text("SELECT wait_event_type='Lock' FROM pg_stat_activity WHERE pid=:pid"),dict(pid=pid[0])).scalar_one_or_none()
                if waiting:break
                time.sleep(.02)
            assert waiting,'Revocation must visibly wait for the source lock'
        finally:release.set()
        receipt,_=admission.result(timeout=10)
        revocation.result(timeout=10)
    with pytest.raises(IngestionError) as exc:x.service.receipt(token,receipt['batch_id'])
    assert exc.value.status==401
