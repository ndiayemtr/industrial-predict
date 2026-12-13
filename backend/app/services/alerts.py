"""AL-01 projections of persisted eligible P101 evidence; only ACK is writable."""
from datetime import datetime
from sqlalchemy import select, func, case, and_, or_
from fastapi import HTTPException
from app.core.authorization import Permission
from app.core.caller_session import CallerForbidden
from app.models.alert_acknowledgement import AlertAcknowledgement as Ack
from app.services.equipment_monitoring import E, S, M, P, R, Site, analysis_rows, utc
from app.services.user_identity import member_labels
from app.schemas.alerts import AlertRead, AlertDetail, AlertPage, AlertIndicators

READ = (Permission.ASSETS_READ, Permission.MEASUREMENTS_READ, Permission.PREDICTIONS_READ)
ACKNOWLEDGE = READ + (Permission.MAINTENANCE_WRITE,)


def projection(company):
    ids = select(E.id).join(Site, Site.id == E.site_id).where(Site.company_id == company)
    evidence = analysis_rows(company, ids)
    # Eligibility is the same as EM-01. NEW means unacknowledged, not recent.
    a = select(*evidence.c,
        func.row_number().over(partition_by=evidence.c.measurement_id,
            order_by=(evidence.c.analyzed_at.desc(), evidence.c.source, evidence.c.id.desc())).label('observation_rank'),
        func.count().over(partition_by=evidence.c.measurement_id).label('witness_count'),
        func.min(evidence.c.analyzed_at).over(partition_by=evidence.c.measurement_id).label('detected_at')
        ).where(evidence.c.is_alert.is_(True)).subquery()
    severity = case((a.c.source == 'P101', P.level), else_=R.snapshot['level'].as_string())
    return (select(M.id, Site.company_id, Site.id.label('site_id'), Site.name.label('site_name'),
        E.id.label('equipment_id'), E.name.label('equipment_name'), E.code.label('equipment_code'),
        S.id.label('sensor_id'), S.name.label('sensor_name'), S.unit,
        M.timestamp.label('measured_at'), M.value.label('observed_value'), a.c.detected_at,
        severity.label('severity'), a.c.source.label('source_kind'), a.c.id.label('source_id'), a.c.witness_count,
        case((Ack.measurement_id.is_(None), 'NEW'), else_='ACKNOWLEDGED').label('status'),
        Ack.acknowledged_at, Ack.actor_user_id.label('acknowledged_by')
        ).select_from(a).join(M, M.id == a.c.measurement_id).join(S, S.id == M.sensor_id)
        .join(E, E.id == S.equipment_id).join(Site, Site.id == E.site_id)
        .outerjoin(P, and_(a.c.source == 'P101', P.id == a.c.id))
        .outerjoin(R, and_(a.c.source == 'R102', R.id == a.c.id, R.company_id == company))
        .outerjoin(Ack, and_(Ack.measurement_id == M.id, Ack.company_id == company,
            Ack.sensor_id == S.id, Ack.equipment_id == E.id))
        .where(a.c.observation_rank == 1, Site.company_id == company).subquery())


def validate(db, company, query, p):
    from app.api.routes.professional_business import positive
    if set(query) - {'company_id','site_id','equipment_id','severity','status','start_time','end_time','search','page','page_size','sort'}:
        raise HTTPException(422, 'Unknown alert filter')
    if 'company_id' in query and positive(query['company_id']) != company: raise CallerForbidden()
    filters = []
    for key, model in [('site_id', Site), ('equipment_id', E)]:
        if key not in query: continue
        identifier = positive(query[key])
        scope = select(Site.id).where(Site.id == identifier, Site.company_id == company) if model is Site else select(E.id).join(Site).where(E.id == identifier, Site.company_id == company)
        if db.scalar(scope) is None: raise CallerForbidden()
        filters.append(getattr(p.c, key) == identifier)
    if 'site_id' in query and 'equipment_id' in query and db.scalar(select(E.id).where(E.id == int(query['equipment_id']), E.site_id == int(query['site_id']))) is None:
        raise HTTPException(422, 'Equipment does not belong to site')
    if 'status' in query:
        if query['status'] not in ('NEW','ACKNOWLEDGED'): raise HTTPException(422,'Invalid acknowledgement state')
        filters.append(p.c.status == query['status'])
    if 'severity' in query:
        if not 1 <= len(query['severity']) <= 50: raise HTTPException(422,'Invalid severity')
        filters.append(p.c.severity.is_(None) if query['severity']=='UNAVAILABLE' else p.c.severity == query['severity'])
    dates = {}
    for key in ('start_time','end_time'):
        if key in query:
            try: dates[key] = datetime.fromisoformat(query[key].replace('Z','+00:00'))
            except ValueError: raise HTTPException(422, 'Invalid period') from None
            if dates[key].utcoffset() is None: raise HTTPException(422,'Timezone required')
    if len(dates)==2 and dates['start_time']>=dates['end_time']: raise HTTPException(422,'Invalid period')
    if 'start_time' in dates: filters.append(p.c.detected_at >= dates['start_time'])
    if 'end_time' in dates: filters.append(p.c.detected_at < dates['end_time'])
    if 'search' in query:
        term=query['search'].strip()
        if not 1 <= len(term) <= 100: raise HTTPException(422,'Invalid search')
        term=term.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')
        filters.append(or_(*(col.ilike('%'+term+'%',escape='\\') for col in (p.c.equipment_name,p.c.equipment_code,p.c.site_name,p.c.sensor_name))))
    return filters


def project(db, company, rows):
    labels=member_labels(db,company,{r['acknowledged_by'] for r in rows if r['acknowledged_by']},active_only=False) if any(r['acknowledged_by'] for r in rows) else {}
    return [AlertRead(**(dict(r)|{key:utc(r[key]) for key in ('measured_at','detected_at','acknowledged_at')}),
        acknowledged_by_label=labels.get(r['acknowledged_by'])) for r in rows]


def read(db, company, query, identifier=None, indicators_only=False):
    from app.api.routes.professional_business import positive
    p=projection(company)
    if identifier is not None:
        if set(query)-{'company_id'}: raise HTTPException(422,'Detail does not accept filters')
        validate(db,company,query,p)
        row=db.execute(select(p).where(p.c.id==identifier)).mappings().one_or_none()
        if row is None: raise HTTPException(404,'ALERT_NOT_FOUND')
        value=project(db,company,[row])[0]
        sources=analysis_rows(company,select(E.id).where(E.id==value.equipment_id))
        witnesses=db.execute(select(sources).where(sources.c.measurement_id==identifier,sources.c.is_alert.is_(True))
            .order_by(sources.c.analyzed_at.desc(),sources.c.source,sources.c.id.desc()).limit(100)).mappings().all()
        # Same bounded column reads as EM-01: do not require optional writer-only ORM columns in DEV.
        payloads={('P101',r.id):r.details or {} for r in db.execute(select(P.id,P.details).where(P.id.in_([w['id'] for w in witnesses if w['source']=='P101'])))}
        payloads.update({('R102',r.id):r.snapshot for r in db.execute(select(R.id,R.snapshot).where(R.id.in_([w['id'] for w in witnesses if w['source']=='R102']),R.company_id==company))})
        ack=db.get(Ack,identifier)
        return AlertDetail(**value.model_dump(),witnesses=[dict(source=w['source'],id=w['id'],recorded_at=utc(w['analyzed_at']),evidence=payloads[(w['source'],w['id'])]) for w in witnesses],
            acknowledgement_source=dict(source=ack.source_kind,id=ack.source_id) if ack else None)
    filters=validate(db,company,query,p)
    counts=db.execute(select(func.count().label('total'),
        func.coalesce(func.sum(case((p.c.status=='NEW',1),else_=0)),0).label('new'),
        func.coalesce(func.sum(case((p.c.status=='ACKNOWLEDGED',1),else_=0)),0).label('acknowledged'),
        func.coalesce(func.sum(case((and_(p.c.severity=='critical',p.c.status=='NEW'),1),else_=0)),0).label('critical_new')
        ).select_from(p).where(*filters)).mappings().one()
    counts=dict(counts)
    # Do not relabel 'high' as critical. Null explicitly means no critical source classification is available.
    if not db.scalar(select(func.count()).select_from(p).where(p.c.severity=='critical')): counts['critical_new']=None
    indicators=AlertIndicators(**counts)
    if indicators_only: return indicators
    page,size=positive(query.get('page','1')),positive(query.get('page_size','20'))
    if size>100: raise HTTPException(422,'Page size exceeds 100')
    sort=query.get('sort','detected_desc')
    orders={'detected_desc':(p.c.detected_at.desc(),p.c.id.desc()),'detected_asc':(p.c.detected_at,p.c.id),
        'equipment':(p.c.equipment_name,p.c.id),'new_first':(case((p.c.status=='NEW',0),else_=1),p.c.detected_at.desc(),p.c.id.desc())}
    if sort not in orders: raise HTTPException(422,'Invalid sort')
    rows=db.execute(select(p).where(*filters).order_by(*orders[sort]).offset((page-1)*size).limit(size)).mappings().all()
    sites=[dict(r) for r in db.execute(select(Site.id,Site.name).where(Site.company_id==company).order_by(Site.name)).mappings()]
    equipments=[dict(r) for r in db.execute(select(E.id,E.name,E.site_id).join(Site).where(Site.company_id==company).order_by(E.name)).mappings()]
    severities=list(db.scalars(select(p.c.severity).where(p.c.severity.is_not(None)).distinct().order_by(p.c.severity)))
    return AlertPage(items=project(db,company,rows),indicators=indicators,total=counts['total'],page=page,page_size=size,
        pages=(counts['total']+size-1)//size,sites=sites,equipments=equipments,severities=severities)


def acknowledge(db, company, identifier, actor, now):
    # Serialize by observation without requiring UPDATE privileges on any source.
    # The namespace is an internal lock key, not an industrial threshold.
    if db.bind.dialect.name=='postgresql':
        db.execute(select(func.pg_advisory_xact_lock(0x414C3031, identifier)))
    lock=db.scalar(select(M.id).join(S).join(E).join(Site).where(M.id==identifier,Site.company_id==company))
    if lock is None: raise HTTPException(404,'ALERT_NOT_FOUND')
    detail=read(db,company,{},identifier)
    if detail.status=='NEW':
        from sqlalchemy.dialects.postgresql import insert
        # DO NOTHING also protects first identity/date under concurrent insertion.
        values=dict(measurement_id=identifier,company_id=company,equipment_id=detail.equipment_id,sensor_id=detail.sensor_id,
            actor_user_id=actor,acknowledged_at=now,source_kind=detail.source_kind,source_id=detail.source_id)
        if db.bind.dialect.name=='postgresql': db.execute(insert(Ack).values(**values).on_conflict_do_nothing(index_elements=['measurement_id']))
        else: db.add(Ack(**values));db.flush()  # Isolated SQLite unit fixtures; production uses PostgreSQL.
    return detail
