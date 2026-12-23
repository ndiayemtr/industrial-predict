"""CSV-only source permissions and credentials on disposable PostgreSQL schemas only."""
import base64
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from app.schemas.ingestion import SourceCommand, canonical
from app.services.ingestion import IngestionError
from app.services.ingestion_csv import CsvCommand, CsvIngestionService
from app.core.caller_session import CallerForbidden
from ingestion.test_postgres import isolated
from ingestion.test_management_postgres import management


def source_command(**changes):
    return SourceCommand.model_validate(dict(company_id=1, name='CSV-only SYNTHETIC',
        data_origin='synthetic_test', mapping={'temp': dict(sensor_id=1, unit='°C')},
        access_mode='CSV_ONLY', permissions=[]) | changes)


def test_csv_only_create_admit_replay_provenance_and_revoke(management):
    m = management
    with TestClient(m.app, base_url='https://localhost:4443') as client:
        client.headers.update({'Authorization': 'Bearer '+m.secret, 'X-Company-ID': '1',
            'Origin': 'https://localhost:4443'})
        response = client.post('/api/v1/ingestion-management/sources', json=source_command().model_dump())
        assert response.status_code == 200, response.text
        created = response.json()
        assert 'token' not in created
        source = created['source']
        assert source['access_mode'] == 'CSV_ONLY' and source['permissions'] == []
        sid = source['id']
        assert 'access_mode' not in source['limits']
        forged = 'ig1.'+sid+'.'+'A'*43
        with pytest.raises(IngestionError) as failure:
            m.x.service.receipt(forged, str(uuid4()))
        assert failure.value.status == 401
        rotation = client.post('/api/v1/ingestion-management/sources/'+sid+'/rotate',
            json=dict(expected_version=1, confirmed=True))
        assert rotation.status_code == 409 and 'token' not in rotation.json()
    service = CsvIngestionService(m.service, engine=m.x.service)
    content = 'sensor_ref,observed_at,value,unit,quality\ntemp,2026-12-22T08:41:00Z,12.5,°C,estimated\n'
    command = CsvCommand(source_id=sid, profile='csv-v1-comma-dot',
        filename='synthetic.csv', content_base64=base64.b64encode(content.encode()).decode())
    preview = service.execute(m.reference, 1, command)
    assert preview['can_confirm'] and preview['counts']['inserted'] == 1
    approved = command.model_copy(update=dict(confirmed=True, confirmation=preview['confirmation']))
    result = service.execute(m.reference, 1, approved, confirm=True)
    replay = service.execute(m.reference, 1, approved, confirm=True)
    assert result['receipt']['counts']['inserted'] == 1
    assert replay['replay'] and replay['receipt'] == result['receipt']
    line = result['receipt']['lines'][0]
    assert line['measure']['quality'] == 'estimated'
    provenance = m.service.read(m.reference, 1, 'measurement-provenance', {}, sid=line['measurement_id'])
    assert provenance['provenance']['channel'] == 'CSV'
    with pytest.raises(IngestionError):
        service.execute(m.other, 2, command)
    m.service.write(m.reference, 1, 'revoke', sid=sid, expected=1)
    with pytest.raises(IngestionError) as failure:
        service.execute(m.reference, 1, command)
    assert failure.value.status == 409
    consulted = m.service.read(m.reference, 1, 'batches', {}, sid=result['receipt']['batch_id'])['receipt']
    assert {k: v for k, v in consulted.items() if k != 'lines'} == {k: v for k, v in result['receipt'].items() if k != 'lines'}
    assert [{k: v for k, v in item.items() if k != 'context'} for item in consulted['lines']] == result['receipt']['lines']
    assert consulted['lines'][0]['context']['sensor_name'] == 'SYNTHETIC temperature'


def test_csv_creation_preserves_server_scope_and_permissions(management):
    m = management
    with pytest.raises(CallerForbidden):
        m.service.write(m.reference, 2, 'create', command=source_command(company_id=2))
    with pytest.raises(IngestionError) as failure:
        m.service.write(m.reference, 1, 'create', command=source_command(mapping={'temp': dict(sensor_id=2, unit='°C')}))
    assert failure.value.status == 403 and 'sensor_id' not in str(failure.value.detail)
    with m.x.operator() as db:
        db.execute(text("DELETE FROM membership_permissions WHERE membership_id=1 AND permission='permissions:manage'"))
    try:
        with pytest.raises(CallerForbidden):
            m.service.write(m.reference, 1, 'create', command=source_command())
    finally:
        with m.x.operator() as db:
            db.execute(text("INSERT INTO membership_permissions VALUES(1,'permissions:manage','company_admin')"))


def test_writer_refuses_direct_csv_api_permission_or_rotation(management):
    m = management
    created = m.service.write(m.reference, 1, 'create', command=source_command())
    sql = '''SELECT public.ing012_manage_source_v1(:reference,1,:action,:id,:version,CAST(:config AS jsonb),:digest)'''
    for values in [
        dict(action='create', id=str(uuid4()), version=0,
             config=canonical(source_command().model_dump() | dict(permissions=['measurements:ingest'])), digest='0'*64),
        dict(action='create', id=str(uuid4()), version=0,
             config=canonical(source_command().model_dump()), digest='a'*64),
        dict(action='rotate', id=created['source']['id'], version=1, config='{}', digest='a'*64),
    ]:
        with pytest.raises(DBAPIError):
            with m.runtime.sql.session() as db:
                m.runtime._configure(db)
                db.execute(text(sql), dict(reference=m.reference.digest, **values))
