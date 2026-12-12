"""EM-01 bounded, company-scoped SQL projections; no writes or inference runs."""
from datetime import timezone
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


def utc(value):
    # SQLite test values lose offsets; PostgreSQL timestamp columns are UTC-aware.
    return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value


def measurement_rows(equipment_ids):
    return select(M.id, M.sensor_id, S.equipment_id, S.name.label('sensor_name'), S.unit,
        M.timestamp, M.value, M.quality,
        func.row_number().over(partition_by=M.sensor_id,
            order_by=(M.timestamp.desc(), M.id.desc())).label('position')).join(S, M.sensor_id == S.id
        ).where(S.equipment_id.in_(equipment_ids)).subquery()


def analysis_rows(company, equipment_ids):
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
            P.model_version.in_(('p101-dev-stat-v1', 'p101-stat-v1')), P.is_alert.is_not(None))
    snapshots = select(literal('R102').label('source'), R.id, R.equipment_id,
        R.sensor_id, R.target_measurement_id.label('measurement_id'), M.timestamp.label('measured_at'),
        R.recorded_at.label('analyzed_at'), R.snapshot['is_alert'].as_boolean().label('is_alert')
        ).join(S, and_(S.id == R.sensor_id, S.equipment_id == R.equipment_id)
        ).join(M, and_(M.id == R.target_measurement_id, M.sensor_id == S.id)
        ).where(R.company_id == company, R.equipment_id.in_(equipment_ids),
            R.snapshot['status'].as_string() == 'COMPUTED',
            R.snapshot['is_alert'].as_boolean().is_not(None))
    evidence = union_all(predictions, snapshots).subquery()
    return select(*evidence.c, func.row_number().over(partition_by=evidence.c.sensor_id,
        order_by=(evidence.c.measured_at.desc(), evidence.c.analyzed_at.desc(),
            evidence.c.source.desc(), evidence.c.id.desc())).label('position')).subquery()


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
    open_work = select(W.id).where(W.equipment_id == E.id, W.status.in_(('planned', 'in_progress'))).exists()
    required = select(R.id).join(T, and_(T.recommendation_id == R.id,
        T.company_id == company, T.equipment_id == E.id)).outerjoin(L,
        and_(L.recommendation_id == R.id, L.company_id == company, L.equipment_id == E.id)
        ).outerjoin(W, and_(W.id == L.maintenance_id, W.equipment_id == E.id)
        ).where(R.company_id == company, R.equipment_id == E.id, T.status == 'ACTION_REQUIRED',
            or_(W.id.is_(None), W.status != 'completed')).correlate(E).exists()
    count = func.coalesce(coverage.c.sensor_count, 0)
    state = case((coverage.c.anomaly_count > 0, 'ANOMALY'),
        (and_(count > 0, coverage.c.current_count == count), 'NO_ANOMALY'), else_='INSUFFICIENT_DATA')
    return select(E.id, E.name, E.code, E.site_id, Site.name.label('site_name'),
        count.label('sensor_count'), func.coalesce(coverage.c.analyzed_sensor_count, 0).label('analyzed_sensor_count'),
        func.coalesce(coverage.c.anomaly_count, 0).label('anomaly_count'),
        or_(open_work, required).label('action_required'), state.label('analysis_state'),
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
    eid = equipment['id']
    ids = select(E.id).join(Site, E.site_id == Site.id).where(E.id == eid, Site.company_id == company)
    readings = measurement_rows(ids)
    history = db.execute(select(readings).where(readings.c.position <= 100)
        .order_by(readings.c.sensor_id, readings.c.timestamp.desc(), readings.c.id.desc())).mappings().all()
    grouped = {}
    for row in history:
        grouped.setdefault(row['sensor_id'], []).append(dict(id=row['id'], timestamp=utc(row['timestamp']),
            value=row['value'], quality=row['quality']))
    sensors = [dict(id=s.id, name=s.name, code=s.code, unit=s.unit, status=s.status, readings=grouped.get(s.id, []))
        for s in db.scalars(select(S).where(S.equipment_id.in_(ids)).order_by(S.id)).all()]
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
        recommendation_total=recommendation_total, intervention_total=intervention_total)
