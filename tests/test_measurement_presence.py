"""B-MES-03 omission/null/zero contracts without public data mutations."""
from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from app.schemas.measurement import MeasurementCreate, MeasurementRead, MeasurementUpdate
from app.schemas.ingestion import Event
from app.models import Measurement
from test_measurement_temporal_reads import records
from ingestion.test_csv import envelope, HEADER, ROW, CONFIG
from app.services.ingestion_csv import parse_file
from app.services.ingestion import IngestionError
from ingestion.test_routes import channel

BASE=dict(sensor_id=1,timestamp='2026-12-29T12:00:00.123456Z',value=0,quality='good')
FIELDS=('timestamp','value','quality')


@pytest.mark.parametrize('field',FIELDS)
def test_patch_omission_preserves_and_explicit_null_is_rejected(field):
    assert MeasurementUpdate().model_dump(exclude_unset=True)=={}
    with pytest.raises(ValidationError) as caught:MeasurementUpdate(**{field:None})
    assert caught.value.errors()[0]['type']=='measurement_null_not_allowed'
    dto=MeasurementUpdate(**{field:BASE[field]})
    assert dto.model_fields_set=={field} and set(dto.model_dump(exclude_unset=True))=={field}


@pytest.mark.parametrize('field',('sensor_id',*FIELDS))
def test_create_null_is_never_defaulted(field):
    with pytest.raises(ValidationError):MeasurementCreate(**(BASE|{field:None}))


@pytest.mark.parametrize('field',('sensor_id','timestamp','value'))
def test_create_required_omission_is_rejected(field):
    with pytest.raises(ValidationError):MeasurementCreate(**{k:v for k,v in BASE.items() if k!=field})


def test_quality_default_is_create_only_and_zero_is_present():
    assert MeasurementCreate(**{k:v for k,v in BASE.items() if k!='quality'}).quality=='good'
    assert MeasurementUpdate(value=0).model_dump(exclude_unset=True)=={'value':0.0}
    with pytest.raises(ValidationError):MeasurementRead(id=1,**{k:v for k,v in BASE.items() if k!='quality'})
    assert MeasurementRead(id=1,**(BASE|{'quality':'missing'})).value==0
    for schema in (MeasurementCreate,MeasurementRead,MeasurementUpdate):
        properties=schema.model_json_schema()['properties']
        for field in FIELDS:assert 'anyOf' not in properties[field]
    assert not MeasurementUpdate.model_json_schema().get('required')


@pytest.mark.parametrize('value',[0,-1,True,'1',1.5,None])
def test_create_identifiers_are_positive_native_integers(value):
    with pytest.raises(ValidationError):MeasurementCreate(**(BASE|{'sensor_id':value}))


@pytest.mark.parametrize('field',FIELDS)
def test_http_patch_null_is_422_before_any_change(records,field):
    db,client=records;row=db.get(Measurement,9)
    before=(row.timestamp,row.value,row.quality)
    response=client.patch('/api/v1/measurements/9',json={field:None,'value':None} if field=='value' else {field:None})
    assert response.status_code==422,response.text
    assert response.json()['detail'][0]['type']=='measurement_null_not_allowed'
    assert 'ne peut pas être nul' in response.json()['detail'][0]['msg']
    assert (row.timestamp,row.value,row.quality)==before and not db.dirty


def test_http_required_missing_and_bad_paths_are_explicit(records):
    _,client=records
    response=client.post('/api/v1/measurements',json={})
    assert response.status_code==422 and all('obligatoire' in e['msg'] for e in response.json()['detail'])
    for path in ('/api/v1/measurements/0','/api/v1/measurements/sensor/0'):
        response=client.get(path);assert response.status_code==422,response.text
        assert 'strictement positif' in response.json()['detail'][0]['msg']


@pytest.mark.parametrize('field',('event_id','sensor_ref','observed_at','value','unit','quality'))
@pytest.mark.parametrize('null',[False,True])
def test_api_event_required_fields_remain_required_even_for_missing_quality(field,null):
    event=dict(event_id='BMES03',sensor_ref='temp',observed_at=BASE['timestamp'],value=0,unit='C',quality='missing')
    if null:event[field]=None
    else:event.pop(field)
    with pytest.raises(ValidationError):Event.model_validate(event)


@pytest.mark.parametrize('value',[None,'omitted'])
def test_machine_api_rejects_absent_value_before_admission(channel,value):
    client,service=channel
    event=dict(event_id='BMES03',sensor_ref='temp',observed_at=BASE['timestamp'],value=0,unit='C',quality='missing')
    if value=='omitted':event.pop('value')
    else:event['value']=value
    response=client.post('/api/v1/ingestion/batches',json=dict(schema_version='ingestion-v1',batch_key='BMES03',events=[event]))
    assert response.status_code==422,response.text
    service.admit.assert_not_called()


@pytest.mark.parametrize('cell',['','null','NULL',' '])
def test_csv_absent_number_does_not_become_zero(cell):
    parsed=parse_file(envelope(HEADER+ROW.replace('42.125',cell)),CONFIG)
    assert parsed[0] is None and parsed[4][0]['field']=='value'
    assert parsed[4][0]['code']=='CSV_NUMBER_FORMAT'


def test_csv_zero_missing_quality_and_generated_event_id_keep_their_contract():
    parsed=parse_file(envelope(HEADER+ROW.replace('42.125','0').replace('suspect','missing')),CONFIG)
    assert not parsed[4] and parsed[0].events[0].value==0
    assert parsed[0].events[0].quality=='missing' and parsed[0].events[0].event_id.startswith('csv-v1:')
    for content in (HEADER+ROW.replace('suspect',''),HEADER+ROW.replace('suspect','null')):
        assert parse_file(envelope(content),CONFIG)[4][0]['field']=='quality'
    with pytest.raises(IngestionError) as caught:parse_file(envelope(HEADER.replace(',value','')+ROW),CONFIG)
    assert caught.value.detail['code']=='CSV_HEADERS_INVALID'
