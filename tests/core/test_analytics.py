"""AN-01 isolated source fixtures; SQLite daily Dashboard adapter only, qualified separately on PostgreSQL."""
from datetime import timedelta
from unittest.mock import Mock
import pytest
from sqlalchemy import select
from fastapi import HTTPException
from core.test_equipment_monitoring import db, prediction, record, NOW
from app.services import analytics as a
from app.models.alert_acknowledgement import AlertAcknowledgement as Ack
from app.repositories.dashboard_repository import DashboardRepository
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable

@pytest.fixture(autouse=True)
def storage(db,monkeypatch):
    for model in (Ack,a.X,a.F):model.__table__.create(db.bind)
    def days(repo,company,start,end,site=None,equipment=None):
        stamps=repo.db.scalars(select(a.em.M.timestamp).where(*repo._measurement_filters(company,start,end,site,equipment))).all()
        counts={}
        for t in stamps:counts[t.date()]=counts.get(t.date(),0)+1
        return [dict(date=k,count=v) for k,v in counts.items()]
    monkeypatch.setattr(DashboardRepository,'get_daily_measurement_counts',days)

def query(**changes):return {'company_id':'1','start_time':NOW.isoformat(),'end_time':(NOW+timedelta(days=1)).isoformat()}|changes
def read(db,**changes):return a.read(db,1,query(**changes))
def work(db,mid=10,**changes):
    values=dict(id=mid,equipment_id=1,title='Inspection',maintenance_type='corrective',status='completed',
        started_at=NOW-timedelta(hours=1),completed_at=NOW+timedelta(hours=1),created_at=NOW-timedelta(days=200),downtime_minutes=0,cost=0)
    db.add(a.em.W(**(values|changes)));db.commit()
def evaluation(db,seq,outcome,**changes):
    evidence=dict(outcome=outcome,company_id=1,intervention={'maintenance_id':10})
    values=dict(id=seq,company_id=1,equipment_id=1,maintenance_id=10,sequence=seq,actor_user_id=1,
        evaluated_at=NOW+timedelta(hours=2),rules_version=a.RULES_VERSION,outcome=outcome,evidence=evidence,evidence_sha256=a.digest(evidence))
    db.add(a.F(**(values|changes)));db.commit()

def test_alert_cohort_distinct_severity_offsets_microseconds_and_ack(db):
    prediction(db,1,True,stamp=NOW);record(db,rid=10);record(db,rid=11)
    prediction(db,2,True,stamp=NOW+timedelta(microseconds=1),level='high');prediction(db,4,True)
    db.add(Ack(measurement_id=1,company_id=1,equipment_id=1,sensor_id=1,actor_user_id=7,
        acknowledged_at=NOW+timedelta(hours=1),source_kind='P101',source_id=1));db.commit()
    x=read(db,end_time=(NOW+timedelta(microseconds=1)).isoformat())
    assert x.alerts.total==1 and x.alerts.acknowledged==1 and x.alerts.new==0
    assert x.alerts.acknowledgement_delay.value==3600
    assert x.alerts.acknowledgement_ratio.percentage==100 and sum(i.count for i in x.alerts.daily)==1
    x=read(db);assert x.alerts.total==2 and x.alerts.acknowledgement_ratio.percentage==50
    assert x.ranking[0].alerts==1 and x.ranked_equipment_total==2
    assert x.data.analysis_coverage.numerator==2 # four proofs for two observations
    assert sum(i.count for i in x.data.provenance)==4
    y=read(db,start_time='2026-12-12T01:00:00+01:00');assert y.alerts.total==2
    assert not db.dirty and not db.new and not db.deleted

def test_zero_missing_and_fraction_not_rounded(db):
    work(db,downtime_minutes=None,cost=None)
    x=read(db);assert x.alerts.total==0 and x.alerts.acknowledgement_ratio.percentage is None
    assert x.documentation.downtime.total_minutes is None and x.documentation.cost_coverage.valid_values==0
    work(db,mid=11,downtime_minutes=1,cost=0);work(db,mid=12,downtime_minutes=None,cost=-1)
    x=read(db);assert x.documentation.downtime.total_hours==1/60
    assert x.documentation.cost_coverage.ratio.percentage==pytest.approx(100/3)
    assert x.documentation.cost_coverage.ratio.percentage!=33.33
    assert x.documentation.currency is None and 'total_cost' not in x.documentation.model_dump()

def test_completed_cohort_and_only_coherent_managed_durations(db):
    work(db);work(db,11,started_at=None);work(db,12,completed_at=NOW+timedelta(days=1))
    db.add(a.X(maintenance_id=10,company_id=1,equipment_id=1,status='completed',version=2,assignee_user_id=1,
        started_by_user_id=1,completed_by_user_id=1,started_at=NOW-timedelta(hours=1),completed_at=NOW+timedelta(hours=1),outcome='RESOLVED'));db.commit()
    x=read(db);assert x.maintenance.completed.total==2 # creation date is outside P
    assert x.maintenance.duration.value==7200 and x.maintenance.duration.valid_values==1
    assert x.maintenance.duration.coverage.percentage==50 and x.effectiveness.eligible==1

def test_latest_evaluation_never_falls_back_and_future_excluded(db):
    work(db);evaluation(db,1,'EFFECTIVE');evaluation(db,2,'INSUFFICIENT_DATA')
    evaluation(db,3,'EFFECTIVE',evaluated_at=NOW.replace(year=2099))
    x=read(db);assert x.effectiveness.evaluated==1 and x.effectiveness.not_evaluated==0
    assert {v.value:v.count for v in x.effectiveness.outcomes}['INSUFFICIENT_DATA']==1
    assert x.effectiveness.global_effectiveness_rate is None
    db.get(a.F,2).evidence_sha256='0'*64;db.commit()
    with pytest.raises(CallerProviderUnavailable):read(db)

def test_no_evaluation_distinct_and_empty_scope(db):
    work(db);x=read(db);assert x.effectiveness.not_evaluated==1 and x.effectiveness.evaluated==0
    x=read(db,equipment_id='3');assert x.equipment.total==1 and x.data.activity.measurements_total==0
    assert x.documentation.downtime.total_minutes==0 and x.documentation.downtime.coverage.ratio.percentage is None
    assert x.data.analysis_coverage.percentage is None

def test_r102_conversion_and_current_signals_not_period_filtered(db):
    record(db);db.add(a.em.T(recommendation_id=10,company_id=1,equipment_id=1,status='ACTION_REQUIRED',version=1,owner_user_id=1,taken_at=NOW))
    work(db);db.add(a.em.L(recommendation_id=10,company_id=1,equipment_id=1,maintenance_id=10,tracking_version=1,created_by_user_id=1,created_at=NOW,creation_payload={}));db.commit()
    x=read(db);assert x.maintenance.r102_conversion.percentage==100
    x=read(db,start_time=(NOW+timedelta(hours=3)).isoformat());assert x.alerts.total==0 and x.signals.anomaly==1

@pytest.mark.parametrize('changes',[{'company_id':'2'},{'site_id':'2'},{'equipment_id':'4'}])
def test_foreign_scope(db,changes):
    with pytest.raises(CallerForbidden):read(db,**changes)

@pytest.mark.parametrize('changes',[{'end_time':NOW.isoformat()},{'start_time':'2026-12-12T00:00:00'},{'end_time':'2099-12-12T00:00:00Z'},
    {'start_time':(NOW-timedelta(days=365)).isoformat()},{'unknown':'x'},{'start_time':'invalid'},
    {'start_time':'2026-12-12T00:00:00.1234567Z'}])
def test_invalid_periods(db,changes):
    with pytest.raises(HTTPException):read(db,**changes)

def test_365_days_exact_is_accepted_and_incoherent_parents_rejected(db):
    x=read(db,start_time=(NOW-timedelta(days=364)).isoformat());assert len(x.alerts.daily)==365
    # Both parents belong to the same company, but do not match each other.
    db.add(a.em.Site(id=3,company_id=1,name='Other',code='S3'));db.commit()
    with pytest.raises(HTTPException):read(db,site_id='3',equipment_id='1')

def test_invalid_ack_dates_do_not_become_zero_delays(db):
    prediction(db,1,True)
    db.add(Ack(measurement_id=1,company_id=1,equipment_id=1,sensor_id=1,actor_user_id=1,
        acknowledged_at=NOW-timedelta(seconds=1),source_kind='P101',source_id=1));db.commit()
    x=read(db);assert x.alerts.acknowledged==1
    assert x.alerts.acknowledgement_delay.value is None and x.alerts.acknowledgement_delay.coverage.percentage==0
