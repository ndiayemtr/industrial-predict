"""R102.5 aggregates P101 evidence; it never implements anomaly detection.

P101 remains the authority for quality, cadence, threshold and provenance.
Collection precedes the append transaction so P101 retains its read-only contract.
Each P101 input snapshot is preserved; this is a retrospective observation, not
a causal claim or a single database snapshot spanning all targets.
"""
from datetime import datetime, timedelta
import hashlib
import json
import math
import statistics

from sqlalchemy import func, select
from app.core.authorization import Permission as P
from app.core.caller_session import CallerForbidden, CallerUnauthenticated, CallerProviderUnavailable
from app.models.maintenance_record import MaintenanceRecord
from app.models.maintenance_execution import MaintenanceExecution
from app.models.maintenance_effectiveness import MaintenanceEffectiveness
from app.models.equipment import Equipment
from app.models.measurement import Measurement
from app.models.sensor import Sensor
from app.p101_dev.contracts import Computed, MODEL_VERSION
from app.schemas.maintenance_effectiveness import EffectivenessRead
from app.schemas.p101_analysis import AnalysisRequest
from app.services.p101_analysis import AnalysisUnavailable
from app.services.r102_history import RecordConflict
from app.services.user_identity import member_labels

RULES_VERSION = 'r102-effectiveness-v1'
READ = (P.ASSETS_READ, P.MEASUREMENTS_READ, P.PREDICTIONS_READ)
WRITE = (*READ, P.MAINTENANCE_WRITE, P.PREDICTIONS_ANALYZE)
TARGET_LIMIT = 100


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()


def identity(record, state):
    if record.status != 'completed':
        raise RecordConflict('MAINTENANCE_NOT_COMPLETED')
    if (record.started_at is None or record.completed_at is None
            or record.started_at.utcoffset() is None or record.completed_at.utcoffset() is None
            or record.started_at > record.completed_at):
        raise RecordConflict('MAINTENANCE_DATES_UNAVAILABLE')
    return dict(maintenance_id=record.id, equipment_id=record.equipment_id,
                started_at=record.started_at.isoformat(), completed_at=record.completed_at.isoformat(),
                execution_version=state.version if state else 0,
                declared_outcome=state.outcome if state else None)


def decide(samples, limitations):
    """Compare alert fractions per sensor, with equal target counts per side.

Complete, comparable coverage is required. A disappearing alert on all initially
affected sensors is effective; a falling fraction on at least one, with no new
or worsening alert on another, is partial. Otherwise it is ineffective.
An initially normal baseline cannot prove an intervention effective.
"""
    if limitations or not samples:
        return 'INSUFFICIENT_DATA', []
    indicators = []
    for sensor in sorted({s['sensor_id'] for s in samples}):
        sides = [[s for s in samples if s['sensor_id'] == sensor and s['period'] == side]
                 for side in ('before', 'after')]
        if not sides[0] or len(sides[0]) != len(sides[1]):
            limitations.append('NON_COMPARABLE_COVERAGE')
            return 'INSUFFICIENT_DATA', []
        before, after = [sum(s['is_alert'] for s in side) / len(side) for side in sides]
        means = []
        for side in sides:
            values = [s['p101_evidence']['target']['value'] for s in side if 'p101_evidence' in s]
            means.append(statistics.mean(values) if len(values) == len(side) else None)
        indicators.append(dict(sensor_id=sensor, before_count=len(sides[0]), after_count=len(sides[1]),
                               before_alert_fraction=before, after_alert_fraction=after,
                               before_value_mean=means[0], after_value_mean=means[1], unit='°C'))
    if not any(i['before_alert_fraction'] > 0 for i in indicators):
        limitations.append('NO_BASELINE_ANOMALY')
        return 'INSUFFICIENT_DATA', indicators
    if all(i['after_alert_fraction'] == 0 for i in indicators):
        return 'EFFECTIVE', indicators
    if (all(i['after_alert_fraction'] <= i['before_alert_fraction'] for i in indicators)
            and any(i['after_alert_fraction'] < i['before_alert_fraction'] for i in indicators)):
        return 'PARTIALLY_EFFECTIVE', indicators
    return 'INEFFECTIVE', indicators


class MaintenanceEffectivenessService:
    def __init__(self, runtime):
        self.runtime = runtime

    @staticmethod
    def view(row, labels):
        if row.evidence_sha256 != digest(row.evidence):
            raise CallerProviderUnavailable()
        return EffectivenessRead(**{key: getattr(row, key) for key in EffectivenessRead.model_fields if key != 'actor_label'},
                                 actor_label=labels.get(row.actor_user_id))

    def execute(self, *, reference, company_id, maintenance_id, command=None, evaluation_id=None, page=1):
        try:
            if command is None:
                with self.runtime.authorized_maintenance(reference=reference, company_id=company_id,
                        maintenance_id=maintenance_id, permissions=READ) as (db, scope):
                    statement = select(MaintenanceEffectiveness).where(
                        MaintenanceEffectiveness.maintenance_id == maintenance_id,
                        MaintenanceEffectiveness.company_id == company_id,
                        MaintenanceEffectiveness.equipment_id == scope.equipment_id)
                    if evaluation_id is not None:
                        row = db.scalar(statement.where(MaintenanceEffectiveness.id == evaluation_id))
                        if row is None:
                            raise LookupError()
                        return self.view(row, member_labels(db, company_id, {row.actor_user_id}))
                    rows = db.scalars(statement.order_by(MaintenanceEffectiveness.sequence.desc())
                                      .offset((page - 1) * 20).limit(21)).all()
                    labels = member_labels(db, company_id, {row.actor_user_id for row in rows[:20]})
                    return dict(items=[self.view(row, labels) for row in rows[:20]], page=page, has_more=len(rows) > 20)
            baseline, evidence = self.collect(reference, company_id, maintenance_id, command)
            with self.runtime.authorized_maintenance(reference=reference, company_id=company_id,
                    maintenance_id=maintenance_id, permissions=WRITE, write=True) as (db, scope):
                record = db.scalar(select(MaintenanceRecord).where(MaintenanceRecord.id == maintenance_id,
                    MaintenanceRecord.equipment_id == scope.equipment_id).with_for_update())
                state = db.scalar(select(MaintenanceExecution).where(MaintenanceExecution.maintenance_id == maintenance_id))
                if record is None:
                    raise LookupError()
                if identity(record, state) != baseline:
                    raise RecordConflict('MAINTENANCE_CHANGED_DURING_EVALUATION')
                version = db.scalar(select(func.coalesce(func.max(MaintenanceEffectiveness.sequence), 0)).where(
                    MaintenanceEffectiveness.maintenance_id == maintenance_id)) + 1
                actor = self.runtime._caller(db, reference, self.runtime.clock()).identity.user_id
                row = MaintenanceEffectiveness(maintenance_id=maintenance_id, company_id=company_id,
                    equipment_id=scope.equipment_id, sequence=version, actor_user_id=actor,
                    evaluated_at=self.runtime.clock(), rules_version=RULES_VERSION,
                    outcome=evidence['outcome'], evidence=evidence, evidence_sha256=digest(evidence))
                db.add(row)
                db.flush()
                result = self.view(row, member_labels(db, company_id, {actor}))
                db.commit()  # Runtime rechecks fresh identity and every required grant.
                return result
        except (CallerForbidden, CallerUnauthenticated, RecordConflict, LookupError):
            raise
        except Exception as error:
            if getattr(getattr(error, 'orig', None), 'sqlstate', None) in ('23505', '40001', '40P01', '55P03'):
                raise RecordConflict('MAINTENANCE_CONCURRENT_EVALUATION') from None
            raise CallerProviderUnavailable() from None

    def collect(self, reference, company, mid, command):
        now = self.runtime.clock()
        with self.runtime.authorized_maintenance(reference=reference, company_id=company,
                maintenance_id=mid, permissions=WRITE) as (db, scope):
            record = db.scalar(select(MaintenanceRecord).where(MaintenanceRecord.id == mid,
                               MaintenanceRecord.equipment_id == scope.equipment_id))
            if record is None:
                raise LookupError()
            state = db.scalar(select(MaintenanceExecution).where(MaintenanceExecution.maintenance_id == mid))
            baseline = identity(record, state)
            if command.expected_version != baseline['execution_version']:
                raise RecordConflict('MAINTENANCE_VERSION_CONFLICT')
            start, end = record.started_at, record.completed_at
            periods = {'before': (start - timedelta(hours=command.before_hours), start),
                       'after': (end, end + timedelta(hours=command.after_hours))}
            site = db.scalar(select(Equipment.site_id).where(Equipment.id == scope.equipment_id))
            sensors = db.scalars(select(Sensor).where(Sensor.equipment_id == scope.equipment_id).order_by(Sensor.id).limit(101)).all()
            limitations = []
            if len(sensors) > 100:
                limitations.append('SENSOR_LIMIT')
            targets = []
            for sensor in sensors[:100]:
                if sensor.sensor_type != 'temperature' or sensor.unit != '°C':
                    limitations.append('UNSUPPORTED_SENSOR:' + str(sensor.id))
                    continue
                for period, (lower, upper) in periods.items():
                    # Execution is excluded, including its completion boundary.
                    predicate = Measurement.timestamp >= lower if period == 'before' else Measurement.timestamp > lower
                    rows = db.scalars(select(Measurement).where(
                        Measurement.sensor_id == sensor.id, predicate, Measurement.timestamp < upper,
                        Measurement.timestamp <= now).order_by(Measurement.timestamp, Measurement.id).limit(TARGET_LIMIT + 1)).all()
                    if not rows:
                        limitations.append('NO_TARGETS:' + str(sensor.id) + ':' + period)
                    if len(rows) > TARGET_LIMIT:
                        limitations.append('TARGET_LIMIT:' + str(sensor.id) + ':' + period)
                    targets.extend((sensor.id, period, row.id, row.timestamp, dict(
                        measurement_id=row.id, sensor_id=sensor.id, timestamp=row.timestamp.isoformat(),
                        value=row.value if math.isfinite(row.value) else str(row.value),
                        quality=row.quality, unit=sensor.unit)) for row in rows[:TARGET_LIMIT])
            if len(targets) > TARGET_LIMIT:
                limitations.append('TOTAL_TARGET_LIMIT')
                targets = []  # Never perform a partial analysis and call it representative.
            if periods['after'][1] > now:
                limitations.append('AFTER_WINDOW_INCOMPLETE')
        evidence = dict(schema_version='r102-effectiveness-evidence-v1', intervention=baseline,
            company_id=company, site_id=site, observed_at=now.isoformat(), p101_version=MODEL_VERSION,
            periods={key: dict(start_at=a.isoformat(), end_at=b.isoformat(), end_exclusive=True,
                               start_inclusive=key == 'before') for key, (a, b) in periods.items()},
            criteria=dict(comparison='per_sensor_alert_fraction', equal_counts_required=True,
                          execution_excluded=True, physical_provenance_required=True),
            limitations=limitations, samples=[], indicators=[],
            interpretation='Observation rétrospective ; disponibilité historique non attestée, causalité non démontrée. Les cibles P101 ont des instantanés distincts.')
        analysis = self.runtime.analysis
        if not targets:
            limitations.append('NO_SUPPORTED_TARGETS')
        if analysis is None:
            limitations.append('P101_PROVENANCE_UNAVAILABLE')
        else:
            for sensor, period, target, timestamp, snapshot in targets:
                sample = dict(sensor_id=sensor, period=period, target_measurement_id=target,
                              timestamp=timestamp.isoformat(), collected_target=snapshot)
                try:
                    response, result = analysis.analyze_with_evidence(reference=reference, equipment_id=baseline['equipment_id'],
                        request=AnalysisRequest(company_id=company, site_id=site, sensor_id=sensor,
                                                target_measurement_id=target, cutoff_utc=now))
                except AnalysisUnavailable:
                    sample['reason'] = 'P101_PROVENANCE_UNAVAILABLE'
                    limitations.append(sample['reason'])
                    evidence['samples'].append(sample)
                    continue
                sample['p101_response'] = response.model_dump(mode='json')
                if type(result) is Computed:
                    sample['p101_evidence'] = result.details
                    sample['p101_evidence_sha256'] = result.details_sha256
                    if response.synthetic or result.provenance.synthetic:
                        limitations.append('SYNTHETIC_SOURCE')
                    if (result.target.measurement_id != target or datetime.fromisoformat(result.target.timestamp) != timestamp
                            or result.target.value != snapshot['value'] or result.target.quality != snapshot['quality']
                            or result.asset.company_id != company or result.asset.equipment_id != baseline['equipment_id']
                            or result.asset.site_id != site or result.asset.sensor_id != sensor):
                        limitations.append('P101_TARGET_CHANGED')
                    if any(start <= datetime.fromisoformat(r.timestamp) <= end for r in result.references):
                        limitations.append('REFERENCE_DURING_EXECUTION')
                    sample['is_alert'] = result.is_alert
                else:
                    sample['reason'] = result.code.value
                    limitations.append('P101:' + sample['reason'])
                evidence['samples'].append(sample)
        if analysis is None:
            evidence['samples'] = [dict(sensor_id=sensor, period=period, target_measurement_id=target,
                timestamp=timestamp.isoformat(), collected_target=snapshot, reason='P101_PROVENANCE_UNAVAILABLE')
                for sensor, period, target, timestamp, snapshot in targets]
        evidence['outcome'], evidence['indicators'] = decide(evidence['samples'], limitations)
        evidence['limitations'] = sorted(set(limitations))
        return baseline, evidence
