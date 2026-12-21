"""EM-01 bounded, company-scoped SQL projections; no writes or inference runs."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from math import isfinite
from fastapi import HTTPException
from sqlalchemy import select, func, case, and_, or_, literal, union_all

from app.core.authorization import Permission
from app.models.equipment import Equipment as E
from app.models.site import Site
from app.models.sensor import Sensor as S
from app.models.measurement import Measurement as M
from app.models.prediction_record import PredictionRecord as P
from app.models.r102_record import R102Record as R
from app.models.r102_tracking import R102Tracking as T
from app.models.r102_intervention import R102MaintenanceLink as L
from app.models.maintenance_record import MaintenanceRecord as W
from app.schemas.equipment_monitoring import MonitoringPage, MonitoringDetail

READ = (Permission.ASSETS_READ, Permission.MEASUREMENTS_READ, Permission.PREDICTIONS_READ)
STATES = ('ANOMALY', 'NO_ANOMALY', 'INSUFFICIENT_DATA', 'ACTION_REQUIRED')
P101_VERSIONS = ('p101-dev-stat-v1', 'p101-stat-v1')
WITNESSES_PER_SENSOR = 20


def utc(value):
    # SQLite test values lose offsets; PostgreSQL timestamp columns are UTC-aware.
    return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value


def measurement_rows(equipment_ids, *, cutoff=None):
    statement = select(M.id, M.sensor_id, S.equipment_id, S.name.label('sensor_name'), S.unit,
        M.timestamp, M.value, M.quality,
        func.row_number().over(partition_by=M.sensor_id,
            order_by=(M.timestamp.desc(), M.id.desc())).label('position')).join(S, M.sensor_id == S.id
        ).where(S.equipment_id.in_(equipment_ids))
    return (statement.where(M.timestamp <= cutoff) if cutoff is not None else statement).subquery()


def analysis_rows(company, equipment_ids, *, cutoff=None):
    """Only verified P101 model contracts and persisted COMPUTED R102 witnesses.

    Order by observation time first: recording an old target later must not
    supersede a newer target. Keep synthetic provenance visible in detail.
    """
    predictions = select(literal('P101').label('source'), P.id, P.equipment_id,
        P.sensor_id, P.measurement_id, M.timestamp.label('measured_at'),
        P.predicted_at.label('analyzed_at'), P.is_alert).join(S, and_(S.id == P.sensor_id,
        S.equipment_id == P.equipment_id)).join(M, and_(M.id == P.measurement_id, M.sensor_id == S.id)
        ).where(P.equipment_id.in_(equipment_ids), P.prediction_type == 'anomaly',
            P.model_name == 'statistical_deviation',
            P.model_version.in_(P101_VERSIONS), P.is_alert.is_not(None))
    snapshots = select(literal('R102').label('source'), R.id, R.equipment_id,
        R.sensor_id, R.target_measurement_id.label('measurement_id'), M.timestamp.label('measured_at'),
        R.recorded_at.label('analyzed_at'), R.snapshot['is_alert'].as_boolean().label('is_alert')
        ).join(S, and_(S.id == R.sensor_id, S.equipment_id == R.equipment_id)
        ).join(M, and_(M.id == R.target_measurement_id, M.sensor_id == S.id)
        ).where(R.company_id == company, R.equipment_id.in_(equipment_ids),
            R.snapshot['status'].as_string() == 'COMPUTED',
            R.snapshot['is_alert'].as_boolean().is_not(None))
    if cutoff is not None:
        predictions = predictions.add_columns(
            P.created_at.label('recorded_at'), P.model_version.label('protocol_version'),
            P.details.label('payload'), literal(None).label('source_synthetic'), M.quality, M.value,
        ).where(M.timestamp <= P.predicted_at, P.predicted_at <= P.created_at, P.created_at <= cutoff)
        protocol = R.snapshot['protocol_version'].as_string()
        snapshots = snapshots.add_columns(
            R.recorded_at, protocol.label('protocol_version'), R.snapshot, R.synthetic, M.quality, M.value,
        ).where(protocol.in_(P101_VERSIONS), M.timestamp <= R.recorded_at, R.recorded_at <= cutoff)
    evidence = union_all(predictions, snapshots).subquery()
    if cutoff is not None:
        return evidence
    return select(*evidence.c, func.row_number().over(partition_by=evidence.c.sensor_id,
        order_by=(evidence.c.measured_at.desc(), evidence.c.analyzed_at.desc(),
            evidence.c.source.desc(), evidence.c.id.desc())).label('position')).subquery()


def open_maintenance_actions(equipment_id):
    return select(W.id, W.title).where(W.equipment_id == equipment_id, W.status.in_(('planned', 'in_progress')))


def open_recommendation_actions(company, equipment_id):
    return select(R.id).join(T, and_(T.recommendation_id == R.id,
        T.company_id == company, T.equipment_id == equipment_id)).outerjoin(L,
        and_(L.recommendation_id == R.id, L.company_id == company, L.equipment_id == equipment_id)
        ).outerjoin(W, and_(W.id == L.maintenance_id, W.equipment_id == equipment_id)
        ).where(R.company_id == company, R.equipment_id == equipment_id, T.status == 'ACTION_REQUIRED',
            or_(W.id.is_(None), W.status != 'completed'))


def action_required(company):
    return or_(open_maintenance_actions(E.id).correlate(E).exists(),
               open_recommendation_actions(company, E.id).correlate(E).exists())


def projection(company):
    ids = select(E.id).join(Site, E.site_id == Site.id).where(Site.company_id == company)
    readings = measurement_rows(ids)
    analyses = analysis_rows(company, ids)
    latest_readings = select(*readings.c).where(readings.c.position == 1).subquery()
    latest_analyses = select(*analyses.c).where(analyses.c.position == 1).subquery()
    coverage = select(S.equipment_id, func.count(S.id).label('sensor_count'),
        func.count(latest_analyses.c.id).label('analyzed_sensor_count'),
        func.sum(case((latest_analyses.c.is_alert.is_(True), 1), else_=0)).label('anomaly_count'),
        func.sum(case((latest_analyses.c.measurement_id == latest_readings.c.id, 1), else_=0)).label('current_count'),
        func.max(latest_analyses.c.analyzed_at).label('last_analyzed_at')
        ).outerjoin(latest_readings, latest_readings.c.sensor_id == S.id
        ).outerjoin(latest_analyses, latest_analyses.c.sensor_id == S.id
        ).where(S.equipment_id.in_(ids)).group_by(S.equipment_id).subquery()
    last = select(*latest_readings.c, func.row_number().over(partition_by=latest_readings.c.equipment_id,
        order_by=(latest_readings.c.timestamp.desc(), latest_readings.c.id.desc())).label('equipment_position')).subquery()
    count = func.coalesce(coverage.c.sensor_count, 0)
    state = case((coverage.c.anomaly_count > 0, 'ANOMALY'),
        (and_(count > 0, coverage.c.current_count == count), 'NO_ANOMALY'), else_='INSUFFICIENT_DATA')
    return select(E.id, E.name, E.code, E.site_id, Site.name.label('site_name'),
        count.label('sensor_count'), func.coalesce(coverage.c.analyzed_sensor_count, 0).label('analyzed_sensor_count'),
        func.coalesce(coverage.c.anomaly_count, 0).label('anomaly_count'),
        action_required(company).label('action_required'), state.label('analysis_state'),
        last.c.id.label('last_measurement_id'), last.c.sensor_name.label('last_sensor_name'),
        last.c.value.label('last_value'), last.c.unit.label('last_unit'),
        last.c.timestamp.label('last_measured_at'), coverage.c.last_analyzed_at
        ).join(Site, E.site_id == Site.id).outerjoin(coverage, coverage.c.equipment_id == E.id
        ).outerjoin(last, and_(last.c.equipment_id == E.id, last.c.equipment_position == 1)
        ).where(Site.company_id == company).subquery()


def equipment_value(row):
    value = dict(row)
    for key in ('last_measured_at', 'last_analyzed_at'):
        value[key] = utc(value[key])
    return value


def read_monitoring(db, company, query, equipment_id=None):
    # Imported lazily to keep the business router's shared validation canonical.
    from app.api.routes.professional_business import positive
    from app.core.caller_session import CallerForbidden
    allowed = {'company_id', 'page', 'page_size', 'search', 'site_id', 'signal'}
    if set(query) - allowed or ('company_id' in query and positive(query['company_id']) != company):
        raise CallerForbidden()
    if equipment_id is not None and set(query) - {'company_id'}:
        raise HTTPException(422, 'Detail does not accept list filters')
    page, size = positive(query.get('page', '1')), positive(query.get('page_size', '20'))
    if size > 100:
        raise HTTPException(422, 'Page size exceeds 100')
    signal = query.get('signal')
    if signal is not None and signal not in STATES:
        raise HTTPException(422, 'Invalid monitoring signal')
    search = query.get('search')
    if search is not None and not 1 <= len(search.strip()) <= 100:
        raise HTTPException(422, 'Invalid search')
    site_id = positive(query['site_id']) if 'site_id' in query else None
    if site_id is not None and db.scalar(select(Site.id).where(Site.id == site_id, Site.company_id == company)) is None:
        raise CallerForbidden()
    p = projection(company)
    if equipment_id is not None:
        row = db.execute(select(p).where(p.c.id == equipment_id)).mappings().one_or_none()
        if row is None:
            raise HTTPException(404, 'Resource unavailable in the active company')
        return read_detail(db, company, equipment_value(row))
    filters = []
    if site_id is not None:
        filters.append(p.c.site_id == site_id)
    if search is not None:
        escaped = search.strip().replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        filters.append(or_(*(col.ilike('%' + escaped + '%', escape='\\') for col in (p.c.name, p.c.code, p.c.site_name))))
    # KPIs cover the search/site scope, before the signal filter and pagination.
    kpis = db.execute(select(func.count().label('total'),
        func.coalesce(func.sum(case((p.c.analysis_state == 'ANOMALY', 1), else_=0)), 0).label('anomaly'),
        func.coalesce(func.sum(case((p.c.action_required, 1), else_=0)), 0).label('action_required'),
        func.coalesce(func.sum(case((p.c.analysis_state == 'INSUFFICIENT_DATA', 1), else_=0)), 0).label('insufficient_data')
        ).select_from(p).where(*filters)).mappings().one()
    if signal:
        filters.append(p.c.action_required if signal == 'ACTION_REQUIRED' else p.c.analysis_state == signal)
    total = db.scalar(select(func.count()).select_from(p).where(*filters))
    rows = db.execute(select(p).where(*filters).order_by(p.c.name, p.c.id).offset((page-1)*size).limit(size)).mappings().all()
    sites = db.execute(select(Site.id, Site.name).where(Site.company_id == company).order_by(Site.name, Site.id)).mappings().all()
    return MonitoringPage(company_id=company, items=[equipment_value(row) for row in rows],
        kpis=dict(kpis), sites=[dict(row) for row in sites], total=total, page=page, page_size=size, pages=(total+size-1)//size)


def read_detail(db, company, equipment):
    evaluated_at = datetime.now(timezone.utc)
    eid = equipment['id']
    ids = select(E.id).join(Site, E.site_id == Site.id).where(E.id == eid, Site.company_id == company)
    readings = measurement_rows(ids)
    history = db.execute(select(readings).where(readings.c.position <= 100)
        .order_by(readings.c.sensor_id, readings.c.timestamp.desc(), readings.c.id.desc())).mappings().all()
    grouped = {}
    for row in history:
        grouped.setdefault(row['sensor_id'], []).append(dict(id=row['id'], timestamp=utc(row['timestamp']),
            value=row['value'], quality=row['quality']))
    sensor_rows = db.scalars(select(S).where(S.equipment_id.in_(ids)).order_by(S.id)).all()
    sensors = [dict(id=s.id, name=s.name, code=s.code, unit=s.unit, status=s.status, readings=grouped.get(s.id, []))
        for s in sensor_rows]
    a = analysis_rows(company, ids)
    analysis_total = db.scalar(select(func.count()).select_from(a))
    rows = db.execute(select(a).order_by(a.c.measured_at.desc(), a.c.analyzed_at.desc(), a.c.id.desc()).limit(20)).mappings().all()
    # Fetch payloads in batches, never one query per analysis.
    prediction_ids = [r['id'] for r in rows if r['source'] == 'P101']
    record_ids = [r['id'] for r in rows if r['source'] == 'R102']
    payloads = {('P101', r.id): r.details or {} for r in db.execute(select(P.id, P.details)
        .where(P.id.in_(prediction_ids), P.equipment_id.in_(ids))).all()} if prediction_ids else {}
    if record_ids:
        payloads.update({('R102', r.id): r.snapshot for r in db.execute(select(R.id, R.snapshot)
            .where(R.id.in_(record_ids), R.company_id == company, R.equipment_id.in_(ids))).all()})
    analyses = []
    for row in rows:
        d = payloads[(row['source'], row['id'])]
        recommendation = d.get('recommendation') or {}
        provenance = d.get('provenance') or recommendation.get('provenance') or {}
        synthetic = d.get('synthetic', provenance.get('synthetic'))
        analyses.append(dict(source=row['source'], id=row['id'], sensor_id=row['sensor_id'],
            measurement_id=row['measurement_id'], measured_at=utc(row['measured_at']), analyzed_at=utc(row['analyzed_at']),
            is_alert=row['is_alert'], synthetic=synthetic if isinstance(synthetic, bool) else None,
            explanation=recommendation.get('explanation') or d.get('reason'), statistics=d.get('statistics') or {}))
    rec_filter = (R.company_id == company, R.equipment_id.in_(ids))
    recommendation_total = db.scalar(select(func.count()).select_from(R).where(*rec_filter))
    recs = db.execute(select(R, T.status, L.maintenance_id).outerjoin(T, and_(T.recommendation_id == R.id,
        T.company_id == company, T.equipment_id == eid)).outerjoin(L, and_(L.recommendation_id == R.id,
        L.company_id == company, L.equipment_id == eid)).where(*rec_filter).order_by(R.id.desc()).limit(20)).all()
    recommendations = [dict(id=r.id, sensor_id=r.sensor_id, target_measurement_id=r.target_measurement_id,
        recorded_at=utc(r.recorded_at), title=(r.snapshot.get('recommendation') or {}).get('title', r.rule_id),
        explanation=(r.snapshot.get('recommendation') or {}).get('explanation', ''), status=status or 'PENDING',
        synthetic=r.synthetic, maintenance_id=mid) for r, status, mid in recs]
    work = select(W).where(W.equipment_id.in_(ids))
    intervention_total = db.scalar(select(func.count()).select_from(work.subquery()))
    interventions = [dict(id=w.id, title=w.title, status=w.status, priority=w.priority)
        for w in db.scalars(work.order_by(W.created_at.desc(), W.id.desc()).limit(20)).all()]
    return MonitoringDetail(company_id=company, equipment=equipment, sensors=sensors, analyses=analyses,
        recommendations=recommendations, interventions=interventions, analysis_total=analysis_total,
        recommendation_total=recommendation_total, intervention_total=intervention_total,
        observable_condition=dict(evaluated_at=evaluated_at, witnesses_per_sensor_limit=WITNESSES_PER_SENSOR,
            **observable_observations(db, company, ids, sensor_rows, evaluated_at),
            maintenance_context=dict(action_required=equipment['action_required'],
                recommendation_total=recommendation_total, intervention_total=intervention_total)))


def ranked_observable_witnesses(company, ids, cutoff):
    evidence = analysis_rows(company, ids, cutoff=cutoff)
    observation = (evidence.c.sensor_id, evidence.c.measurement_id)
    return select(*evidence.c,
        func.dense_rank().over(partition_by=evidence.c.sensor_id,
            order_by=(evidence.c.measured_at.desc(), evidence.c.measurement_id.desc())).label('target_rank'),
        func.row_number().over(partition_by=observation,
            order_by=(evidence.c.recorded_at.desc(), evidence.c.source, evidence.c.id.desc())).label('witness_rank'),
        func.count().over(partition_by=evidence.c.sensor_id).label('sensor_total'),
        func.count().over(partition_by=observation).label('target_total'),
        func.sum(case((evidence.c.is_alert.is_(True), 1), else_=0)).over(
            partition_by=observation).label('alert_total'),
    ).subquery()


def latest_witness_rows(db, company, ids, cutoff):
    ranked = ranked_observable_witnesses(company, ids, cutoff)
    return db.execute(select(ranked).where(ranked.c.target_rank == 1,
        ranked.c.witness_rank <= WITNESSES_PER_SENSOR).order_by(
        ranked.c.sensor_id, ranked.c.witness_rank)).mappings()


def observable_measurement(row, identifier, timestamp, cutoff):
    measured_at = utc(timestamp)
    return dict(id=identifier, measured_at=measured_at,
        age_seconds=(cutoff - measured_at).total_seconds(), quality=row['quality'],
        finite_value=isfinite(row['value']))


def observable_witness(row, cutoff, historical, contradictory, sensor_reasons):
    payload = row['payload'] if isinstance(row['payload'], dict) else {}
    recommendation = payload.get('recommendation')
    provenance = payload.get('provenance')
    declarations = [row['source_synthetic'], payload.get('synthetic')]
    if isinstance(recommendation, dict):
        nested = recommendation.get('provenance')
        if isinstance(nested, dict):
            declarations.append(nested.get('synthetic'))
    if isinstance(provenance, dict):
        declarations.append(provenance.get('synthetic'))
    reasons = ['FRESHNESS_NOT_QUALIFIED', 'HISTORICAL_AVAILABILITY_NOT_ATTESTED', *sensor_reasons]
    if any(value is True for value in declarations):
        source = 'SYNTHETIC'
        reasons.append('SYNTHETIC_SOURCE')
    elif any(value is False for value in declarations) and all(
            value is None or value is False for value in declarations):
        source = 'DECLARED_NON_SYNTHETIC'
        reasons.append('PHYSICAL_PROVENANCE_NOT_QUALIFIED')
    else:
        source = 'UNDETERMINED'
        reasons.append('INDETERMINATE_PROVENANCE')
    if historical:
        reasons.append('HISTORICAL_TARGET')
    if contradictory:
        reasons.append('CONTRADICTORY_WITNESSES')
    recorded_at = utc(row['recorded_at'])
    return dict(source=row['source'], id=row['id'], protocol_version=row['protocol_version'],
        predicted_at=utc(row['analyzed_at']) if row['source'] == 'P101' else None, recorded_at=recorded_at,
        recording_age_seconds=(cutoff - recorded_at).total_seconds(), is_alert=row['is_alert'],
        provenance=source, operational_exclusions=reasons)


def observable_observations(db, company, ids, sensors, cutoff):
    readings = measurement_rows(ids, cutoff=cutoff)
    latest = {row['sensor_id']: observable_measurement(row, row['id'], row['timestamp'], cutoff)
        for row in db.execute(select(readings).where(readings.c.position == 1)).mappings()}
    witnesses = defaultdict(list)
    for row in latest_witness_rows(db, company, ids, cutoff):
        witnesses[row['sensor_id']].append(row)
    sensor_conditions = []
    for sensor in sensors:
        measurement = latest.get(sensor.id)
        rows = witnesses.get(sensor.id, ())
        first = rows[0] if rows else None
        analyzed = observable_measurement(first, first['measurement_id'], first['measured_at'], cutoff) if first else None
        supported = sensor.sensor_type == 'temperature' and sensor.unit == '°C'
        sensor_reasons = [] if supported else ['UNSUPPORTED_SENSOR']
        if analyzed and (analyzed['quality'] != 'good' or not analyzed['finite_value']):
            sensor_reasons.append('UNUSABLE_TARGET')
        current = analyzed is not None and measurement is not None and analyzed['id'] == measurement['id']
        historical = analyzed is not None and not current
        contradictory = bool(first and 0 < first['alert_total'] < first['target_total'])
        if current:
            availability = 'LATEST_MEASUREMENT_ANALYZED'
        elif historical:
            availability = 'HISTORICAL_ONLY'
        else:
            availability = 'NO_ADMISSIBLE_WITNESS' if measurement else 'NO_MEASUREMENT'
        reasons = list(sensor_reasons)
        if not current:
            reasons.append(availability)
        if contradictory:
            reasons.append('CONTRADICTORY_WITNESSES')
        condition = 'INDETERMINATE'
        if not reasons:
            condition = 'STATISTICAL_DEVIATION' if first['alert_total'] else 'NO_DEVIATION_OBSERVED'
        sensor_conditions.append(dict(sensor_id=sensor.id, unit=sensor.unit, supported=supported,
            latest_measurement=measurement, latest_analyzed_measurement=analyzed, condition=condition,
            reasons=reasons, evidence=dict(availability=availability, contradictory=contradictory,
                witness_total=first['target_total'] if first else 0,
                alert_witness_total=first['alert_total'] if first else 0,
                older_witness_total=first['sensor_total'] - first['target_total'] if first else 0,
                witnesses=[observable_witness(row, cutoff, historical, contradictory, sensor_reasons) for row in rows])))

    def coverage(count, total):
        return dict(numerator=count, denominator=total, ratio=count / total if total else None)

    return dict(sensors=sensor_conditions, data_coverage=dict(
        supported_sensors=coverage(sum(s['supported'] for s in sensor_conditions), len(sensors)),
        sensors_with_measurement=coverage(len(latest), len(sensors)),
        sensors_with_analysis=coverage(len(witnesses), len(sensors)),
        latest_measurements_analyzed=coverage(sum(
            s['evidence']['availability'] == 'LATEST_MEASUREMENT_ANALYZED' for s in sensor_conditions), len(latest)),
        latest_measurement_quality_counts=dict(Counter(row['quality'] for row in latest.values()))))
