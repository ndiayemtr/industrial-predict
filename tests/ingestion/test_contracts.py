from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4
import pytest
from pydantic import ValidationError
from app.schemas.ingestion import Event, BatchCommand, SourceCommand, parse_json
from app.services.ingestion import credential, token_id, IngestionError

EVENT = dict(event_id='e1', sensor_ref='temp', observed_at='2026-12-22T10:00:00.123456+01:00', value=1.25, unit='°C', quality='suspect')


def test_utc_and_quality_preserved():
    event = Event.model_validate(EVENT)
    assert event.observed_at == datetime(2026, 12, 22, 9, 0, 0, 123456, tzinfo=timezone.utc)
    assert event.quality == 'suspect'


@pytest.mark.parametrize('value', [True, False, None, '2.5', float('nan'), float('inf'), -float('inf'), 9007199254740993, 10**400])
def test_reject_bad_numbers(value):
    with pytest.raises(ValidationError): Event.model_validate(EVENT | dict(value=value))


@pytest.mark.parametrize('value', ['2026-12-22T10:00:00', '2026-12-22', 0, '2026-12-22T10:00:00.1234567Z', '2026-12-22T10:00:00+25:00', '2026-02-30T10:00:00Z'])
def test_reject_dates(value):
    with pytest.raises(ValidationError): Event.model_validate(EVENT | dict(observed_at=value))


@pytest.mark.parametrize('extra', [dict(company_id=1), dict(synthetic=False), dict(actor=1), dict(quality='GOOD'), dict(event_id=''), dict(event_id='x'*101), dict(unit='')])
def test_strict_event(extra):
    with pytest.raises(ValidationError): Event.model_validate(EVENT | extra)


@pytest.mark.parametrize('quality', ['good', 'suspect', 'bad', 'missing', 'estimated'])
def test_degraded_quality_never_promoted(quality):
    assert Event.model_validate(EVENT | dict(quality=quality)).quality == quality


@pytest.mark.parametrize('raw', [b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}', b'{"a":{"b":1,"b":2}}'])
def test_invalid_json(raw):
    with pytest.raises(ValueError): parse_json(raw)


def test_batch_contract_and_bounds():
    body = dict(schema_version='ingestion-v1', batch_key='batch-1', events=[EVENT])
    assert BatchCommand.model_validate(body).events[0].quality == 'suspect'
    for change in (dict(events=[]), dict(events=[EVENT]*1001), dict(schema_version='v2'), dict(company_id=1)):
        with pytest.raises(ValidationError): BatchCommand.model_validate(body | change)


def test_source_permissions_are_explicit_and_bounded():
    body = dict(company_id=1, name='synthetic qualification', data_origin='synthetic_test', mapping={'temp':dict(sensor_id=1, unit='°C')}, permissions=['ingestion:read'])
    assert SourceCommand.model_validate(body).permissions == ['ingestion:read']
    for change in (dict(permissions=[]), dict(permissions=['ingestion:manage']), dict(permissions=['ingestion:read']*2), dict(max_rows=True), dict(max_bytes=1048577), dict(company_id='1')):
        with pytest.raises(ValidationError): SourceCommand.model_validate(body | change)


def test_credential_has_only_digest_storage_and_strict_identifier():
    identifier, token, digest = credential()
    assert token_id(token) == identifier
    assert digest == sha256(token.encode()).hexdigest() and token not in digest
    with pytest.raises(IngestionError): token_id('browser-session')


def test_offline_migration_is_additive():
    from ingestion_migrate import render
    sql = render()
    assert sql.count('CREATE TABLE public.ingestion_') == 4  # independent registry plus three domain tables
    assert 'ALTER TABLE public.measurements' not in sql
    assert 'UPDATE public.measurements' not in sql and 'INSERT INTO public.measurements' not in sql
    assert 'GRANT ' not in sql
    assert 'ON public.measurements' in sql  # guard for future admitted measures, no historical DML

def test_csv_source_mode_does_not_require_or_accept_api_permissions():
    body = dict(company_id=1, name='CSV only', data_origin='synthetic_test',
        mapping={'temp': dict(sensor_id=1, unit='°C')}, access_mode='CSV_ONLY', permissions=[])
    assert SourceCommand.model_validate(body).permissions == []
    for change in (dict(permissions=['measurements:ingest']), dict(access_mode='CSV'),
                   dict(access_mode='API_CSV'), dict(mapping={})):
        with pytest.raises(ValidationError):
            SourceCommand.model_validate(body | change)


def test_csv_provision_never_generates_a_technical_credential(monkeypatch):
    from types import SimpleNamespace
    from app.services import ingestion
    body = SourceCommand(company_id=1, name='CSV only', data_origin='synthetic_test',
        mapping={'temp': dict(sensor_id=1, unit='°C')}, access_mode='CSV_ONLY', permissions=[])
    monkeypatch.setattr(ingestion, 'check_mapping', lambda *_: None)
    def forbidden():
        raise AssertionError('CSV must never generate a technical secret')
    monkeypatch.setattr(ingestion, 'credential', forbidden)
    stored = []
    db = SimpleNamespace(add=stored.append, flush=lambda: None)
    source, token = ingestion.provision(db, body, 'test', datetime.now(timezone.utc))
    assert token is None and source.secret_digest == '0' * 64
    assert stored == [source] and source.config['permissions'] == []
    assert source.config['access_mode'] == 'CSV_ONLY'


def test_csv_source_migration_only_replaces_bounded_writer():
    from ingestion_migrate import render
    sql = render('ing_0003_csv_sources')
    assert 'CREATE OR REPLACE FUNCTION public.ing012_manage_source_v1' in sql
    assert 'INGESTION_CSV_SOURCE_NO_CREDENTIAL' in sql
    assert 'DROP TABLE' not in sql and 'UPDATE public.measurements' not in sql
