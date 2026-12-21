"""Read-only PI-01 projections over the existing company-scoped observations."""
from datetime import datetime, timezone
from sys import float_info

from fastapi import HTTPException
from sqlalchemy import and_, case, func, select

from app.core.caller_session import CallerForbidden
from app.schemas.predictive_insights import Capabilities, InsightDetail, InsightPage
from app.services import equipment_monitoring as em

CAPABILITIES = Capabilities(
    failure_risk={'status': 'NOT_QUALIFIED', 'reason': 'PI_ML_06_OPERATIONAL_NO_GO'},
    health_score={'status': 'DESCRIPTIVE_ONLY', 'reason': 'PI_ML_07_OBSERVABLE_CONDITION_ONLY'},
    rul={'status': 'NOT_QUALIFIED', 'reason': 'PI_ML_08_PREDICTIVE_AND_OPERATIONAL_NO_GO'},
)
ACTION_LIMIT = 20


def projection(company, scoped, cutoff):
    """Aggregate the same latest targets and all witness votes used by EM-01."""
    ids = select(scoped.c.id)
    readings = em.measurement_rows(ids, cutoff=cutoff)
    latest = select(readings).where(readings.c.position == 1).subquery()
    ranked = em.ranked_observable_witnesses(company, ids, cutoff)
    analyzed = select(ranked).where(ranked.c.target_rank == 1, ranked.c.witness_rank == 1).subquery()
    sensor = em.S
    current = analyzed.c.measurement_id == latest.c.id
    usable = and_(current, sensor.sensor_type == 'temperature', sensor.unit == '°C',
                  analyzed.c.quality == 'good', analyzed.c.value.between(-float_info.max, float_info.max))
    counts = select(
        sensor.equipment_id, func.count(sensor.id).label('sensors_total'),
        func.count(latest.c.id).label('sensors_with_measurement'),
        func.sum(case((current, 1), else_=0)).label('sensors_currently_analyzed'),
        func.sum(case((and_(usable, analyzed.c.alert_total == analyzed.c.target_total), 1), else_=0)).label('deviations'),
        func.sum(case((and_(usable, analyzed.c.alert_total == 0), 1), else_=0)).label('no_deviation'),
    ).select_from(sensor).outerjoin(latest, latest.c.sensor_id == sensor.id).outerjoin(
        analyzed, analyzed.c.sensor_id == sensor.id).where(sensor.equipment_id.in_(ids)
        ).group_by(sensor.equipment_id).subquery()
    total = func.coalesce(counts.c.sensors_total, 0)
    current_total = func.coalesce(counts.c.sensors_currently_analyzed, 0)
    return select(
        scoped, em.action_required(company).label('action_required'),
        total.label('sensors_total'), func.coalesce(counts.c.sensors_with_measurement, 0).label('sensors_with_measurement'),
        current_total.label('sensors_currently_analyzed'),
        ((total == 0) | (current_total < total)).label('coverage_gap'),
        case((counts.c.deviations > 0, 'STATISTICAL_DEVIATION'),
             (and_(total > 0, counts.c.no_deviation == total), 'NO_DEVIATION_OBSERVED'),
             else_='INDETERMINATE').label('condition'),
    ).select_from(scoped.join(em.E, em.E.id == scoped.c.id).outerjoin(counts, counts.c.equipment_id == scoped.c.id)).subquery()


def read(db, company, query, equipment_id=None):
    from app.api.routes.professional_business import positive, scoped as business_scope

    allowed = {'company_id'} if equipment_id is not None else {'company_id', 'site_id', 'equipment_id', 'page', 'page_size'}
    if set(query) - allowed or ('company_id' in query and positive(query['company_id']) != company):
        raise CallerForbidden()
    if equipment_id is not None:
        return detail(db, company, equipment_id)
    page, size = positive(query.get('page', '1')), positive(query.get('page_size', '20'))
    if size > 100:
        raise HTTPException(422, 'Page size exceeds 100')
    e, site = em.E, em.Site
    cutoff = datetime.now(timezone.utc)
    assets = select(e.id, e.name, e.code, e.site_id, site.name.label('site_name')
        ).join(site, site.id == e.site_id).where(site.company_id == company)
    for field, model, resource in (('site_id', site, 'sites'), ('equipment_id', e, 'equipments')):
        if field in query:
            identifier = positive(query[field])
            if db.scalar(business_scope(resource, company).with_only_columns(model.id).where(model.id == identifier)) is None:
                raise CallerForbidden()
            assets = assets.where(getattr(e, 'id' if field == 'equipment_id' else field) == identifier)
    p = projection(company, assets.cte('pi_scope'), cutoff)
    indicators = db.execute(select(
        func.count().label('total'),
        func.count().filter(p.c.action_required).label('action_required'),
        func.count().filter(p.c.condition == 'STATISTICAL_DEVIATION').label('statistical_deviation'),
        func.count().filter(p.c.coverage_gap).label('coverage_gap'),
    ).select_from(p)).mappings().one()
    order = case((p.c.action_required, 0), (p.c.condition == 'STATISTICAL_DEVIATION', 1), else_=2)
    items = db.execute(select(p).order_by(order, p.c.name, p.c.id).offset((page - 1) * size).limit(size)).mappings().all()
    sites = db.execute(select(site.id, site.name).where(site.company_id == company).order_by(site.name, site.id)).mappings().all()
    return InsightPage(company_id=company, evaluated_at=cutoff, capabilities=CAPABILITIES,
        indicators=indicators, items=items, sites=sites, page=page, page_size=size,
        pages=(indicators['total'] + size - 1) // size)


def detail(db, company, equipment_id):
    monitoring = em.read_monitoring(db, company, {}, equipment_id)
    observed = monitoring.observable_condition
    sensors = observed.sensors
    coverage = observed.data_coverage
    states = {sensor.condition for sensor in sensors}
    if 'STATISTICAL_DEVIATION' in states:
        condition = 'STATISTICAL_DEVIATION'
    elif states == {'NO_DEVIATION_OBSERVED'}:
        condition = 'NO_DEVIATION_OBSERVED'
    else:
        condition = 'INDETERMINATE'
    current = coverage.latest_measurements_analyzed.numerator
    observations = []
    for sensor in sensors:
        measured = sensor.latest_analyzed_measurement
        if measured is None:
            continue
        # AL-01 identifies an alert by observation, regardless of witness multiplicity or acknowledgement.
        observations.append(dict(measurement_id=measured.id, sensor_id=sensor.sensor_id,
            alert_id=measured.id if sensor.evidence.alert_witness_total else None))
    maintenance = db.scalars(em.open_maintenance_actions(equipment_id).order_by(em.W.id.desc()).limit(ACTION_LIMIT + 1)).all()
    recommendations = db.scalars(em.open_recommendation_actions(company, equipment_id)
        .order_by(em.R.id.desc()).limit(ACTION_LIMIT + 1)).all()
    return InsightDetail(company_id=company, capabilities=CAPABILITIES, observable_condition=observed,
        equipment=monitoring.equipment.model_dump() | dict(condition=condition, sensors_total=len(sensors),
            sensors_with_measurement=coverage.sensors_with_measurement.numerator,
            sensors_currently_analyzed=current, coverage_gap=not sensors or current < len(sensors)),
        observations=observations, recommendations=monitoring.recommendations, interventions=monitoring.interventions,
        actions=dict(maintenance_ids=maintenance[:ACTION_LIMIT], recommendation_ids=recommendations[:ACTION_LIMIT],
            truncated=max(len(maintenance), len(recommendations)) > ACTION_LIMIT))
