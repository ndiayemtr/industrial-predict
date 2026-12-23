"""ING-01.2 bounded atomic admission. No training, configuration discovery or I/O at import."""
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import hmac
import logging
import re
import secrets
import time
from uuid import UUID, uuid4

from sqlalchemy import func, select, text
from app.models.ingestion import IngestionSource, IngestionBatch, IngestionLine
from app.models.measurement import Measurement
from app.repositories.ingestion_repository import IngestionRepository
from app.schemas.ingestion import BatchCommand, SourceCommand

INGEST = 'measurements:ingest'
READ = 'ingestion:read'


class IngestionError(Exception):
    def __init__(self, status, code, *, position=None, field=None):
        self.status = status
        self.detail = dict(code=code, correlation_id=str(uuid4()), admitted=None if status == 503 else 0)
        if position is not None:
            self.detail['position'] = position
        if field is not None:
            self.detail['field'] = field
        super().__init__(code)


def credential():
    identifier = str(uuid4())
    secret = secrets.token_urlsafe(32)
    token = f'ig1.{identifier}.{secret}'
    return identifier, token, sha256(token.encode('ascii')).hexdigest()


def token_id(token):
    if type(token) is not str or not re.fullmatch(r'ig1\.[0-9a-f-]{36}\.[A-Za-z0-9_-]{43}', token):
        raise IngestionError(401, 'INGESTION_UNAUTHENTICATED')
    try:
        identifier = str(UUID(token.split('.')[1]))
    except ValueError:
        raise IngestionError(401, 'INGESTION_UNAUTHENTICATED') from None
    if identifier != token.split('.')[1]:
        raise IngestionError(401, 'INGESTION_UNAUTHENTICATED')
    return identifier


def authenticate(repo, token, permission):
    source = repo.source(token_id(token))
    if (source is None or source.revoked_at is not None
            or source.config.get('access_mode') == 'CSV_ONLY'
            or not hmac.compare_digest(source.secret_digest, sha256(token.encode('ascii')).hexdigest())):
        raise IngestionError(401, 'INGESTION_UNAUTHENTICATED')
    config = SourceCommand.model_validate(source.config)
    if config.company_id != source.company_id:
        raise IngestionError(503, 'INGESTION_SOURCE_INTEGRITY')
    if permission not in config.permissions:
        raise IngestionError(403, 'INGESTION_PERMISSION_REQUIRED')
    return source, config


def check_mapping(repo, config):
    sensors = repo.sensors([m.sensor_id for m in config.mapping.values()], config.company_id)
    for mapping in config.mapping.values():
        sensor = sensors.get(mapping.sensor_id)
        if sensor is None or sensor.status != 'active' or sensor.unit != mapping.unit:
            raise IngestionError(403, 'INGESTION_SENSOR_SCOPE_OR_UNIT')
    return sensors


def resolve_event(config, event, position=None):
    """Shared mapping/unit resolution for parsing diagnostics and atomic admission."""
    mapping = config.mapping.get(event.sensor_ref)
    if mapping is None:
        raise IngestionError(403, 'INGESTION_SENSOR_NOT_AUTHORIZED', position=position, field='sensor_ref')
    if event.unit != mapping.unit:
        raise IngestionError(422, 'INGESTION_UNIT_MISMATCH', position=position, field='unit')
    return mapping, dict(sensor_id=mapping.sensor_id, observed_at=event.observed_at.isoformat(timespec='microseconds'),
        value=event.value, unit=event.unit, quality=event.quality)


def provision(db, command, actor, now, *, persist=None):
    """Operator-only primitive, called after qualified owner identity (not exposed by HTTP)."""
    check_mapping(IngestionRepository(db), command)
    # CSV sources have no technical credential. Keep the existing digest column inert.
    identifier, token, digest = (str(uuid4()), None, '0' * 64) if command.access_mode == 'CSV_ONLY' else credential()
    source = IngestionSource(id=identifier, company_id=command.company_id, name=command.name,
        config=command.model_dump(), version=1, secret_digest=digest, created_at=now,
        revoked_at=None, audit=[dict(action='PROVISION', actor=actor, at=now.isoformat(), version=1)])
    if persist is None:
        db.add(source)
        db.flush()
    else:
        persist(source, 'create', 0)
    return source, token


def change_credential(db, source_id, company_id, actor, now, *, revoke, persist=None):
    source = IngestionRepository(db).source(source_id)
    if source is None or source.company_id != company_id:
        raise IngestionError(404, 'INGESTION_SOURCE_UNAVAILABLE')
    if source.revoked_at is not None:
        raise IngestionError(409, 'INGESTION_SOURCE_REVOKED')
    if not revoke and source.config.get('access_mode') == 'CSV_ONLY':
        raise IngestionError(409, 'INGESTION_CSV_SOURCE_NO_CREDENTIAL')
    if persist is not None:
        db.expunge(source)  # bounded writer owns SQL; never issue an app-role ORM UPDATE
    token = None
    if revoke:
        source.revoked_at = now
    else:
        secret = secrets.token_urlsafe(32)
        token = f'ig1.{source.id}.{secret}'
        source.secret_digest = sha256(token.encode('ascii')).hexdigest()
    source.version += 1
    source.audit = [*source.audit, dict(action='REVOKE' if revoke else 'ROTATE', actor=actor,
        at=now.isoformat(), version=source.version)]
    if persist is None:
        db.flush()
    else:
        persist(source, 'revoke' if revoke else 'rotate', source.version - 1)
    return token


class IngestionService:
    def __init__(self, *, sql, guard, clock=lambda: datetime.now(timezone.utc), schema='public'):
        if not callable(guard) or not re.fullmatch(r'(?:public|ing012_test_[0-9a-f]{32})', schema):
            raise ValueError('INGESTION_EXPLICIT_BINDING_REQUIRED')
        if sql.engine.echo or not sql.engine.hide_parameters or sql.engine.logger.isEnabledFor(logging.DEBUG):
            raise ValueError('INGESTION_UNSAFE_SQL_LOGGING')
        self.sql, self.guard, self.clock, self.schema = sql, guard, clock, schema

    @contextmanager
    def transaction(self):
        if self.sql.engine.echo or not self.sql.engine.hide_parameters or self.sql.engine.logger.isEnabledFor(logging.DEBUG):
            raise IngestionError(503, 'INGESTION_UNSAFE_SQL_LOGGING')
        self.guard(self.sql)
        with self.sql.session() as db:
            if db.get_bind().dialect.name != 'postgresql':
                raise IngestionError(503, 'INGESTION_POSTGRES_REQUIRED')
            db.execute(text('SET TRANSACTION ISOLATION LEVEL READ COMMITTED'))
            db.execute(text(f'SET LOCAL search_path TO "{self.schema}", pg_catalog'))
            db.execute(text("SET LOCAL lock_timeout = '3s'"))
            db.execute(text("SET LOCAL statement_timeout = '5s'"))
            try:
                yield db, IngestionRepository(db)
            except Exception:
                db.rollback()
                raise

    def admit(self, token, command: BatchCommand, byte_count):
        with self.transaction() as (db, repo):
            source, config = authenticate(repo, token, INGEST)
            return self.admit_in_transaction(db, repo, source, config, command, byte_count,
                lambda: authenticate(repo, token, INGEST)[0])

    def admit_in_transaction(self, db, repo, source, config, command, byte_count,
                             reauthorize, *, metadata=None, actor=None, preview=False):
        """Shared admission engine. Authority is supplied by the authenticated adapter.

        Preview takes the same locks and validates without any flush or commit.
        """
        started = time.monotonic()
        version = source.version
        if byte_count > config.max_bytes or len(command.events) > config.max_rows:
            raise IngestionError(413, 'INGESTION_SOURCE_LIMIT')
        check_mapping(repo, config)
        payload = command.model_dump(mode='json')
        if metadata is not None:
            payload['_transport'] = metadata
            payload['_actor'] = actor
        old = repo.batch(source.id, command.batch_key)
        if old is not None:
            if ({k:v for k,v in old.payload.items() if k != '_actor'} if metadata else old.payload) != ({k:v for k,v in payload.items() if k != '_actor'} if metadata else payload):
                raise IngestionError(409, 'INGESTION_BATCH_KEY_CONFLICT')
            reauthorize()
            return repo.receipt(old), True
        now = self.clock()
        count = db.execute(select(func.count()).select_from(IngestionBatch).where(
            IngestionBatch.source_id == source.id,
            IngestionBatch.received_at > now - timedelta(minutes=1))).scalar_one()
        if count >= config.batches_per_minute:
            raise IngestionError(429, 'INGESTION_RATE_LIMIT')
        batch = IngestionBatch(id=str(uuid4()), source_id=source.id, company_id=source.company_id,
            batch_key=command.batch_key, payload=payload, source_version=version, source_config=source.config,
            received_at=now, retain_until=now + timedelta(days=config.retention_days), state='COMPLETED',
            row_count=len(command.events), inserted_count=0, repeated_count=0)
        pending = []
        seen = {}
        planned = set()
        for position, event in enumerate(command.events, 1):
            if time.monotonic() - started > 10:
                raise IngestionError(503, 'INGESTION_DEADLINE')
            mapping, measure = resolve_event(config, event, position)
            original = seen.get(event.event_id) or repo.original(source.id, event.event_id)
            if original is not None:
                if original.canonical_measure != measure:
                    raise IngestionError(409, 'INGESTION_EVENT_CONFLICT', position=position)
                mid = original.measurement_id
                batch.repeated_count += 1
            else:
                if not now - timedelta(seconds=config.max_age_seconds) <= event.observed_at <= now + timedelta(seconds=config.future_tolerance_seconds):
                    raise IngestionError(422, 'INGESTION_TIMESTAMP_WINDOW', position=position, field='observed_at')
                if (mapping.sensor_id,event.observed_at) in planned or repo.historical(mapping.sensor_id, event.observed_at):
                    raise IngestionError(409, 'INGESTION_SENSOR_INSTANT_CONFLICT', position=position)
                measurement = Measurement(sensor_id=mapping.sensor_id, timestamp=event.observed_at,
                    value=event.value, quality=event.quality)
                if not preview:
                    db.add(measurement)
                    db.flush()
                mid = measurement.id
                planned.add((mapping.sensor_id,event.observed_at))
                batch.inserted_count += 1
            line = IngestionLine(id=str(uuid4()), batch_id=batch.id, source_id=source.id, company_id=source.company_id,
                position=position, event_id=event.event_id, sensor_id=mapping.sensor_id, observed_at=event.observed_at,
                measurement_id=mid, is_original=original is None, canonical_measure=measure)
            pending.append(line)
            seen.setdefault(event.event_id, line)
        fresh = reauthorize()
        if fresh.version != version:
            raise IngestionError(403, 'INGESTION_AUTHORIZATION_CHANGED')
        check_mapping(repo, config)
        if time.monotonic() - started > 10:
            raise IngestionError(503, 'INGESTION_DEADLINE')
        if preview:
            return dict(counts=dict(total=batch.row_count, inserted=batch.inserted_count, repeated=batch.repeated_count, rejected=0)), False
        db.add(batch)
        db.flush()
        db.add_all(pending)
        db.flush()
        receipt = repo.receipt(batch)
        db.commit()
        return receipt, False


    def receipt(self, token, batch_id):
        with self.transaction() as (db, repo):
            source, _ = authenticate(repo, token, READ)
            batch = db.execute(select(IngestionBatch).where(IngestionBatch.id == batch_id,
                IngestionBatch.source_id == source.id, IngestionBatch.company_id == source.company_id)).scalar_one_or_none()
            if batch is None:
                raise IngestionError(404, 'INGESTION_BATCH_UNAVAILABLE')
            return repo.receipt(batch)
