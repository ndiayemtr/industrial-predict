"""Opt-in PostgreSQL proof in a fresh disposable schema; public business data untouched."""
import os, re, sys, time
from pathlib import Path
from uuid import uuid4
from threading import Event
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from fastapi import HTTPException

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'infra/development'))
from alerts_migrate import render
from app.services import alerts as a
from app.models.professional_account import LocalUserRecord, MembershipRecord
from app.models.local_credential import LocalCredentialRecord

NOW=datetime(2026,12,13,10,tzinfo=timezone.utc)


@pytest.fixture(scope='module')
def isolated():
    if os.environ.get('AL01_POSTGRES_QUALIFY')!='1': pytest.skip('Explicit isolated PostgreSQL qualification required')
    import manage, auth_mvp
    config=manage.load_config(os.environ['AL01_DEV_CONFIG'])
    # Existing administrative connection only creates/removes this disposable schema;
    # never grant CREATE to the migrator or alter any existing role.
    engine=auth_mvp.engine(config,'admin')
    name='al01_test_'+uuid4().hex
    assert re.fullmatch(r'al01_test_[0-9a-f]{32}',name)
    tables=['companies','sites','equipments','sensors','measurements','prediction_records','r102_recommendations','local_users','company_memberships','local_credentials']
    created=False
    try:
        with engine.begin() as c:
            auth_mvp.identity(c,config,'admin',revision='rbac_042_permissions')
            c.exec_driver_sql(f'CREATE SCHEMA "{name}"');created=True
            for table in tables:
                c.exec_driver_sql(f'CREATE TABLE "{name}"."{table}" (LIKE public."{table}" INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING INDEXES)')
            ddl=render().replace('public.',f'"{name}".').replace('BEGIN;','').replace('COMMIT;','')
            c.exec_driver_sql(ddl)
        with engine.begin() as c:
            c.exec_driver_sql(f'SET LOCAL search_path TO "{name}",pg_catalog')
            with Session(c) as db:
                for cid in (1,2):
                    db.add(a.Site(id=cid,company_id=cid,name=f'Site {cid}',code=f'S{cid}'))
                    from app.models.company import Company
                    db.add(Company(id=cid,name=f'Qualification {cid}',code=f'AL{cid}'))
                    db.add(LocalUserRecord(id=cid,state='active'))
                    db.add(MembershipRecord(id=cid,user_id=cid,company_id=1,state='active',role='company_admin'))
                db.add(a.E(id=1,site_id=1,name='Isolated pump',code='AL01-TEST',equipment_type='pump'))
                db.add(a.S(id=1,equipment_id=1,name='Temperature',code='AL01-T',sensor_type='temperature',unit='°C'))
                db.add(a.M(id=1,sensor_id=1,timestamp=NOW,value=65,quality='good'))
                db.flush()
                c.exec_driver_sql("""INSERT INTO prediction_records(id,equipment_id,sensor_id,measurement_id,prediction_type,model_name,model_version,is_alert,score,predicted_at,created_at,details)
                    VALUES (1,1,1,1,'anomaly','statistical_deviation','p101-dev-stat-v1',true,1,%s,%s,'{"synthetic":true}')""",(NOW,NOW))
                db.commit()
        yield engine,name
    finally:
        if created:
            assert re.fullmatch(r'al01_test_[0-9a-f]{32}',name)
            with engine.begin() as c: c.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{name}" CASCADE')
        engine.dispose()


def session(engine,name):
    c=engine.connect();c.exec_driver_sql(f'SET search_path TO "{name}",pg_catalog');c.commit()
    return c,Session(c,expire_on_commit=False)


def test_concurrent_ack_first_actor_and_date_are_retained(isolated):
    engine,name=isolated
    first,s1=session(engine,name);second_started=Event();pid=[]
    def second():
        c,s=session(engine,name)
        try:
            pid.append(c.exec_driver_sql('SELECT pg_backend_pid()').scalar_one());second_started.set()
            a.acknowledge(s,1,1,2,NOW+timedelta(hours=1));s.commit();c.commit()
        finally: s.close();c.close()
    try:
        a.acknowledge(s1,1,1,1,NOW)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(second)
            try:
                assert second_started.wait(8)
                deadline=time.monotonic()+8;blocked=False
                while time.monotonic()<deadline:
                    with engine.connect() as observer:
                        blocked=observer.exec_driver_sql("SELECT wait_event_type='Lock' FROM pg_stat_activity WHERE pid=%s",(pid[0],)).scalar_one_or_none()
                    if blocked: break
                    time.sleep(.05)
                assert blocked,'The competing transaction must demonstrably wait on a PostgreSQL lock'
            finally:
                s1.commit();first.commit()
            future.result(timeout=12)
        with engine.connect() as c:
            row=c.exec_driver_sql(f'SELECT actor_user_id,acknowledged_at,source_kind,source_id FROM "{name}".alert_acknowledgements').one()
            assert row==(1,NOW,'P101',1)
            assert c.exec_driver_sql(f'SELECT count(*) FROM "{name}".alert_acknowledgements').scalar_one()==1
    finally: s1.close();first.close()


def test_retention_and_isolation_in_real_postgresql(isolated):
    engine,name=isolated
    c,s=session(engine,name)
    try:
        with pytest.raises(HTTPException): a.acknowledge(s,2,1,2,NOW)
        s.rollback();c.rollback()
        for operation in ('UPDATE alert_acknowledgements SET actor_user_id=2','DELETE FROM alert_acknowledgements','TRUNCATE alert_acknowledgements'):
            with pytest.raises(DBAPIError):
                with c.begin(): c.exec_driver_sql(operation)
        assert c.exec_driver_sql('SELECT is_alert FROM prediction_records WHERE id=1').scalar_one() is True
        c.rollback()
    finally: s.close();c.close()
