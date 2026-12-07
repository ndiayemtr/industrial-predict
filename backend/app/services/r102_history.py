"""Explicit record command: recompute, revalidate locked sources, insert atomically."""
from app.services.user_identity import member_labels
from hashlib import sha256
from datetime import datetime, timedelta
from types import SimpleNamespace
from sqlalchemy import select, func, text
from sqlalchemy.dialects.postgresql import insert
from app.core.authorization import Permission
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.models.sensor import Sensor
from app.models.r102_record import R102Record
from app.schemas.r102_record import RecordRead, RecordResult
from app.schemas.p101_analysis import ComputedAnalysis
from app import p101_dev_loader as reader
from app.p101_persistence.canonical import canonical_projection

READ = (Permission.PREDICTIONS_READ, Permission.ASSETS_READ, Permission.MEASUREMENTS_READ)
WRITE = READ + (Permission.MAINTENANCE_WRITE, Permission.PREDICTIONS_ANALYZE)


class RecordConflict(ValueError):
    pass


def prepare_record(outcome, request, scope, author, now):
    advice = outcome.recommendation
    if (type(outcome) is not ComputedAnalysis or advice is None or advice.status != 'RECOMMENDED'):
        raise RecordConflict('R102_NOT_ELIGIBLE')
    evidence = advice.evidence
    if (outcome.equipment_id != scope.id or outcome.target_measurement_id != request.analysis.target_measurement_id
            or evidence.get('sensor_id') != request.analysis.sensor_id
            or evidence.get('business_sha256') != request.expected_business_sha256):
        raise RecordConflict('R102_STALE_ANALYSIS')
    key = sha256(f'{scope.company_id}/{scope.id}/{request.analysis.sensor_id}/'
                 f'{outcome.target_measurement_id}/{advice.rule_id}/{advice.rule_version}/'
                 f'{request.expected_business_sha256}'.encode()).hexdigest()
    return dict(company_id=scope.company_id, equipment_id=scope.id, sensor_id=request.analysis.sensor_id,
        target_measurement_id=outcome.target_measurement_id, rule_id=advice.rule_id,
        rule_version=advice.rule_version, synthetic=outcome.synthetic, author_user_id=author,
        recorded_at=now, deduplication_key=key, snapshot=outcome.model_dump(mode='json'))


def verify_sources(db, result, request):
    """Compare the locked current sources to the trusted computed snapshot, including phantoms."""
    chain = db.execute(reader.CHAIN_SQL.where(reader.n.c.id == result.asset.sensor_id).limit(2)).mappings().all()
    expected = dict(company_id=result.asset.company_id, site_company_id=result.asset.company_id,
        site_id=result.asset.site_id, equipment_site_id=result.asset.site_id,
        equipment_id=result.asset.equipment_id, sensor_equipment_id=result.asset.equipment_id,
        sensor_id=result.asset.sensor_id, sensor_type='temperature', unit='°C')
    if len(chain) != 1 or dict(chain[0]) != expected:
        raise RecordConflict('R102_STALE_ANALYSIS')
    target = db.execute(reader.MEASUREMENT_SQL.where(reader.m.c.id == result.target.measurement_id,
        reader.m.c.sensor_id == result.asset.sensor_id).limit(2)).mappings().all()
    stamp = datetime.fromisoformat(result.target.timestamp.replace('Z', '+00:00'))
    refs = db.execute(reader.MEASUREMENT_SQL.where(reader.m.c.sensor_id == result.asset.sensor_id,
        reader.m.c.id != result.target.measurement_id, reader.m.c.timestamp >= stamp-timedelta(days=10),
        reader.m.c.timestamp <= min(stamp, request.analysis.cutoff_utc))
        .order_by(reader.m.c.timestamp, reader.m.c.id).limit(33)).mappings().all()
    def actual(row):
        return dict(id=row['id'], sensor_id=row['sensor_id'], timestamp=row['timestamp'].isoformat(),
                    value=row['value'], quality=row['quality'])
    def original(row):
        return dict(id=row.measurement_id, sensor_id=row.asset.sensor_id, timestamp=row.timestamp,
                    value=row.value, quality=row.quality)
    current = dict(target=[actual(row) for row in target], references=[actual(row) for row in refs])
    previous = dict(target=[original(result.target)], references=[original(row) for row in result.references])
    if canonical_projection(current, limit=32768) != canonical_projection(previous, limit=32768):
        raise RecordConflict('R102_STALE_ANALYSIS')


class R102HistoryService:
    def __init__(self, runtime):
        self.runtime = runtime

    def record(self, *, reference, equipment_id, company_id, request):
        if request.analysis.company_id != company_id:
            raise CallerForbidden()
        caller = self.runtime.current_caller(reference=reference, now=self.runtime.clock())
        if not self.runtime._allowed(caller, company_id, WRITE):
            raise CallerForbidden()
        if self.runtime.analysis is None:
            raise CallerProviderUnavailable()
        # Finish P101's separate READ ONLY transaction before acquiring write locks:
        # the session store holds exclusive identity locks, so nesting it would deadlock.
        outcome, evidence = self.runtime.analysis.analyze_with_evidence(
            reference=reference, equipment_id=equipment_id, request=request.analysis)
        prepare_record(outcome, request, SimpleNamespace(id=equipment_id, company_id=company_id),
                       caller.identity.user_id, self.runtime.clock())
        with self.runtime.authorized_equipment(reference=reference, equipment_id=equipment_id,
                permissions=WRITE, write=True) as (db, scope):
            if scope.company_id != company_id or scope.site_id != request.analysis.site_id:
                raise CallerForbidden()
            sensor = db.execute(select(Sensor.id).where(Sensor.id == request.analysis.sensor_id,
                Sensor.equipment_id == equipment_id).with_for_update(read=True)).scalar_one_or_none()
            if sensor is None:
                raise CallerForbidden()
            # Short, bounded SHARE lock also prevents phantom reference inserts.
            # Compare against P101's completed READ ONLY snapshot before inserting.
            db.execute(text('SELECT public.r102_lock_sources(:company, :equipment, :sensor, :target)'),
                dict(company=company_id, equipment=equipment_id, sensor=request.analysis.sensor_id,
                     target=request.analysis.target_measurement_id))
            verify_sources(db, evidence, request)
            now = self.runtime.clock()
            caller = self.runtime._caller(db, reference, now)
            values = prepare_record(outcome, request, scope, caller.identity.user_id, now)
            # Keep the complete P101 witness, including original observations and
            # availability limits, even if industrial rows change in the future.
            values['snapshot']['recommendation']['evidence']['p101_details'] = evidence.details
            statement = insert(R102Record).values(**values).on_conflict_do_nothing(
                constraint='uq_r102_business').returning(R102Record.id)
            new_id = db.execute(statement).scalar_one_or_none()
            row = db.scalar(select(R102Record).where(R102Record.company_id == company_id,
                R102Record.equipment_id == equipment_id, R102Record.deduplication_key == values['deduplication_key']))
            if row is None:
                raise CallerProviderUnavailable()
            result = RecordResult(created=new_id is not None, record=display_record(db, row))
            db.commit()  # Existing runtime rechecks caller/grants at this boundary.
            return result

    def read(self, *, reference, equipment_id, company_id, record_id=None, page=1, page_size=20):
        with self.runtime.authorized_equipment(reference=reference, equipment_id=equipment_id,
                permissions=READ) as (db, scope):
            if scope.company_id != company_id:
                raise CallerForbidden()
            filters = (R102Record.company_id == company_id, R102Record.equipment_id == equipment_id)
            if record_id is not None:
                row = db.scalar(select(R102Record).where(*filters, R102Record.id == record_id))
                if row is None:
                    raise LookupError()
                return display_record(db, row)
            total = db.scalar(select(func.count()).select_from(R102Record).where(*filters)) or 0
            rows = db.scalars(select(R102Record).where(*filters).order_by(R102Record.id.desc())
                .offset((page-1)*page_size).limit(page_size)).all()
            labels = member_labels(db,company_id,{row.author_user_id for row in rows})
            return dict(items=[display_record(db, row, labels=labels) for row in rows], total=total,
                page=page, page_size=page_size, pages=(total+page_size-1)//page_size)

def display_record(db, row, *, labels=None):
    if labels is None:
        labels=member_labels(db,row.company_id,{row.author_user_id})
    return RecordRead.model_validate(row).model_copy(update={'author_label':labels.get(row.author_user_id)})
