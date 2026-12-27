"""X01-X09 complements on the existing disposable PostgreSQL harness only.

No writes target public DEV tables, no new server/container, no browser recipe.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event as Signal, local
import time
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from types import SimpleNamespace

from app.api.routes.professional_business import read_business
from app.api.routes.ingestion import create_ingestion_router
from app.core.caller_session import CallerForbidden, CallerUnauthenticated
from app.models.ingestion import IngestionLine
from app.models.measurement import Measurement
from app.repositories.ingestion_repository import IngestionRepository
from app.schemas.ingestion import SourceCommand
from app.services.ingestion import IngestionError
from app.services.ingestion_csv import CsvCommand, CsvIngestionService
from ingestion.test_postgres import isolated, command, count, NOW
from ingestion.test_management_postgres import management, config


def csv_source(m, company=1, **options):
    source = m.service.write(m.reference if company == 1 else m.other, company, 'create', command=
        SourceCommand.model_validate(dict(company_id=company, name='X QUALIFICATION SYNTHETIC CSV',
            data_origin='synthetic_test', access_mode='CSV_ONLY', permissions=[],
            mapping={'temp': dict(sensor_id=company, unit='°C')}) | options))['source']
    return source['id']


def csv_command(sid, stamp, *, value=65, quality='good'):
    raw = ('sensor_ref,observed_at,value,unit,quality\n'
           f'temp,{stamp.isoformat(timespec="microseconds")},{value},°C,{quality}\n')
    return CsvCommand(source_id=sid, profile='csv-v1-comma-dot', filename='qualification.csv',
        content_base64=base64.b64encode(raw.encode('utf-8')).decode('ascii'))


def approve(service, ref, company, body):
    preview = service.execute(ref, company, body)
    assert preview['can_confirm']
    return body.model_copy(update=dict(confirmed=True, confirmation=preview['confirmation']))


@pytest.mark.parametrize('channel', ['API', 'CSV'])
@pytest.mark.parametrize('multiplicity', [1, 2])
def test_identical_single_or_duplicate_history_never_gets_ingestion_provenance(management, channel, multiplicity):
    m = management
    stamp = NOW - timedelta(days=2, minutes=multiplicity*10+(1 if channel == 'CSV' else 0))
    with m.x.operator() as db:
        for _ in range(multiplicity):
            db.add(Measurement(sensor_id=1, timestamp=stamp, value=65, quality='good'))
    with m.x.operator() as db:
        snapshot = db.execute(select(Measurement.id, Measurement.sensor_id, Measurement.timestamp,
            Measurement.value, Measurement.quality).where(Measurement.timestamp == stamp)).all()
        assert len(snapshot) == multiplicity
    before = count(m.x)
    if channel == 'API':
        created = m.service.write(m.reference, 1, 'create', command=config())
        with pytest.raises(IngestionError) as failure:
            m.x.service.admit(created['token'], command(stamp=stamp, value=65, quality='good'), 200)
        assert failure.value.status == 409
    else:
        sid = csv_source(m)
        result = CsvIngestionService(m.service, engine=m.x.service).execute(m.reference, 1, csv_command(sid, stamp))
        assert not result['can_confirm'] and result['confirmation'] is None
        assert result['errors'][0]['code'] == 'INGESTION_SENSOR_INSTANT_CONFLICT'
    assert count(m.x) == before
    with m.x.operator() as db:
        assert db.execute(select(Measurement.id, Measurement.sensor_id, Measurement.timestamp,
            Measurement.value, Measurement.quality).where(Measurement.timestamp == stamp)).all() == snapshot
        assert not db.execute(select(IngestionLine.id).where(
            IngestionLine.measurement_id.in_([row.id for row in snapshot]))).all()


@pytest.mark.parametrize('winner', ['API', 'CSV'])
def test_mixed_api_csv_contend_for_one_sensor_instant_under_observed_lock(management, monkeypatch, winner):
    m = management
    api = m.service.write(m.reference, 1, 'create', command=config())
    csv_sid = csv_source(m)
    csv_service = CsvIngestionService(m.service, engine=m.x.service)
    stamp = NOW - timedelta(hours=3, minutes=1 if winner == 'API' else 2)
    csv_body = approve(csv_service, m.reference, 1, csv_command(csv_sid, stamp))
    api_body = command(stamp=stamp, value=65, quality='good')
    reached, release, attempting = Signal(), Signal(), Signal()
    thread = local()
    competitor_pid = []
    original = IngestionRepository.historical

    def hold(repo, sensor, instant):
        if getattr(thread, 'label', '') == 'first' and not reached.is_set():
            reached.set()
            assert release.wait(8)
        return original(repo, sensor, instant)

    def track(conn, cursor, statement, parameters, context, executemany):
        if getattr(thread, 'label', '') == 'second' and 'pg_advisory_xact_lock' in statement:
            competitor_pid.append(conn.connection.driver_connection.info.backend_pid)
            attempting.set()

    def submit(channel, label):
        thread.label = label
        try:
            if channel == 'API':
                result, replay = m.x.service.admit(api['token'], api_body, 200)
            else:
                response = csv_service.execute(m.reference, 1, csv_body, confirm=True)
                result, replay = response['receipt'], response['replay']
            return result, replay
        except IngestionError as error:
            return error.status

    before = count(m.x)
    monkeypatch.setattr(IngestionRepository, 'historical', hold)
    event.listen(m.x.app_engine, 'before_cursor_execute', track)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(submit, winner, 'first')
            assert reached.wait(8)
            second = pool.submit(submit, 'CSV' if winner == 'API' else 'API', 'second')
            try:
                assert attempting.wait(2)
                deadline, blocked = time.monotonic()+2, False
                while time.monotonic() < deadline:
                    with m.x.owner.connect() as db:
                        blocked = db.execute(text('SELECT cardinality(pg_blocking_pids(:pid)) > 0'),
                            dict(pid=competitor_pid[0])).scalar_one()
                    if blocked:
                        break
                    time.sleep(.02)
                assert blocked, 'The specific mixed-channel competitor must visibly wait'
            finally:
                release.set()
            receipt, replay = first.result(timeout=12)
            assert replay is False and receipt['counts']['inserted'] == 1
            assert second.result(timeout=12) == 409
    finally:
        release.set()
        event.remove(m.x.app_engine, 'before_cursor_execute', track)
    assert count(m.x) == tuple(n+1 for n in before)


@pytest.mark.parametrize('phase', ['before_commit', 'after_commit'])
def test_csv_uncertain_commit_never_announces_success_and_recovers_one_receipt(management, monkeypatch, phase):
    m = management
    sid = csv_source(m)
    # This HTTP adapter uses its real runtime clock, unlike the injected core clock.
    # Keep the incident under test independent of the date when this test is rerun.
    body = csv_command(sid, m.runtime.clock() - timedelta(hours=4, minutes=1 if phase == 'before_commit' else 2))
    headers = {'Origin': 'https://localhost:4443', 'X-Company-ID': '1', 'Authorization': 'Bearer '+m.secret}
    with TestClient(m.app, base_url='https://localhost:4443') as client:
        preview = client.post('/api/v1/ingestion-management/csv/preview', headers=headers, json=body.model_dump())
        assert preview.status_code == 200 and preview.json()['can_confirm']
        approved = body.model_copy(update=dict(confirmed=True, confirmation=preview.json()['confirmation']))
        original = Session.commit
        def uncertain(db):
            if phase == 'after_commit':
                original(db)
            raise OperationalError('SYNTHETIC_PRIVATE_COMMIT', {}, Exception('SYNTHETIC_PRIVATE_DETAIL'))
        before = count(m.x)
        with monkeypatch.context() as patch:
            patch.setattr(Session, 'commit', uncertain)
            failed = client.post('/api/v1/ingestion-management/csv/confirm', headers=headers, json=approved.model_dump())
        assert failed.status_code == 503 and failed.json()['detail']['admitted'] is None
        assert 'SYNTHETIC_PRIVATE' not in failed.text
        assert count(m.x) == (tuple(n+1 for n in before) if phase == 'after_commit' else before)
        recovered = client.post('/api/v1/ingestion-management/csv/confirm', headers=headers, json=approved.model_dump())
        assert recovered.status_code == 200
        assert recovered.json()['replay'] is (phase == 'after_commit')
        repeated = client.post('/api/v1/ingestion-management/csv/confirm', headers=headers, json=approved.model_dump())
        assert repeated.json()['replay'] is True
        assert repeated.json()['receipt']['batch_id'] == recovered.json()['receipt']['batch_id']
        assert count(m.x) == tuple(n+1 for n in before)


@pytest.mark.parametrize('channel', ['API', 'CSV'])
def test_positive_second_tenant_admission_and_foreign_read_refusal(management, channel):
    m = management
    stamp = NOW - timedelta(hours=5, minutes=1 if channel == 'API' else 2)
    if channel == 'API':
        created = m.service.write(m.other, 2, 'create', command=config(2, 2))
        receipt, _ = m.x.service.admit(created['token'], command(stamp=stamp), 200)
    else:
        sid = csv_source(m, company=2)
        service = CsvIngestionService(m.service, engine=m.x.service)
        body = approve(service, m.other, 2, csv_command(sid, stamp))
        receipt = service.execute(m.other, 2, body, confirm=True)['receipt']
    mid = receipt['lines'][0]['measurement_id']
    assert receipt['company_id'] == 2 and receipt['lines'][0]['sensor_id'] == 2
    with m.x.operator() as db:
        assert read_business(db, 'measurements', 2, {}, mid)['id'] == mid
        with pytest.raises(Exception) as failure:
            read_business(db, 'measurements', 1, {}, mid)
        assert failure.value.status_code == 404
    assert m.service.read(m.other, 2, 'batches', {}, sid=receipt['batch_id'])['receipt']['company_id'] == 2
    with pytest.raises(IngestionError) as failure:
        m.service.read(m.reference, 1, 'batches', {}, sid=receipt['batch_id'])
    assert failure.value.status == 404


@pytest.mark.parametrize('change', ['permission', 'session'])
def test_real_csv_authority_change_after_preview_blocks_confirmation(management, change):
    m = management
    service = CsvIngestionService(m.service, engine=m.x.service)
    sid = csv_source(m)
    approved = approve(service, m.reference, 1, csv_command(sid, NOW-timedelta(hours=6, minutes=1 if change == 'permission' else 2)))
    before = count(m.x)
    with m.x.operator() as db:
        if change == 'permission':
            db.execute(text("DELETE FROM membership_permissions WHERE membership_id=1 AND permission='permissions:manage'"))
        else:
            db.execute(text('UPDATE application_sessions SET revoked_at=clock_timestamp() WHERE secret_digest=:digest'), dict(digest=m.reference.digest))
    try:
        with pytest.raises(CallerForbidden if change == 'permission' else CallerUnauthenticated):
            service.execute(m.reference, 1, approved, confirm=True)
        assert count(m.x) == before
    finally:
        with m.x.operator() as db:
            if change == 'permission':
                db.execute(text("INSERT INTO membership_permissions VALUES(1,'permissions:manage','company_admin')"))
            else:
                db.execute(text('UPDATE application_sessions SET revoked_at=NULL WHERE secret_digest=:digest'), dict(digest=m.reference.digest))


def test_csv_http_own_envelope_bounds_and_contract_rejections(management):
    m = management
    sid = csv_source(m)
    body = csv_command(sid, NOW-timedelta(hours=7))
    headers = {'Origin': 'https://localhost:4443', 'X-Company-ID': '1',
        'Authorization': 'Bearer '+m.secret, 'Content-Type': 'application/json'}
    before = count(m.x)
    with TestClient(m.app, base_url='https://localhost:4443') as client:
        endpoint = '/api/v1/ingestion-management/csv/preview'
        assert client.post(endpoint, headers=headers, content=b' '*1400001).status_code == 413
        assert client.post(endpoint, headers=headers, content=b'{"source_id":"one","source_id":"two"}').status_code == 422
        for changes in [dict(profile='CSV-v2'), dict(company_id=2), dict(content_base64='SYNTHETIC_PRIVATE_INVALID%')]:
            response = client.post(endpoint, headers=headers, json=body.model_dump() | changes)
            assert response.status_code == 422 and 'SYNTHETIC_PRIVATE' not in response.text
        assert client.post(endpoint, headers={**headers, 'Content-Encoding':'gzip'}, json=body.model_dump()).status_code == 415
    assert count(m.x) == before


@pytest.mark.parametrize('channel', ['API', 'CSV'])
def test_source_row_or_rate_limit_has_no_partial_admission(management, channel):
    m = management
    before = count(m.x)
    if channel == 'API':
        created = m.service.write(m.reference, 1, 'create', command=config().model_copy(update={'max_rows':1}))
        body = command(stamp=NOW-timedelta(hours=8))
        with pytest.raises(IngestionError) as failure:
            m.x.service.admit(created['token'], body.model_copy(update={'events':[body.events[0],body.events[0]]}), 200)
        assert failure.value.status == 413 and count(m.x) == before
    else:
        sid = csv_source(m, batches_per_minute=1)
        service = CsvIngestionService(m.service, engine=m.x.service)
        body = approve(service, m.reference, 1, csv_command(sid, NOW-timedelta(hours=9)))
        receipt = service.execute(m.reference, 1, body, confirm=True)['receipt']
        assert service.execute(m.reference, 1, body, confirm=True)['receipt']['batch_id'] == receipt['batch_id']
        with pytest.raises(IngestionError) as failure:
            service.execute(m.reference, 1, csv_command(sid, NOW-timedelta(hours=9, minutes=1)))
        assert failure.value.status == 429 and count(m.x) == tuple(n+1 for n in before)


@pytest.mark.parametrize('offset', [timedelta(days=-31), timedelta(seconds=31)])
def test_csv_source_time_window_refuses_old_and_future_without_writes(management, offset):
    m = management
    service = CsvIngestionService(m.service, engine=m.x.service)
    sid = csv_source(m)
    before = count(m.x)
    result = service.execute(m.reference, 1, csv_command(sid, NOW+offset))
    assert not result['can_confirm'] and result['confirmation'] is None
    assert result['errors'][0]['code'] == 'INGESTION_TIMESTAMP_WINDOW'
    assert result['errors'][0]['field'] == 'observed_at'
    assert count(m.x) == before


def test_csv_reordered_offset_equivalent_file_reuses_original_measurements(management):
    m = management
    sid = csv_source(m)
    service = CsvIngestionService(m.service, engine=m.x.service)
    body = csv_command(sid, NOW-timedelta(hours=11))
    header, first = base64.b64decode(body.content_base64).decode('utf-8').splitlines()
    second = first.replace('01:00:00.000000+00:00', '01:01:00.123456+00:00').replace(',65,', ',66,')
    assert second != first
    raw = header+'\n'+first+'\n'+second+'\n'
    body = body.model_copy(update={'content_base64':base64.b64encode(raw.encode('utf-8')).decode('ascii')})
    original = service.execute(m.reference, 1, approve(service, m.reference, 1, body), confirm=True)['receipt']
    before = count(m.x)
    changed = header+'\n'+second.replace('01:01:00.123456+00:00','02:01:00.123456+01:00')+'\n'+first+'\n'
    reordered = body.model_copy(update={'filename':'reordered.csv', 'content_base64':base64.b64encode(changed.encode('utf-8')).decode('ascii')})
    result = service.execute(m.reference, 1, approve(service, m.reference, 1, reordered), confirm=True)
    assert not result['replay'] and result['receipt']['batch_id'] != original['batch_id']
    assert result['receipt']['counts'] == dict(total=2, inserted=0, repeated=2, rejected=0)
    assert [line['measurement_id'] for line in result['receipt']['lines']] == [line['measurement_id'] for line in reversed(original['lines'])]
    after = count(m.x)
    assert after == (before[0],before[1]+1,before[2]+2)


@pytest.mark.parametrize('phase', ['before_commit', 'after_commit'])
def test_api_uncertain_commit_recovers_without_confusing_csv_evidence(management, monkeypatch, phase):
    m = management
    source = m.service.write(m.reference, 1, 'create', command=config())
    body = command(stamp=NOW-timedelta(hours=10, minutes=1 if phase=='before_commit' else 2)).model_dump(mode='json')
    app = FastAPI(); app.state.ingestion_service = m.x.service
    app.include_router(create_ingestion_router(service=m.x.service, profile=SimpleNamespace(origin='https://localhost:4443')))
    with TestClient(app, base_url='https://localhost:4443') as client:
        client.headers['Authorization'] = 'Bearer '+source['token']
        before = count(m.x)
        commit = Session.commit
        def uncertain(db):
            if phase == 'after_commit':commit(db)
            raise OperationalError('SYNTHETIC_PRIVATE_COMMIT',{},Exception('SYNTHETIC_PRIVATE_DETAIL'))
        with monkeypatch.context() as patch:
            patch.setattr(Session,'commit',uncertain)
            failed = client.post('/api/v1/ingestion/batches',json=body)
        assert failed.status_code == 503 and failed.json()['detail']['admitted'] is None
        assert 'SYNTHETIC_PRIVATE' not in failed.text
        assert count(m.x) == (tuple(n+1 for n in before) if phase == 'after_commit' else before)
        recovered = client.post('/api/v1/ingestion/batches',json=body)
        assert recovered.status_code == (200 if phase=='after_commit' else 201)
        again = client.post('/api/v1/ingestion/batches',json=body)
        assert again.status_code == 200 and again.json()['batch_id'] == recovered.json()['batch_id']
        assert count(m.x) == tuple(n+1 for n in before)
