"""Opt-in real PostgreSQL aggregates in a disposable schema; never write public data/sequences."""
import os,re,sys
from pathlib import Path
from uuid import uuid4
from datetime import datetime,timezone,timedelta
import pytest
from sqlalchemy.orm import Session
from app.services import analytics as a
from app.models.alert_acknowledgement import AlertAcknowledgement as Ack
from app.core.caller_session import CallerForbidden

START=datetime(2026,12,1,tzinfo=timezone.utc)

@pytest.fixture(scope='module')
def isolated():
    if os.environ.get('AN01_POSTGRES_QUALIFY')!='1':pytest.skip('Explicit isolated PostgreSQL qualification required')
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'infra/development'))
    import manage,auth_mvp
    config=manage.load_config(os.environ['AN01_DEV_CONFIG']);engine=auth_mvp.engine(config,'admin')
    name='an01_test_'+uuid4().hex;assert re.fullmatch(r'an01_test_[0-9a-f]{32}',name)
    tables=['companies','sites','equipments','sensors','measurements','prediction_records','r102_recommendations',
        'r102_recommendation_tracking','r102_maintenance_links','maintenance_records','alert_acknowledgements','maintenance_execution','maintenance_effectiveness']
    created=False
    try:
        with engine.begin() as c:
            auth_mvp.identity(c,config,'admin',revision='rbac_042_permissions')
            c.exec_driver_sql(f'CREATE SCHEMA "{name}"');created=True
            for table in tables:c.exec_driver_sql(f'CREATE TABLE "{name}"."{table}" (LIKE public."{table}" INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING INDEXES)')
        with engine.connect() as c,c.begin():
            c.exec_driver_sql(f'SET LOCAL search_path TO "{name}",pg_catalog')
            c.exec_driver_sql("SET LOCAL TIME ZONE 'Pacific/Auckland'")
            from app.models.company import Company
            with Session(c) as db:
                for cid in (1,2):
                    db.add(Company(id=cid,name=f'Qualification {cid}',code=f'AN{cid}'))
                    db.add(a.em.Site(id=cid,company_id=cid,name=f'Site {cid}',code=f'S{cid}'))
                    db.add(a.em.E(id=cid,site_id=cid,name=f'Asset {cid}',code=f'E{cid}',equipment_type='pump'))
                    db.add(a.em.S(id=cid,equipment_id=cid,name='Temperature',code=f'T{cid}',sensor_type='temperature',unit='°C'))
                db.flush()
                for mid,sensor,stamp in [(1,1,START),(2,1,START+timedelta(hours=1)),(3,2,START)]:
                    db.add(a.em.M(id=mid,sensor_id=sensor,timestamp=stamp,value=65,quality='good'))
                db.flush()
                for mid,sensor,stamp in [(1,1,START),(2,1,START+timedelta(days=1)),(3,2,START)]:
                    c.exec_driver_sql("""INSERT INTO prediction_records(id,equipment_id,sensor_id,measurement_id,prediction_type,model_name,model_version,is_alert,score,predicted_at,created_at,details)
                        VALUES (%s,%s,%s,%s,'anomaly','statistical_deviation','p101-dev-stat-v1',true,1,%s,%s,'{"synthetic":true}')""",(mid,sensor,sensor,mid,stamp,stamp))
                for rid in (10,11):db.add(a.em.R(id=rid,company_id=1,equipment_id=1,sensor_id=1,target_measurement_id=1,rule_id='R102-THERMAL-P101',rule_version='1.0.0',synthetic=True,author_user_id=1,
                    recorded_at=START,deduplication_key=f'{rid:064x}',snapshot={'status':'COMPUTED','is_alert':True,'synthetic':True,'recommendation':{'status':'RECOMMENDED'}}))
                db.add(Ack(measurement_id=1,company_id=1,equipment_id=1,sensor_id=1,actor_user_id=1,acknowledged_at=START+timedelta(hours=1),source_kind='P101',source_id=1))
                db.add(a.em.W(id=1,equipment_id=1,title='Qualified',maintenance_type='corrective',status='completed',created_at=START-timedelta(days=200),
                    started_at=START-timedelta(hours=1),completed_at=START+timedelta(hours=1),downtime_minutes=1,cost=None))
                db.add(a.em.W(id=2,equipment_id=2,title='Foreign',maintenance_type='corrective',status='completed',completed_at=START+timedelta(hours=1),downtime_minutes=999,cost=999))
                db.flush()
                db.add(a.X(maintenance_id=1,company_id=1,equipment_id=1,status='completed',version=2,assignee_user_id=1,started_by_user_id=1,completed_by_user_id=1,
                    started_at=START-timedelta(hours=1),completed_at=START+timedelta(hours=1),outcome='RESOLVED',completion_report='Qualification isolee'))
                for seq,outcome in [(1,'EFFECTIVE'),(2,'INSUFFICIENT_DATA')]:
                    evidence={'outcome':outcome,'company_id':1,'intervention':{'maintenance_id':1},'synthetic':True}
                    db.add(a.F(id=seq,company_id=1,equipment_id=1,maintenance_id=1,sequence=seq,actor_user_id=1,evaluated_at=START+timedelta(days=2),
                        outcome=outcome,rules_version=a.RULES_VERSION,evidence=evidence,evidence_sha256=a.digest(evidence)))
                db.flush()
                yield db
    finally:
        if created:
            assert re.fullmatch(r'an01_test_[0-9a-f]{32}',name)
            with engine.begin() as c:c.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{name}" CASCADE')
        engine.dispose()

def query(company=1,**extra):return dict(company_id=str(company),start_time=START.isoformat(),end_time=(START+timedelta(days=1)).isoformat())|extra

def test_real_postgres_counts_microseconds_timezone_and_latest(isolated):
    x=a.read(isolated,1,query())
    assert x.alerts.total==1 and x.alerts.acknowledged==1 and x.alerts.acknowledgement_delay.value==3600
    assert x.alerts.daily[0].date=='2026-12-01' and x.alerts.daily[0].count==1
    assert x.data.analysis_coverage.numerator==2 and x.data.activity.measurements_total==2
    assert sum(i.count for i in x.data.provenance)==4
    assert x.maintenance.completed.total==1 and x.maintenance.duration.value==7200
    assert x.documentation.downtime.total_minutes==1 and x.documentation.downtime.total_hours==1/60
    assert x.effectiveness.evaluated==1 and x.effectiveness.outcomes[-1].count==1
    y=a.read(isolated,1,query(end_time=(START+timedelta(microseconds=1)).isoformat()))
    assert y.alerts.total==1
    z=a.read(isolated,1,query(start_time=(START+timedelta(microseconds=1)).isoformat()))
    assert z.alerts.total==0

def test_real_postgres_tenant_scope_and_no_public_writes(isolated):
    x=a.read(isolated,2,query(2));assert x.equipment.total==1 and x.documentation.downtime.total_minutes==999
    assert x.effectiveness.evaluated==0
    for extra in [{'site_id':'2'},{'equipment_id':'2'},{'company_id':'2'}]:
        with pytest.raises(CallerForbidden):a.read(isolated,1,query()|extra)
    assert not isolated.dirty and not isolated.new and not isolated.deleted

def test_existing_dashboard_default_keeps_latest_readings_and_shared_cutoff(isolated):
    from app.services.dashboard_service import DashboardService
    x=DashboardService(isolated).get_dashboard(company_id=1,start_time=START,end_time=START+timedelta(days=1),calculated_at=START+timedelta(days=2))
    assert len(x.measurements.last_measurements)==1
    assert x.measurements.last_measurements[0].age_seconds==47*3600
    assert x.period.calculated_at==START+timedelta(days=2)
    y=DashboardService(isolated).get_dashboard(company_id=1,start_time=START,end_time=START+timedelta(days=1),include_last_measurements=False)
    assert y.measurements.last_measurements==[] and y.measurements.activity.measurements_total==x.measurements.activity.measurements_total
