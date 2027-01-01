"""Minimal immutable evidence. Separate transaction; never stores payloads or credentials."""
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import hmac
import logging
import os
from uuid import uuid4
from sqlalchemy import select
from app.models.ingestion import IngestionRefusal, IngestionSource
from app.services.ingestion import token_id, IngestionError

CODES = frozenset(['INGESTION_SOURCE_VERSION_CONFLICT', 'INGESTION_RESOURCE_UNAVAILABLE', 'CSV_UTF8_REQUIRED', 'CSV_CANONICAL_INVALID', 'CSV_EMPTY', 'CSV_ENCODING_INVALID', 'CSV_ENVELOPE_INVALID', 'CSV_ENVELOPE_LIMIT', 'CSV_FILENAME_OR_FORMAT', 'CSV_HEADERS_INVALID', 'CSV_JSON_ENVELOPE_REQUIRED', 'CSV_NUMBER_FORMAT', 'CSV_ONLY', 'CSV_PARSE_TIMEOUT', 'CSV_POLICY_BOUNDS', 'CSV_PREVIEW_EXPIRED_OR_CHANGED', 'CSV_PREVIEW_REQUIRED', 'CSV_PREVIEW_TTL_BOUNDS', 'CSV_RESERVED_EVENT_NAMESPACE', 'CSV_SOURCE_BYTE_LIMIT', 'CSV_SOURCE_ROW_LIMIT', 'CSV_STORAGE_REJECTED', 'CSV_STRUCTURE_INVALID', 'CSV_STRUCTURE_OR_FIELD_LIMIT', 'CSV_TEXT_REQUIRED', 'CSV_UPLOAD_TIMEOUT', 'CSV_VALIDATION_FAILED', 'INGESTION_AUTHORIZATION_CHANGED', 'INGESTION_BATCH_KEY_CONFLICT', 'INGESTION_BATCH_UNAVAILABLE', 'INGESTION_BODY_LIMIT', 'INGESTION_BODY_TIMEOUT', 'INGESTION_CONFLICT', 'INGESTION_CONTRACT_INVALID', 'INGESTION_CSV_SOURCE_NO_CREDENTIAL', 'INGESTION_DEADLINE', 'INGESTION_EVENT_CONFLICT', 'INGESTION_EXPLICIT_BINDING_REQUIRED', 'INGESTION_JSON_REQUIRED', 'INGESTION_MACHINE_CHANNEL_REQUIRED', 'INGESTION_PERMISSION_REQUIRED', 'INGESTION_POSTGRES_REQUIRED', 'INGESTION_RATE_LIMIT', 'INGESTION_RUNTIME_UNAVAILABLE', 'INGESTION_SENSOR_INSTANT_CONFLICT', 'INGESTION_SENSOR_NOT_AUTHORIZED', 'INGESTION_SENSOR_SCOPE_OR_UNIT', 'INGESTION_SOURCE_INTEGRITY', 'INGESTION_SOURCE_LIMIT', 'INGESTION_SOURCE_REVOKED', 'INGESTION_SOURCE_UNAVAILABLE', 'INGESTION_STORAGE_UNAVAILABLE', 'INGESTION_TIMESTAMP_WINDOW', 'INGESTION_UNAUTHENTICATED', 'INGESTION_UNAVAILABLE', 'INGESTION_UNIT_MISMATCH', 'INGESTION_UNSAFE_SQL_LOGGING'])
VALIDATION_CODES = frozenset(('missing','extra_forbidden','int_type','float_type','string_type','string_too_long','string_too_short','literal_error','value_error','finite_number','list_type','dict_type','datetime_parsing','datetime_type','too_long','too_short'))
FIELDS = frozenset(('row','batch','sensor_ref','observed_at','value','unit','quality','event_id','schema_version','events','source_id','filename','profile'))
COLUMNS = ('sensor_ref','observed_at','value','unit','quality')


def projection(detail):
    result = {}
    for name in ('position','total_errors'):
        value = detail.get(name)
        if type(value) is int and 0 <= value <= 100000: result[name] = value
    if detail.get('field') in FIELDS: result['field'] = detail['field']
    missing = detail.get('missing_columns')
    if isinstance(missing,list): result['missing_columns'] = [x for x in COLUMNS if x in missing]
    errors = detail.get('errors')
    if isinstance(errors,list):
        result['errors'] = []
        for error in errors[:20]:
            if not isinstance(error,dict): continue
            if error.get('code') in VALIDATION_CODES:
                location = error.get('location')
                item = {'code':'INGESTION_CONTRACT_INVALID'}
                if isinstance(location,list):
                    fields = [part for part in location if type(part) is str and part in FIELDS]
                    if fields: item['field'] = fields[-1]
                    if len(location)>1 and location[0]=='events' and type(location[1]) is int and 0<=location[1]<1000:
                        item['position'] = location[1]+1
                result['errors'].append(item)
                continue
            if error.get('code') not in CODES: continue
            item = {'code':error['code']}
            if error.get('field') in FIELDS: item['field'] = error['field']
            row = error.get('row')
            if type(row) is int and 2 <= row <= 1001: item['row'] = row
            result['errors'].append(item)
    return result


def retention_days():
    days = int(os.environ.get('ING_REFUSAL_RETENTION_DAYS', '90'))
    if not 1 <= days <= 3650: raise ValueError('ING_REFUSAL_RETENTION_BOUNDS')
    return days


def persist(db, company, source, channel, status, detail):
    code = detail.get('code')
    if code not in CODES: code = 'INGESTION_UNAVAILABLE'
    days = retention_days()
    now = datetime.now(timezone.utc)
    row = IngestionRefusal(id=detail.get('correlation_id') or str(uuid4()), company_id=company,
        source_id=source, channel=channel, status=status, code=code, received_at=now,
        retain_until=now+timedelta(days=days), diagnostics=projection(detail))
    db.add(row)
    db.commit()


def record_api(service, token, status, detail):
    # A syntactically valid source id alone cannot attach evidence to a tenant.
    try:
        sid = token_id(token)
        with service.transaction() as (db, _):
            source = db.execute(select(IngestionSource).where(IngestionSource.id == sid)).scalar_one_or_none()
            if source is None or not hmac.compare_digest(source.secret_digest, sha256(token.encode('ascii')).hexdigest()): return
            persist(db, source.company_id, source.id, 'REST_JSON', status, detail)
            return True
    except IngestionError as error:
        if error.status != 401: logging.getLogger(__name__).warning('ING_REFUSAL_RECORD_UNAVAILABLE')
    except Exception:
        logging.getLogger(__name__).warning('ING_REFUSAL_RECORD_UNAVAILABLE')


def record_csv(management, reference, company, command, confirm, status, detail):
    try:
        with management.context(reference, company) as (db, caller):
            from app.services.ingestion_management import can_manage
            if not can_manage(management.runtime, caller, company): return
            sid = None
            if command is not None:
                source = db.execute(select(IngestionSource).where(IngestionSource.id == command.source_id,
                    IngestionSource.company_id == company)).scalar_one_or_none()
                if source is not None: sid = source.id
            persist(db, company, sid, 'CSV_CONFIRM' if confirm else 'CSV_PREVIEW', status, detail)
            return True
    except Exception:
        logging.getLogger(__name__).warning('ING_REFUSAL_RECORD_UNAVAILABLE')


def view(row):
    return {name:getattr(row,name) for name in ('id','company_id','source_id','channel','status','code','received_at','retain_until','diagnostics')}
