"""B-MES-01 native timestamptz + professional HTTP, disposable existing-DEV schema."""
from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

# Reuse the qualified same-server session/app-role harness; never public DML.
from test_sensor_write_postgres import engines, scope
from app.models import Sensor, Measurement
from app.services.measurement_service import MeasurementService
from app.schemas.measurement import MeasurementRead

START='2026-01-01T12:00:00.123456Z'
END='2026-01-01T12:00:00.123458Z'


@pytest.fixture
def readings(scope):
    x=scope
    with x.owner.begin() as c:
        c.exec_driver_sql('SET LOCAL ROLE ui47_migrator')
        Measurement.__table__.create(c.execution_options(schema_translate_map={None:x.schema}))
        c.exec_driver_sql(f'GRANT SELECT ON {x.schema}.measurements TO ui47_app')
        c.exec_driver_sql(f"INSERT INTO {x.schema}.membership_permissions VALUES (1,'measurements:read','company_admin'),(4,'measurements:read','company_admin')")
    with Session(x.owner_test) as db:
        for i in (1,2):db.add(Sensor(id=i,equipment_id=i,name='SYNTHETIC',code=f'MES-SENSOR-{i}',sensor_type='temperature',unit='C'))
        db.flush();base=datetime.fromisoformat(START)
        for identifier,delta in ((9,0),(2,0),(1,1),(8,2),(7,-1)):
            db.add(Measurement(id=identifier,sensor_id=1,timestamp=base+timedelta(microseconds=delta),value=identifier,quality='good'))
        db.add(Measurement(id=200,sensor_id=2,timestamp=base,value=200,quality='good'));db.commit()
    return x


def test_native_utc_offsets_exclusive_end_and_all_read_paths(readings):
    x=readings;query=dict(sensor_id=1,start_time=START,end_time=END)
    response=x.request('GET','/api/v1/measurements',params=query)
    assert response.status_code==200,response.text
    result=response.json();assert [r['id'] for r in result['items']]==[1,9,2] and result['total']==3
    offset=x.request('GET','/api/v1/measurements',params=query|dict(start_time='2026-01-01T17:30:00.123456+05:30',end_time='2026-01-01T17:30:00.123458+05:30'))
    assert offset.status_code==200 and offset.json()==result
    with x.sql.session() as db:
        x.runtime._configure(db)
        service=MeasurementService(db)
        rows=service.get_by_sensor_and_period(1,START,END)
        assert [MeasurementRead.model_validate(r).model_dump(mode='json') for r in rows]==result['items']
    detail=x.request('GET','/api/v1/measurements/9')
    assert detail.status_code==200 and detail.json()['timestamp']==START


def test_native_order_is_timestamp_then_id_across_pages(readings):
    x=readings;found=[]
    for page in (1,2,3):
        response=x.request('GET','/api/v1/measurements',params=dict(sensor_id=1,page=page,page_size=2))
        assert response.status_code==200,response.text
        assert response.json()['total']==5;found.extend(r['id'] for r in response.json()['items'])
    assert found==[8,1,9,2,7] and len(set(found))==5


def test_native_invalid_periods_permissions_and_other_surfaces_stay_closed(readings):
    x=readings
    for start,end,status in [('2026-01-01T12:00',END,422),(START,START,400),(END,START,400),('bad',END,422)]:
        response=x.request('GET','/api/v1/measurements',params=dict(sensor_id=1,start_time=start,end_time=end))
        assert response.status_code==status,response.text
        assert set(response.json()['detail'])=={'code','message','field'}
    assert x.request('GET','/api/v1/measurements',user=None).status_code==401
    assert x.request('GET','/api/v1/measurements',user=3).status_code==403
    assert x.request('GET','/api/v1/measurements',params=dict(sensor_id=2)).status_code==403
    assert x.request('GET','/api/v1/measurements/200').status_code==404
    assert x.request('GET','/api/v1/measurements',company=2).status_code==403
    for method in ('POST','PATCH','DELETE'):
        path='/api/v1/measurements' if method=='POST' else '/api/v1/measurements/1'
        response=x.request(method,path,json={})
        assert response.status_code==403 and response.json()=={'detail':'READ_ONLY_WORKSPACE'}
    assert x.request('GET','/api/v1/measurements/sensor/1/period',params=dict(start_time=START,end_time=END)).status_code==404
    with x.owner.connect() as c:
        assert c.exec_driver_sql(f'SELECT count(*) FROM {x.schema}.measurements').scalar_one()==6
