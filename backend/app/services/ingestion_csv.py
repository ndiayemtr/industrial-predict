"""Bounded CSV adapter. No raw-file storage, second admission engine or SQL owner."""
import base64
import binascii
import csv
import hmac
import io
import re
import secrets
import time
from dataclasses import dataclass
from hashlib import sha256
from typing import Annotated, Literal
from pydantic import Field, ValidationError
from app.core.caller_session import CallerForbidden
from app.schemas.ingestion import StrictContract, Identifier, Event, BatchCommand, SourceCommand, canonical
from app.services.ingestion import IngestionService, IngestionError, INGEST, check_mapping, resolve_event
from app.services.ingestion_management import can_manage, identifier


class CsvCommand(StrictContract):
    source_id: Annotated[str, Field(min_length=36, max_length=36)]
    profile: Literal['csv-v1-comma-dot', 'csv-v1-semicolon-comma']
    filename: Annotated[str, Field(min_length=1, max_length=150)]
    content_base64: Annotated[str, Field(min_length=1, max_length=1398104)]
    batch_key: Identifier | None = None
    confirmation: Annotated[str, Field(max_length=512)] | None = None
    confirmed: bool = False


REQUIRED = ('sensor_ref', 'observed_at', 'value', 'unit', 'quality')


@dataclass(frozen=True)
class CsvPolicy:
    field_chars: int = 2048
    parse_seconds: int = 3
    preview_rows: int = 10
    error_limit: int = 20

    def __post_init__(self):
        for value, low, high in ((self.field_chars,64,8192),(self.parse_seconds,1,5),
                                (self.preview_rows,1,10),(self.error_limit,1,20)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError('CSV_POLICY_BOUNDS')


def parse_file(command, config, policy=CsvPolicy()):
    """Only explicit UTF-8 profiles; bounded allocations, safe error codes, no input echo."""
    if (not re.fullmatch(r'[^/\\:\x00-\x1f]{1,146}\.csv', command.filename, re.I)
            or command.filename in ('.csv', '..csv')):
        raise IngestionError(415, 'CSV_FILENAME_OR_FORMAT')
    try:
        raw = base64.b64decode(command.content_base64, validate=True)
    except (ValueError, binascii.Error):
        raise IngestionError(422, 'CSV_ENCODING_INVALID') from None
    if len(raw) > config.max_bytes:
        raise IngestionError(413, 'CSV_SOURCE_BYTE_LIMIT')
    try:
        content = raw.decode('utf-8-sig')
    except UnicodeError:
        raise IngestionError(415, 'CSV_UTF8_REQUIRED') from None
    if '\x00' in content:
        raise IngestionError(415, 'CSV_TEXT_REQUIRED')
    separator = ',' if command.profile == 'csv-v1-comma-dot' else ';'
    decimal = '.' if separator == ',' else ','
    reader = csv.reader(io.StringIO(content, newline=''), delimiter=separator, strict=True)
    events, errors, positions = [], [], []
    total = 0
    started = time.monotonic()
    try:
        headers = next(reader, [])
        if (len(headers) != len(set(headers)) or not set(REQUIRED) <= set(headers)
                or set(headers) - {*REQUIRED, 'event_id'} or len(headers) > 6):
            error = IngestionError(422, 'CSV_HEADERS_INVALID')
            # Only public contract names, never submitted/unknown headers.
            missing = [name for name in REQUIRED if name not in headers]
            if missing:
                error.detail['missing_columns'] = missing
            raise error
        for row in reader:
            total += 1
            if total > config.max_rows:
                raise IngestionError(413, 'CSV_SOURCE_ROW_LIMIT')
            if time.monotonic() - started > policy.parse_seconds:
                raise IngestionError(408, 'CSV_PARSE_TIMEOUT')
            if len(row) != len(headers) or any(len(v) > policy.field_chars for v in row):
                errors.append(dict(row=total+1, field='row', code='CSV_STRUCTURE_OR_FIELD_LIMIT'))
                continue
            item = dict(zip(headers, row))
            number = item['value']
            if not re.fullmatch(r'-?(?:0|[1-9]\d*)(?:' + re.escape(decimal) + r'\d+)?(?:[eE][+-]?\d+)?', number):
                errors.append(dict(row=total+1, field='value', code='CSV_NUMBER_FORMAT'))
                continue
            number = number.replace(decimal, '.')
            try:
                value = int(number) if re.fullmatch(r'-?\d+', number) else float(number)
                event = Event.model_validate({**item, 'event_id': item.get('event_id') or 'csv-placeholder', 'value': value})
                mapping, _ = resolve_event(config, event)
                if not item.get('event_id'):
                    identity = canonical(['csv-v1', command.source_id, mapping.sensor_id,
                        event.observed_at.isoformat(timespec='microseconds')])
                    event = event.model_copy(update={'event_id': 'csv-v1:' + sha256(identity.encode()).hexdigest()})
                elif item['event_id'].startswith('csv-v1:'):
                    errors.append(dict(row=total+1, field='event_id', code='CSV_RESERVED_EVENT_NAMESPACE'))
                    continue
                events.append(event)
                positions.append(total+1)
            except IngestionError as error:
                errors.append(dict(row=total+1, field=error.detail.get('field','row'), code=error.detail['code']))
            except (ValidationError, ValueError, OverflowError) as error:
                field = str(error.errors(include_input=False)[0]['loc'][0]) if isinstance(error, ValidationError) else 'value'
                errors.append(dict(row=total+1, field=field, code='CSV_CANONICAL_INVALID'))
    except csv.Error:
        raise IngestionError(422, 'CSV_STRUCTURE_INVALID') from None
    if not total:
        raise IngestionError(422, 'CSV_EMPTY')
    fingerprint = sha256(raw).hexdigest()
    key = command.batch_key or 'csv-v1:' + sha256(canonical([command.source_id, command.profile, fingerprint]).encode()).hexdigest()
    batch = BatchCommand(schema_version='ingestion-v1', batch_key=key, events=events) if events else None
    return batch, len(raw), total, positions, errors, fingerprint


class CsvIngestionService:
    def __init__(self, management, *, engine=None, ttl_seconds=300, secret=None, clock=time.time, policy=CsvPolicy()):
        if not 30 <= ttl_seconds <= 900:
            raise ValueError('CSV_PREVIEW_TTL_BOUNDS')
        self.management = management
        self.engine = engine
        self.ttl, self.secret, self.clock = ttl_seconds, secret or secrets.token_bytes(32), clock
        self.policy = policy

    def authorize(self, reference, company):
        with self.management.context(reference, company) as (_, caller):
            if not can_manage(self.management.runtime, caller, company):
                raise CallerForbidden()

    def _ticket(self, command, reference, company, version, expires):
        # No session digest is exposed. Restart invalidates previews, never receipts.
        binding = canonical([command.model_dump(exclude={'confirmation', 'confirmed'}),
            reference.digest, company, version, expires]).encode()
        return str(expires) + '.' + hmac.new(self.secret, binding, 'sha256').hexdigest()

    def execute(self, reference, company, command, *, confirm=False):
        runtime = self.management.runtime
        engine = self.engine or IngestionService(sql=runtime.sql, guard=self.management.guard)
        with engine.transaction() as (db, repo):
            caller = runtime._caller(db, reference, runtime.clock())
            if not can_manage(runtime, caller, company):
                raise CallerForbidden()
            source = repo.source(identifier(command.source_id))
            if source is None or source.company_id != company:
                raise IngestionError(404, 'INGESTION_SOURCE_UNAVAILABLE')
            if source.revoked_at is not None:
                raise IngestionError(409, 'INGESTION_SOURCE_REVOKED')
            config = SourceCommand.model_validate(source.config)
            if config.company_id != company or (config.access_mode != 'CSV_ONLY' and INGEST not in config.permissions):
                raise CallerForbidden()
            version = source.version
            check_mapping(repo, config)
            if confirm:
                if not command.confirmed or not command.confirmation:
                    raise IngestionError(409, 'CSV_PREVIEW_REQUIRED')
                try:
                    expires = int(command.confirmation.split('.')[0])
                    if not self.clock() <= expires <= self.clock() + self.ttl:
                        raise ValueError()
                    expected = self._ticket(command, reference, company, version, expires)
                    if not hmac.compare_digest(command.confirmation, expected):
                        raise ValueError()
                except (ValueError, TypeError):
                    raise IngestionError(409, 'CSV_PREVIEW_EXPIRED_OR_CHANGED') from None
            batch, size, total, positions, errors, fingerprint = parse_file(command, config, self.policy)
            actor = dict(kind='professional_user', user_id=caller.identity.user_id)
            def reauthorize():
                fresh = runtime._caller(db, reference, runtime.clock())
                refreshed = repo.source(source.id)
                if (fresh.identity != caller.identity or not can_manage(runtime, fresh, company)
                        or refreshed.revoked_at is not None or refreshed.version != version):
                    raise CallerForbidden()
                return refreshed
            metadata = dict(channel='CSV', profile=command.profile, file_sha256=fingerprint)
            result, replay = None, False
            if not errors and batch is not None:
                try:
                    result, replay = engine.admit_in_transaction(db, repo, source, config, batch,
                        size, reauthorize, metadata=metadata, actor=actor, preview=not confirm)
                except IngestionError as error:
                    if confirm or error.status not in (409, 422):
                        raise
                    pos = error.detail.get('position')
                    errors.append(dict(row=positions[pos-1] if pos else None,
                        field=error.detail.get('field', 'batch'), code=error.detail['code']))
            if confirm:
                if errors:
                    public = IngestionError(422, 'CSV_VALIDATION_FAILED')
                    public.detail.update(errors=errors[:self.policy.error_limit], total_errors=len(errors))
                    raise public
                return dict(company_id=company, source=self.management.view(db, source), receipt=result, replay=replay)
            reauthorize()
            expires = int(self.clock()) + self.ttl
            return dict(company_id=company, source=self.management.view(db, source), profile=command.profile,
                mapping_version=1, source_version=version, batch_key=batch.batch_key if batch else command.batch_key,
                rows=total, valid_rows=total-len({e['row'] for e in errors if e['row']}),
                invalid_rows=len({e['row'] for e in errors if e['row']}),
                preview=[dict(row=p, **e.model_dump(mode='json')) for p, e in zip(positions[:self.policy.preview_rows], batch.events[:self.policy.preview_rows] if batch else [])],
                errors=errors[:self.policy.error_limit], total_errors=len(errors), can_confirm=not errors,
                counts=result['counts'] if result else None, replay=replay, expires_at=expires,
                confirmation=self._ticket(command, reference, company, version, expires) if not errors else None)
