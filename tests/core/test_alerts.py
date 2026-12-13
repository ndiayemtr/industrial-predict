"""AL-01 isolated projections/ACK only; no DEV data or network."""
from datetime import timedelta
from unittest.mock import Mock
import pytest
from fastapi import HTTPException
from sqlalchemy import select
from core.test_equipment_monitoring import db, prediction, record, NOW
from app.services import alerts as a
from app.models.alert_acknowledgement import AlertAcknowledgement as Ack
from app.core.caller_session import CallerForbidden


@pytest.fixture(autouse=True)
def storage(db, monkeypatch):
    Ack.__table__.create(db.bind)
    monkeypatch.setattr(a, 'member_labels', lambda db, company, ids, **kw: {i: f'Opérateur {i}' for i in ids})


def test_historical_witnesses_deduplicated_and_all_sources_preserved(db):
    prediction(db,1,True,level='high');record(db,rid=10);record(db,rid=11)
    prediction(db,2,False);prediction(db,4,True)
    page=a.read(db,1,{})
    assert page.total==1 and page.indicators.new==1 and page.indicators.acknowledged==0
    d=a.read(db,1,{},1)
    assert d.witness_count==3 and len(d.witnesses)==3
    assert {(w['source'],w['id']) for w in d.witnesses}=={('P101',1),('R102',10),('R102',11)}
    assert d.observed_value==41 and d.measured_at==NOW
    assert a.read(db,2,{}).total==1
    with pytest.raises(HTTPException) as e: a.read(db,2,{},1)
    assert e.value.status_code==404


def test_no_invented_severity_and_indicators_independent_of_pagination(db):
    prediction(db,1,True,level='critical');prediction(db,2,True,level='high')
    result=a.read(db,1,{'page_size':'1'})
    assert result.total==2 and len(result.items)==1 and result.pages==2
    assert result.indicators.new==2 and result.indicators.critical_new==1
    record(db,rid=10)
    db.get(a.R,10).recorded_at=NOW+timedelta(hours=2);db.commit()
    assert a.read(db,1,{},1).severity is None
    assert a.read(db,1,{}).indicators.critical_new is None


def test_acknowledgement_first_actor_and_date_preserved_after_repeat(db):
    prediction(db,1,True)
    before=[dict(id=p.id,details=p.details,is_alert=p.is_alert) for p in db.scalars(select(a.P))]
    a.acknowledge(db,1,1,7,NOW);db.commit();db.expire_all()
    first=a.read(db,1,{},1)
    assert first.status=='ACKNOWLEDGED' and first.acknowledged_by==7 and first.acknowledged_at==NOW
    assert first.acknowledged_by_label=='Opérateur 7'
    a.acknowledge(db,1,1,8,NOW+timedelta(days=1));db.commit();db.expire_all()
    second=a.read(db,1,{},1)
    assert second.acknowledged_by==7 and second.acknowledged_at==NOW
    assert len(list(db.scalars(select(Ack))))==1
    assert a.read(db,1,{}).indicators.acknowledged==1
    assert a.read(db,1,{}).indicators.new==0
    assert before==[dict(id=p.id,details=p.details,is_alert=p.is_alert) for p in db.scalars(select(a.P))]


def test_acknowledgement_never_changes_r102_or_maintenance(db):
    record(db,rid=10);r=db.get(a.R,10);snapshot=dict(r.snapshot)
    a.acknowledge(db,1,1,7,NOW);db.commit()
    assert db.get(a.R,10).snapshot==snapshot
    assert list(db.scalars(select(a.E.id)))==[1,2,3,4]
    assert list(db.scalars(select(Ack.company_id)))==[1]
    with pytest.raises(HTTPException): a.acknowledge(db,2,1,8,NOW)
    assert a.read(db,2,{}).indicators.acknowledged==0


@pytest.mark.parametrize('query',[
    {'status':'invalid'},{'sort':'invalid'},{'page_size':'101'},{'severity':''},{'search':' '},
    {'start_time':'2026-12-01T00:00:00'},{'end_time':'bad'},
    {'start_time':'2026-12-02T00:00:00Z','end_time':'2026-12-01T00:00:00Z'}, {'unknown':'x'},
])
def test_invalid_filters_fail(db,query):
    with pytest.raises((HTTPException,CallerForbidden)): a.read(db,1,query)


def test_server_filters_sort_aggregate_and_empty(db):
    prediction(db,1,True,stamp=NOW);prediction(db,2,True,stamp=NOW+timedelta(hours=1),level='high')
    assert [x.id for x in a.read(db,1,{'sort':'detected_asc'}).items]==[1,2]
    assert [x.id for x in a.read(db,1,{'sort':'detected_desc'}).items]==[2,1]
    for query in ({'equipment_id':'1'},{'site_id':'1','search':'Pump 1'},{'severity':'UNAVAILABLE'},
                  {'start_time':NOW.isoformat(),'end_time':(NOW+timedelta(hours=1)).isoformat()}):
        p=a.read(db,1,query);assert p.total==1 and p.items[0].id==1 and p.indicators.total==1
    assert a.read(db,1,{'severity':'high'},indicators_only=True).total==1
    assert a.read(db,1,{'search':'ABSENT'}).total==0
    a.acknowledge(db,1,1,7,NOW);db.commit()
    assert a.read(db,1,{'status':'ACKNOWLEDGED'}).items[0].id==1
    assert a.read(db,1,{'status':'NEW'}).items[0].id==2


@pytest.mark.parametrize('query',[{'company_id':'2'},{'site_id':'2'},{'equipment_id':'4'}])
def test_foreign_filters_denied(db,query):
    with pytest.raises(CallerForbidden): a.read(db,1,query)


def test_non_p101_and_non_anomaly_not_eligible(db):
    prediction(db,1,True,model_name='unknown');prediction(db,2,False)
    assert a.read(db,1,{}).total==0
    with pytest.raises(HTTPException): a.acknowledge(db,1,1,7,NOW)
