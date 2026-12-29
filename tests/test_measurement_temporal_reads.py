"""B-MES-01 isolated read contracts; no Measurement write-contract changes."""
from datetime import datetime, timedelta, timezone
import os

os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.routes.measurements import router
from app.api.routes.professional_business import read_business
from app.core.database import get_db
from app.models import Company, Site, Equipment, Sensor, Measurement
from app.schemas.measurement import MeasurementRead
from app.services.measurement_period import measurement_bound, measurement_period, MeasurementTimeError
from app.services.measurement_service import MeasurementService

START = '2026-01-01T12:00:00.123456Z'
END = '2026-01-01T12:00:00.123458Z'


@pytest.mark.parametrize('value', ['2026-01-01T12:00:00.123456Z','2026-01-01T17:30:00.123456+05:30','2026-01-01T07:00:00.123456-05:00'])
def test_offsets_normalize_to_same_microsecond_utc(value):
    assert measurement_bound(value,field='start_time') == datetime(2026,1,1,12,0,0,123456,tzinfo=timezone.utc)


@pytest.mark.parametrize('value', ['2026-01-01','2026-01-01T12:00:00','2026-02-30T12:00Z',
    '2026-01-01T24:00Z','2026-01-01T12:00+01:60','2026-01-01T12:00+24:00',
    '2026-01-01T12:00:00.1234567Z','2026-01-01 12:00Z','1700000000',
    '0001-01-01T00:00+00:01','9999-12-31T23:59:59.999999-00:01', datetime(2026,1,1)])
def test_invalid_dates_never_assume_a_timezone_or_truncate(value):
    with pytest.raises(MeasurementTimeError) as caught:
        measurement_bound(value,field='start_time')
    assert caught.value.status == 422 and caught.value.detail()['code']=='MEASUREMENT_TIME_INVALID'


@pytest.mark.parametrize('end', [START,'2026-01-01T17:30:00.123456+05:30','2026-01-01T12:00:00.123455Z'])
def test_equal_equivalent_and_reversed_periods_are_400(end):
    with pytest.raises(MeasurementTimeError) as caught:
        measurement_period(START,end)
    assert caught.value.status==400 and caught.value.code=='MEASUREMENT_PERIOD_INVALID'


def test_optional_single_bounds_and_required_period():
    assert measurement_period()==(None,None)
    assert measurement_period(START,None)[1] is None
    assert measurement_period(None,END)[0] is None
    with pytest.raises(MeasurementTimeError):measurement_period(START,None,required=True)
    assert measurement_period(START,END)[1]-measurement_period(START,END)[0] == timedelta(microseconds=2)


def test_only_read_projection_converts_offset_without_mutating_source():
    original=datetime(2026,1,1,17,30,0,123456,tzinfo=timezone(timedelta(hours=5,minutes=30)))
    row=Measurement(id=1,sensor_id=1,timestamp=original,value=1,quality='good')
    result=MeasurementRead.model_validate(row).model_dump(mode='json')
    assert result['timestamp']==START and row.timestamp is original


@pytest.fixture
def records():
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    for model in (Company,Site,Equipment,Sensor,Measurement):model.__table__.create(engine)
    with Session(engine,expire_on_commit=False) as db:
        retained=[]
        for i in (1,2):
            retained.extend([Company(id=i,name='SYNTHETIC',code=f'C{i}'),Site(id=i,company_id=i,name='SYNTHETIC',code=f'S{i}'),
                Equipment(id=i,site_id=i,name='SYNTHETIC',code=f'E{i}',equipment_type='pump'),
                Sensor(id=i,equipment_id=i,name='SYNTHETIC',code=f'T{i}',sensor_type='temperature',unit='C')])
        base=datetime.fromisoformat(START)
        for identifier,delta in ((9,0),(2,0),(1,1),(8,2),(7,-1)):
            retained.append(Measurement(id=identifier,sensor_id=1,timestamp=base+timedelta(microseconds=delta),value=identifier,quality='good'))
        retained.append(Measurement(id=200,sensor_id=2,timestamp=base,value=200,quality='good'))
        db.add_all(retained);db.commit()
        app=FastAPI();app.include_router(router,prefix='/api/v1');app.dependency_overrides[get_db]=lambda:db
        with TestClient(app) as client:yield db,client
    engine.dispose()


def test_list_sensor_period_and_professional_reads_agree(records):
    db,client=records
    query=dict(sensor_id=1,start_time=START,end_time=END)
    paginated=client.get('/api/v1/measurements',params=query)
    specialized=client.get('/api/v1/measurements/sensor/1/period',params={k:v for k,v in query.items() if k!='sensor_id'})
    assert paginated.status_code==specialized.status_code==200,(paginated.text,specialized.text)
    assert [r['id'] for r in specialized.json()]==[1,9,2]
    assert paginated.json()['items']==specialized.json()
    professional=read_business(db,'measurements',1,{k:str(v) for k,v in query.items()})
    assert professional['items']==specialized.json()
    assert [r['id'] for r in client.get('/api/v1/measurements/sensor/1').json()]==[8,1,9,2,7]
    assert [r.id for r in MeasurementService(db).get_all()]==[8,1,200,9,2,7]
    assert not db.new and not db.dirty and not db.deleted


@pytest.mark.parametrize('start,end,status', [('2026-01-01T12:00',END,422),(START,START,400),
    (START,'bad',422),('2026-01-01T17:30:00.123456+05:30','2026-01-01T17:30:00.123458+05:30',200)])
def test_temporal_errors_and_offset_results_agree_across_read_paths(records,start,end,status):
    db,client=records;query=dict(start_time=start,end_time=end)
    first=client.get('/api/v1/measurements',params=dict(sensor_id=1,**query))
    second=client.get('/api/v1/measurements/sensor/1/period',params=query)
    assert first.status_code==second.status_code==status,(first.text,second.text)
    if status!=200:
        assert first.json()==second.json()
        with pytest.raises(HTTPException) as caught:read_business(db,'measurements',1,query)
        assert caught.value.status_code==status and caught.value.detail==first.json()['detail']
    else:assert [r['id'] for r in first.json()['items']]==[1,9,2]
