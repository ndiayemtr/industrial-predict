"""B-MES-02 binary64 and authenticated read safety on a disposable same-DEV schema."""
import math
import struct
import sys
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_sensor_write_postgres import engines,scope
from test_measurement_temporal_postgres import readings
from app.models import Measurement
from app.schemas.measurement import MeasurementCreate


def test_native_binary64_values_round_trip_and_reject_non_finite_rows(readings):
    x=readings
    numbers=[-0.0,0.1,1.2345678901234567,5e-324,sys.float_info.max,2**53+2]
    with Session(x.owner_test) as db:
        for i,value in enumerate(numbers,1000):
            dto=MeasurementCreate(sensor_id=1,timestamp='2026-12-29T10:00:00Z',value=value)
            db.add(Measurement(id=i,**dto.model_dump()))
        db.commit()
    for i,value in enumerate(numbers,1000):
        response=x.request('GET',f'/api/v1/measurements/{i}')
        assert response.status_code==200,response.text
        assert struct.pack('>d',response.json()['value'])==struct.pack('>d',float(value))
    with x.owner.begin() as c:
        c.exec_driver_sql(f"UPDATE {x.schema}.measurements SET value='NaN'::double precision WHERE id=9")
        c.exec_driver_sql(f"UPDATE {x.schema}.measurements SET value='Infinity'::double precision WHERE id=200")
    response=x.request('GET','/api/v1/measurements/9')
    assert response.status_code==503 and response.json()['detail']['code']=='MEASUREMENT_VALUE_UNAVAILABLE'
    assert x.request('GET','/api/v1/measurements',params={'sensor_id':1}).status_code==503
    # Foreign corrupt data must remain unavailable, not reveal its invalid value.
    assert x.request('GET','/api/v1/measurements/200').status_code==404
    assert x.request('GET','/api/v1/measurements/200',user=4,company=2).status_code==503
    for method in ('POST','PATCH'):
        path='/api/v1/measurements' if method=='POST' else '/api/v1/measurements/9'
        response=x.request(method,path,json={'value':True})
        assert response.status_code==403 and response.json()=={'detail':'READ_ONLY_WORKSPACE'}
    with x.owner.connect() as c:
        assert c.exec_driver_sql(f"SELECT value='NaN'::double precision FROM {x.schema}.measurements WHERE id=9").scalar_one() is True
