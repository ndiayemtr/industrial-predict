"""B-MES-02 DTO/HTTP/read contracts, isolated SQLite and no public DML."""
from datetime import datetime, timezone
from decimal import Decimal
import json
import math
import struct
import sys

import pytest
from pydantic import ValidationError
from app.schemas.measurement import MeasurementCreate, MeasurementUpdate, MeasurementRead
from app.schemas.ingestion import Event
from app.models import Measurement
from app.api.routes.professional_business import read_business
from app.services.measurement_numeric import MeasurementNumericReadError
from test_measurement_temporal_reads import records

STAMP='2026-12-29T10:00:00.123456Z'
BASE=dict(sensor_id=1,timestamp=STAMP,value=1.25,quality='good')
VALID=[0,-0.0,1,-1,42.125,0.1,1.2345678901234567,5e-324,sys.float_info.max,
    -sys.float_info.max,2**53,2**53+2,-(2**53+2)]
INVALID=[True,False,'42.125','NaN','Infinity',float('nan'),float('inf'),-float('inf'),
    2**53+1,-(2**53+1),10**400,Decimal('1.25'),[],{}]


@pytest.mark.parametrize('schema',[MeasurementCreate,MeasurementUpdate,MeasurementRead])
@pytest.mark.parametrize('value',VALID)
def test_preserves_every_binary64_value_without_extra_rounding(schema,value):
    fields=BASE|dict(value=value)
    if schema is MeasurementRead:fields['id']=1
    result=schema.model_validate(fields)
    assert struct.pack('>d',result.value)==struct.pack('>d',float(value))
    assert math.isfinite(result.value)
    assert json.loads(result.model_dump_json())['value']==float(value)


@pytest.mark.parametrize('schema',[MeasurementCreate,MeasurementUpdate,MeasurementRead])
@pytest.mark.parametrize('value',INVALID)
def test_numeric_rejections_are_explicit_and_coherent(schema,value):
    with pytest.raises(ValidationError) as caught:
        schema.model_validate(BASE|dict(id=1,value=value))
    error=caught.value.errors(include_input=False)[0]
    assert error['loc']==('value',) and error['type'].startswith('measurement_number_')


def test_null_omission_contract_is_not_changed_by_b_mes_02():
    assert MeasurementUpdate().model_dump(exclude_unset=True)=={}
    assert MeasurementUpdate(value=None).model_dump(exclude_unset=True)=={'value':None}
    # Explicit null handling for mandatory SQL fields remains B-MES-03.


@pytest.mark.parametrize('value',VALID)
def test_existing_event_numeric_contract_is_preserved(value):
    event=Event(event_id='BMES02',sensor_ref='temp',observed_at=STAMP,value=value,unit='C',quality='good')
    assert event.value==float(value)
    if float(value)==0:assert math.copysign(1,event.value)==1


@pytest.mark.parametrize('method',['POST','PATCH'])
@pytest.mark.parametrize('value',[True,'42.125',float('nan'),float('inf'),-float('inf'),2**53+1])
def test_http_refusal_is_safe_json_before_any_mutation(records,method,value):
    db,client=records
    before=db.get(Measurement,9).value
    body=BASE|dict(value=value) if method=='POST' else dict(value=value)
    path='/api/v1/measurements' if method=='POST' else '/api/v1/measurements/9'
    response=client.request(method,path,content=json.dumps(body),headers={'Content-Type':'application/json'})
    assert response.status_code==422,response.text
    assert response.json()['detail'][0]['type'].startswith('measurement_number_')
    assert 'input' not in response.json()['detail'][0]
    assert db.get(Measurement,9).value==before and not db.new and not db.dirty


def test_legacy_and_professional_reads_refuse_corrupt_stored_value_without_repair(records):
    db,client=records
    row=db.get(Measurement,9);row.value=float('inf');db.flush()
    for path in ('/api/v1/measurements/9','/api/v1/measurements?sensor_id=1'):
        response=client.get(path)
        assert response.status_code==503,response.text
        assert response.json()['detail']['code']=='MEASUREMENT_VALUE_UNAVAILABLE'
        assert 'Infinity' not in response.text
    with pytest.raises(MeasurementNumericReadError):read_business(db,'measurements',1,{},9)
    with pytest.raises(MeasurementNumericReadError):read_business(db,'measurements',1,{'sensor_id':'1'})
    assert math.isinf(row.value)  # No silent correction of historical data.
