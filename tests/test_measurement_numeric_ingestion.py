"""B-MES-02 acquisition compatibility; preserve API JSON and explicit CSV conversion."""
import json
import struct
import pytest
from ingestion.test_routes import channel
from ingestion.test_contracts import EVENT
from ingestion.test_csv import envelope,CONFIG,HEADER,ROW
from app.services.ingestion_csv import parse_file
from app.schemas.measurement import MeasurementRead


@pytest.mark.parametrize('profile,text,number',[
    ('csv-v1-comma-dot','42.125',42.125),('csv-v1-comma-dot','"42.125"',42.125),
    ('csv-v1-comma-dot','1.2345678901234567',1.2345678901234567),
    ('csv-v1-comma-dot','1.25e2',125.0),('csv-v1-comma-dot','9007199254740994',9007199254740994.0),
    ('csv-v1-semicolon-comma','42,125',42.125),
])
def test_legitimate_csv_text_conversion_still_produces_a_valid_numeric_read(profile,text,number):
    content=HEADER+ROW.replace('42.125',text)
    if profile=='csv-v1-semicolon-comma':content=HEADER.replace(',',';')+ROW.replace(',',';').replace('42.125',text)
    batch,_,_,_,errors,_=parse_file(envelope(content,profile=profile),CONFIG)
    assert not errors
    event=batch.events[0]
    result=MeasurementRead(id=1,sensor_id=5,timestamp=event.observed_at,value=event.value,quality=event.quality)
    assert struct.pack('>d',result.value)==struct.pack('>d',number)


@pytest.mark.parametrize('text',['NaN','Infinity','-Infinity','true','false','1e999','9007199254740993'])
def test_csv_numeric_rejection_keeps_existing_safe_error_contract(text):
    parsed=parse_file(envelope(HEADER+ROW.replace('42.125',text)),CONFIG)
    assert parsed[4] and parsed[4][0]['field']=='value'
    assert parsed[4][0]['code'] in ('CSV_NUMBER_FORMAT','CSV_CANONICAL_INVALID')
    assert 'input' not in parsed[4][0]


@pytest.mark.parametrize('value',[True,False,'42.125',float('nan'),float('inf'),-float('inf'),2**53+1])
def test_machine_api_keeps_rejections_and_does_not_call_admission(channel,value):
    client,service=channel
    raw=json.dumps(dict(schema_version='ingestion-v1',batch_key='BMES02',events=[EVENT|dict(value=value)]))
    response=client.post('/api/v1/ingestion/batches',content=raw,headers={'Content-Type':'application/json'})
    assert response.status_code==422,response.text
    assert 'input' not in response.text
    service.admit.assert_not_called()
