import base64
import pytest
from app.schemas.ingestion import SourceCommand
from app.services.ingestion import IngestionError
from app.services.ingestion_csv import CsvCommand, CsvPolicy, parse_file

SID='00000000-0000-0000-0000-000000000001'
HEADER='sensor_ref,observed_at,value,unit,quality\n'
ROW='temp,2026-12-23T08:00:00Z,42.125,°C,suspect\n'
CONFIG=SourceCommand(company_id=2,name='CSV synthetic',data_origin='synthetic_test',mapping={'temp':{'sensor_id':5,'unit':'°C'}},permissions=['measurements:ingest'])

def envelope(content=HEADER+ROW, **extra):
    return CsvCommand.model_validate(dict(source_id=SID,profile='csv-v1-comma-dot',filename='synthetic.csv',
        content_base64=base64.b64encode(content.encode()).decode())|extra)

def test_stable_identity_excludes_filename_order_offset_value_quality():
    a=parse_file(envelope(),CONFIG)[0].events[0]
    b=parse_file(envelope((HEADER+ROW).replace('08:00:00Z','09:00:00+01:00'),filename='renamed.csv'),CONFIG)[0].events[0]
    c=parse_file(envelope((HEADER+ROW).replace('42.125','43.125').replace('suspect','bad')),CONFIG)[0].events[0]
    assert a.event_id==b.event_id==c.event_id and a.observed_at==b.observed_at
    assert a.value!=c.value and a.quality!=c.quality

def test_semicolon_decimal_comma_and_bom():
    parsed=parse_file(envelope('\ufeff'+HEADER.replace(',',';')+ROW.replace(',',';').replace('42.125','42,125'),profile='csv-v1-semicolon-comma'),CONFIG)
    assert parsed[0].events[0].value==42.125 and not parsed[4]

@pytest.mark.parametrize('change',[
    lambda x:x.replace('42.125','NaN'),lambda x:x.replace('42.125','1e999'),
    lambda x:x.replace('42.125',''),lambda x:x.replace('42.125','true'),
    lambda x:x.replace('08:00:00Z','08:00:00'),lambda x:x.replace('°C','K'),
    lambda x:x.replace('suspect',''),lambda x:x.replace('temp,','foreign,'),
    lambda x:x.replace('42.125','9007199254740993'),
])
def test_canonical_and_scope_errors_are_safe(change):
    result=parse_file(envelope(HEADER+change(ROW)),CONFIG)
    assert result[4] and 'input' not in str(result[4]) and 'foreign' not in str(result[4])

@pytest.mark.parametrize('content,filename,code',[
    (HEADER,'empty.csv','CSV_EMPTY'),
    (HEADER+ROW,'../unsafe.csv','CSV_FILENAME_OR_FORMAT'),
    (HEADER+ROW,'archive.zip','CSV_FILENAME_OR_FORMAT'),
    (HEADER.replace('unit','quality')+ROW,'bad.csv','CSV_HEADERS_INVALID'),
    (HEADER+'"unterminated','bad.csv','CSV_STRUCTURE_INVALID'),
    (HEADER+'\x00','bad.csv','CSV_TEXT_REQUIRED'),
])
def test_structure_and_file_restrictions(content,filename,code):
    with pytest.raises(IngestionError) as e:parse_file(envelope(content,filename=filename),CONFIG)
    assert e.value.detail['code']==code

def test_row_byte_and_field_limits():
    with pytest.raises(IngestionError):parse_file(envelope(HEADER+ROW*2),CONFIG.model_copy(update={'max_rows':1}))
    with pytest.raises(IngestionError):parse_file(envelope(HEADER+ROW*100),CONFIG.model_copy(update={'max_bytes':1024}))
    assert parse_file(envelope(HEADER+ROW.replace('temp','a'*2049)),CONFIG)[4]
    assert parse_file(envelope(HEADER+ROW.replace('temp','a'*65)),CONFIG,CsvPolicy(field_chars=64))[4]
    with pytest.raises(ValueError):CsvPolicy(preview_rows=11)
    with pytest.raises(ValueError):CsvPolicy(parse_seconds=0)


@pytest.mark.parametrize('missing', [('sensor_ref',),('observed_at',),('value',),('unit',),('quality',),('value','quality')])
def test_missing_required_headers_only_expose_public_column_names(missing):
    columns=[c for c in HEADER.strip().split(',') if c not in missing]
    with pytest.raises(IngestionError) as caught:parse_file(envelope(','.join(columns)+'\n'),CONFIG)
    assert caught.value.status==422
    assert caught.value.detail['code']=='CSV_HEADERS_INVALID'
    assert caught.value.detail['missing_columns']==list(missing)


@pytest.mark.parametrize('headers',[HEADER.strip()+',PRIVATE_COLUMN',HEADER.strip()+',value'])
def test_unknown_or_duplicate_header_does_not_echo_submitted_names(headers):
    with pytest.raises(IngestionError) as caught:parse_file(envelope(headers+'\n'),CONFIG)
    assert caught.value.detail['code']=='CSV_HEADERS_INVALID'
    assert 'missing_columns' not in caught.value.detail and 'PRIVATE' not in str(caught.value.detail)
