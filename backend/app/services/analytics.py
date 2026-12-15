"""AN-01: scoped, exhaustive aggregations of existing records; no inference or writes."""
from datetime import datetime, timedelta, timezone
import math
import re
from sqlalchemy import select, func, case, and_
from fastapi import HTTPException
from app.core.authorization import Permission as P
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.services.dashboard_service import DashboardService
from app.services import equipment_monitoring as em, alerts
from app.models.maintenance_execution import MaintenanceExecution as X
from app.models.maintenance_effectiveness import MaintenanceEffectiveness as F
from app.services.maintenance_effectiveness import digest, RULES_VERSION
from app.schemas.analytics import AnalyticsRead

READ=(P.COMPANIES_READ,P.ASSETS_READ,P.MEASUREMENTS_READ,P.PREDICTIONS_READ)
OUTCOMES=('EFFECTIVE','PARTIALLY_EFFECTIVE','INEFFECTIVE','INSUFFICIENT_DATA')

def ratio(n,d): return dict(numerator=n,denominator=d,percentage=n/d*100 if d else None)
def mean(values,eligible):
    return dict(value=math.fsum(values)/len(values) if values else None,valid_values=len(values),
        eligible_records=eligible,coverage=ratio(len(values),eligible),unit='seconds')

def exact_ratios(value):
    # Dashboard rounds its legacy percentages. AN-01 exposes unrounded ratios.
    if isinstance(value,dict):
        if set(value)=={'numerator','denominator','percentage'}:return ratio(value['numerator'],value['denominator'])
        return {k:exact_ratios(v) for k,v in value.items()}
    if isinstance(value,list):return [exact_ratios(v) for v in value]
    return value

def parameters(company,query,now):
    from app.api.routes.professional_business import positive
    required={'company_id','start_time','end_time'}
    if not required<=set(query) or set(query)-(required|{'site_id','equipment_id'}): raise HTTPException(422,'INVALID_ANALYTICS_FILTERS')
    if positive(query['company_id'])!=company:raise CallerForbidden()
    try:
        pattern=r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2})'
        if not all(re.fullmatch(pattern,query[k]) for k in ('start_time','end_time')):raise ValueError()
        start,end=[datetime.fromisoformat(query[k].replace('Z','+00:00')) for k in ('start_time','end_time')]
        if any(t.utcoffset() is None for t in (start,end)):raise ValueError()
        start,end=[t.astimezone(timezone.utc) for t in (start,end)]
        if not start<end<=now or end-start>timedelta(days=365):raise ValueError()
    except (ValueError,TypeError,OverflowError):raise HTTPException(422,'UTC_PERIOD_REQUIRED_MAX_365_DAYS') from None
    return start,end,{k:positive(query[k]) for k in ('site_id','equipment_id') if k in query}

def daily(rows,start,end):
    # SQL grouping is not used: offsets are normalized before assigning UTC days,
    # identically on PostgreSQL and the isolated SQLite fixtures.
    counts={}
    for stamp in rows:
        day=em.utc(stamp).astimezone(timezone.utc).date()
        counts[day]=counts.get(day,0)+1
    result=[];day=start.date();last=(end-timedelta(microseconds=1)).date()
    while day<=last:
        result.append(dict(date=day.isoformat(),count=counts.get(day,0)));day+=timedelta(days=1)
    return result

def read(db,company,query,now=None):
    now=now or datetime.now(timezone.utc)
    start,end,parents=parameters(company,query,now)
    from app.api.routes.professional_business import scoped
    for key,resource in [('site_id','sites'),('equipment_id','equipments')]:
        if key in parents:
            model=em.Site if resource=='sites' else em.E
            if db.scalar(scoped(resource,company).where(model.id==parents[key])) is None:raise CallerForbidden()
    if all(k in parents for k in ('site_id','equipment_id')) and db.scalar(select(em.E.id).where(
            em.E.id==parents['equipment_id'],em.E.site_id==parents['site_id'])) is None:raise HTTPException(422,'EQUIPMENT_SITE_MISMATCH')
    # Public service and DTO contract retained. No legacy HTTP/get_db or default engine.
    dashboard=DashboardService(db).get_dashboard(company_id=company,start_time=start,end_time=end,
        include_last_measurements=False,calculated_at=now,**parents)
    d=exact_ratios(dashboard.model_dump())
    calculated=dashboard.period.calculated_at
    ids=select(em.E.id).join(em.Site).where(em.Site.company_id==company)
    if 'site_id' in parents:ids=ids.where(em.E.site_id==parents['site_id'])
    if 'equipment_id' in parents:ids=ids.where(em.E.id==parents['equipment_id'])
    ids=ids.subquery()
    equipment_ids=select(ids.c.id)
    p=em.projection(company)
    current=db.execute(select(func.count().label('total'),
        func.coalesce(func.sum(case((p.c.analysis_state=='ANOMALY',1),else_=0)),0).label('anomaly'),
        func.coalesce(func.sum(case((p.c.action_required,1),else_=0)),0).label('action_required'),
        func.coalesce(func.sum(case((p.c.analysis_state=='INSUFFICIENT_DATA',1),else_=0)),0).label('insufficient_data')
        ).where(p.c.id.in_(equipment_ids))).mappings().one()

    a=alerts.projection(company)
    cohort=select(a).where(a.c.equipment_id.in_(equipment_ids),a.c.detected_at>=start,a.c.detected_at<end).subquery()
    count=db.execute(select(func.count().label('total'),func.coalesce(func.sum(case((cohort.c.status=='ACKNOWLEDGED',1),else_=0)),0).label('ack')).select_from(cohort)).one()
    ackrows=db.execute(select(cohort.c.detected_at,cohort.c.acknowledged_at).where(cohort.c.status=='ACKNOWLEDGED')).all()
    delays=[(em.utc(ack)-em.utc(detected)).total_seconds() for detected,ack in ackrows if ack is not None and em.utc(detected)<=em.utc(ack)<=calculated]
    severity=[dict(value=v if v is not None else 'UNAVAILABLE',count=n) for v,n in db.execute(
        select(cohort.c.severity,func.count()).group_by(cohort.c.severity).order_by(cohort.c.severity))]
    stamps=list(db.scalars(select(cohort.c.detected_at)))
    ranking_query=select(cohort.c.equipment_id.label('id'),cohort.c.equipment_name.label('name'),
        cohort.c.equipment_code.label('code'),cohort.c.site_id,func.count().label('alerts')).group_by(
        cohort.c.equipment_id,cohort.c.equipment_name,cohort.c.equipment_code,cohort.c.site_id)
    ranked_total=db.scalar(select(func.count()).select_from(ranking_query.subquery()))
    ranked=[dict(r) for r in db.execute(ranking_query.order_by(func.count().desc(),cohort.c.equipment_id).limit(20)).mappings()]

    completed=(em.W.equipment_id.in_(equipment_ids),em.W.status=='completed',em.W.completed_at>=start,em.W.completed_at<end)
    completed_stamps=list(db.scalars(select(em.W.completed_at).where(*completed)))
    execution=db.execute(select(X.started_at,X.completed_at).join(em.W,X.maintenance_id==em.W.id).where(*completed,
        X.company_id==company,X.equipment_id==em.W.equipment_id,X.status=='completed',X.version==2,
        X.started_at==em.W.started_at,X.completed_at==em.W.completed_at)).all()
    durations=[(em.utc(b)-em.utc(a)).total_seconds() for a,b in execution if a and b and em.utc(b)>=em.utc(a)]
    conversion_filter=(em.R.company_id==company,em.R.equipment_id.in_(equipment_ids),em.R.recorded_at>=start,em.R.recorded_at<end,
        em.T.company_id==company,em.T.equipment_id==em.R.equipment_id,em.T.status=='ACTION_REQUIRED')
    conversion=select(em.R.id).join(em.T,em.T.recommendation_id==em.R.id).where(*conversion_filter).subquery()
    required=db.scalar(select(func.count()).select_from(conversion))
    linked=db.scalar(select(func.count(func.distinct(em.L.recommendation_id))).join(conversion,conversion.c.id==em.L.recommendation_id)
        .join(em.W,and_(em.W.id==em.L.maintenance_id,em.W.equipment_id==em.L.equipment_id)).where(em.L.company_id==company,em.L.equipment_id.in_(equipment_ids)))
    eligible_ids=select(em.W.id).where(*completed,em.W.started_at.is_not(None),em.W.started_at<=em.W.completed_at)
    eligible=db.scalar(select(func.count()).select_from(eligible_ids.subquery()))
    versions=select(F.id,func.row_number().over(partition_by=F.maintenance_id,order_by=(F.sequence.desc(),F.id.desc())).label('position')).where(
        F.company_id==company,F.equipment_id.in_(equipment_ids),F.maintenance_id.in_(eligible_ids),F.evaluated_at<=calculated).subquery()
    evaluations=db.scalars(select(F).join(versions,versions.c.id==F.id).join(em.W,and_(em.W.id==F.maintenance_id,em.W.equipment_id==F.equipment_id)).where(versions.c.position==1)).all()
    outcomes={v:0 for v in OUTCOMES}
    for row in evaluations:
        if (row.evidence_sha256!=digest(row.evidence) or row.rules_version!=RULES_VERSION or row.outcome not in outcomes
            or row.evidence.get('outcome')!=row.outcome or row.evidence.get('company_id')!=company
            or row.evidence.get('intervention',{}).get('maintenance_id')!=row.maintenance_id):raise CallerProviderUnavailable()
        outcomes[row.outcome]+=1
    analyses=em.analysis_rows(company,equipment_ids)
    history=select(analyses).where(analyses.c.measured_at>=start,analyses.c.measured_at<end).subquery()
    analyzed=db.scalar(select(func.count(func.distinct(history.c.measurement_id))).select_from(history))
    synthetic=case((history.c.source=='R102',em.R.synthetic),else_=func.coalesce(em.P.details['synthetic'].as_boolean(),
        em.P.details['provenance']['synthetic'].as_boolean(),em.P.details['recommendation']['provenance']['synthetic'].as_boolean()))
    provenance_rows=db.execute(select(synthetic.label('synthetic'),func.count()).select_from(history).outerjoin(em.P,and_(history.c.source=='P101',em.P.id==history.c.id))
        .outerjoin(em.R,and_(history.c.source=='R102',em.R.id==history.c.id,em.R.company_id==company)).group_by(synthetic)).all()
    provenance={v:0 for v in ('SYNTHETIC','DECLARED_NON_SYNTHETIC','UNKNOWN')}
    for flag,n in provenance_rows:provenance['SYNTHETIC' if flag is True or flag==1 else 'DECLARED_NON_SYNTHETIC' if flag is False or flag==0 else 'UNKNOWN']+=n
    downtime=d['maintenance']['downtime']
    downtime['total_hours']=downtime['total_minutes']/60 if downtime['total_minutes'] is not None else None
    return AnalyticsRead(scope=d['scope'],period=d['period'],equipment=d['equipment_status'],signals=dict(current),
        alerts=dict(total=count.total,new=count.total-count.ack,acknowledged=count.ack,acknowledgement_ratio=ratio(count.ack,count.total),
            acknowledgement_delay=mean(delays,count.ack),severity=severity,daily=daily(stamps,start,end)),
        maintenance=dict(**{k:d['maintenance'][k] for k in ('open','overdue','completed','corrective')},duration=mean(durations,len(completed_stamps)),
            r102_conversion=ratio(linked,required),daily=daily(completed_stamps,start,end)),
        effectiveness=dict(completed_total=len(completed_stamps),eligible=eligible,evaluated=len(evaluations),not_evaluated=eligible-len(evaluations),coverage=ratio(len(evaluations),eligible),
            outcomes=[dict(value=k,count=v) for k,v in outcomes.items()],interpretation='Dernière évaluation connue par intervention éligible terminée dans la période ; aucune comparaison globale d’efficacité ni causalité démontrée.'),
        documentation=dict(downtime=downtime,cost_coverage=d['maintenance']['cost']['coverage']),
        data=dict(sensor_coverage=d['sensor_coverage'],activity=d['measurements']['activity'],quality=d['measurements']['quality'],
            analysis_coverage=ratio(analyzed,d['measurements']['activity']['measurements_total']),provenance=[dict(value=k,count=v) for k,v in provenance.items()]),
        ranking=ranked,ranked_equipment_total=ranked_total,
        sites=[dict(r) for r in db.execute(select(em.Site.id,em.Site.name).where(em.Site.company_id==company).order_by(em.Site.name,em.Site.id)).mappings()],
        equipments=[dict(r) for r in db.execute(select(em.E.id,em.E.name,em.E.site_id).join(em.Site).where(em.Site.company_id==company).order_by(em.E.name,em.E.id)).mappings()],
        limitations=['Les états équipement, signaux et interventions ouvertes sont actuels, indépendamment de la période.',
            'Anomalie et action requise peuvent se recouper ; absence d’analyse ne signifie pas absence d’anomalie.',
            'Alertes : cohorte de première détection enregistrée ; acquittement actuel. Durées : dossiers qualifiés uniquement, pas MTTR.',
            'R102 : cohorte de recommandations enregistrées pendant la période, décision et lien actuels.',
            'Arrêts déclarés potentiellement chevauchants ; coût monétaire non affiché faute de devise commune.',
            'Provenance : comptage des preuves analysées, non des anomalies physiques ; une déclaration non synthétique n’atteste pas son authenticité.',
            'Dernières évaluations lues sans recalcul ; données synthétiques, qualification industrielle et causalité non démontrées.',
            'Le taux d’observations anormales est différé ; MTBF, MTTR, ROI, disponibilité réelle et scores prédictifs sont exclus.'])
