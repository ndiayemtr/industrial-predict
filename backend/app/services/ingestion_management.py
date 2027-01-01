"""Professional tenant-scoped projections and bounded management, no owner engine."""
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import func, select, text
from app.core.authorization import Permission as P, Role
from app.core.caller_session import CallerForbidden
from app.models.ingestion import IngestionSource as Source, IngestionBatch as Batch, IngestionLine as Line
from app.models.measurement import Measurement
from app.models.sensor import Sensor
from app.models.equipment import Equipment
from app.models.site import Site
from app.repositories.ingestion_repository import IngestionRepository
from app.services.ingestion import IngestionError, provision, change_credential
from app.schemas.ingestion import canonical
from app.api.routes.professional_business import read_business

READ=(P.COMPANIES_READ,P.ASSETS_READ,P.MEASUREMENTS_READ)
MANAGE=(*READ,P.MEMBERSHIPS_MANAGE,P.PERMISSIONS_MANAGE)


def identifier(raw):
    try:
        if str(UUID(raw)) != raw: raise ValueError()
        return raw
    except (ValueError, TypeError, AttributeError):
        raise IngestionError(404,'INGESTION_RESOURCE_UNAVAILABLE') from None


def can_manage(runtime,caller,company):
    return runtime._allowed(caller,company,MANAGE) and any(m.company_id==company and m.role is Role.COMPANY_ADMIN for m in caller.memberships)


class IngestionManagementService:
    def __init__(self,runtime,guard):
        self.runtime,self.guard=runtime,guard

    @contextmanager
    def context(self,reference,company,write=False):
        self.guard(self.runtime.sql)
        with self.runtime.sql.session() as db:
            self.runtime._configure(db)
            caller=self.runtime._caller(db,reference,self.runtime.clock())
            if not self.runtime._allowed(caller,company,READ) or write and not can_manage(self.runtime,caller,company):
                raise CallerForbidden()
            yield db,caller
            if write:
                fresh=self.runtime._caller(db,reference,self.runtime.clock())
                if fresh.identity!=caller.identity or not can_manage(self.runtime,fresh,company): raise CallerForbidden()
                db.commit()

    def source(self,db,company,sid):
        source=db.execute(select(Source).where(Source.company_id==company,Source.id==identifier(sid))
            .execution_options(populate_existing=True)).scalar_one_or_none()
        if source is None: raise IngestionError(404,'INGESTION_SOURCE_UNAVAILABLE')
        return source

    def view(self,db,source):
        config=source.config
        ids=[m['sensor_id'] for m in config['mapping'].values()]
        rows=db.execute(select(Sensor,Equipment,Site).join(Equipment,Sensor.equipment_id==Equipment.id)
            .join(Site,Equipment.site_id==Site.id).where(Sensor.id.in_(ids),Site.company_id==source.company_id)).all()
        names={s.id:(s,e,t) for s,e,t in rows}
        mapping=[]
        for ref,item in config['mapping'].items():
            s,e,t=names.get(item['sensor_id'],(None,None,None))
            mapping.append(dict(sensor_ref=ref,sensor_id=item['sensor_id'],unit=item['unit'],
                sensor_name=s.name if s else 'Capteur indisponible',equipment_id=e.id if e else None,
                equipment_name=e.name if e else 'Équipement indisponible',site_id=t.id if t else None,
                site_name=t.name if t else 'Site indisponible'))
        return dict(id=source.id,company_id=source.company_id,name=source.name,
            state='REVOKED' if source.revoked_at else 'ACTIVE',version=source.version,
            created_at=source.created_at,revoked_at=source.revoked_at,data_origin=config['data_origin'],
            qualification='NOT_QUALIFIED',access_mode=config.get('access_mode','API_CSV'),permissions=config['permissions'],mapping=mapping,
            limits={k:v for k,v in config.items() if k not in ('company_id','name','mapping','permissions','data_origin','access_mode')})

    def page(self,query):
        try:
            page=int(query.get('page','1'));size=int(query.get('page_size','20'))
            if not 1<=page<=100000 or not 1<=size<=100: raise ValueError()
            return page,size
        except (ValueError,TypeError):raise IngestionError(422,'INGESTION_INVALID_PAGINATION') from None

    def read(self,reference,company,kind,query,sid=None):
        with self.context(reference,company) as (db,caller):
            manage=can_manage(self.runtime,caller,company)
            if kind=='refusals':
                from app.models.ingestion import IngestionRefusal as Refusal
                from app.services.ingestion_refusals import view, CODES
                if sid:
                    if query: raise IngestionError(422,'INGESTION_INVALID_QUERY')
                    row=db.execute(select(Refusal).where(Refusal.company_id==company,Refusal.id==identifier(sid))).scalar_one_or_none()
                    if row is None: raise IngestionError(404,'INGESTION_RESOURCE_UNAVAILABLE')
                    return dict(company_id=company,refusal=view(row))
                if set(query)-{'page','page_size','source_id','start_time','end_time','channel','code'}:
                    raise IngestionError(422,'INGESTION_INVALID_QUERY')
                page,size=self.page(query)
                scope=select(Refusal).where(Refusal.company_id==company)
                if query.get('source_id'):
                    self.source(db,company,query['source_id'])
                    scope=scope.where(Refusal.source_id==query['source_id'])
                if query.get('channel'):
                    if query['channel'] not in ('REST_JSON','CSV_PREVIEW','CSV_CONFIRM'): raise IngestionError(422,'INGESTION_INVALID_QUERY')
                    scope=scope.where(Refusal.channel==query['channel'])
                if query.get('code'):
                    if query['code'] not in CODES: raise IngestionError(422,'INGESTION_INVALID_QUERY')
                    scope=scope.where(Refusal.code==query['code'])
                dates={}
                for field in ('start_time','end_time'):
                    if query.get(field):
                        try:
                            stamp=datetime.fromisoformat(query[field].replace('Z','+00:00'))
                            if stamp.utcoffset() is None: raise ValueError()
                            dates[field]=stamp.astimezone(timezone.utc)
                        except (ValueError,OverflowError): raise IngestionError(422,'INGESTION_INVALID_PERIOD') from None
                if len(dates)==2 and dates['start_time']>=dates['end_time']: raise IngestionError(422,'INGESTION_INVALID_PERIOD')
                if 'start_time' in dates: scope=scope.where(Refusal.received_at>=dates['start_time'])
                if 'end_time' in dates: scope=scope.where(Refusal.received_at<dates['end_time'])
                total=db.execute(select(func.count()).select_from(scope.subquery())).scalar_one()
                rows=db.execute(scope.order_by(Refusal.received_at.desc(),Refusal.id).offset((page-1)*size).limit(size)).scalars().all()
                return dict(company_id=company,items=[view(row) for row in rows],total=total,page=page,page_size=size,pages=(total+size-1)//size)
            if kind=='measurement-provenance':
                if query or type(sid) is not int or not 0<sid<=2147483647:
                    raise IngestionError(422,'INGESTION_INVALID_MEASUREMENT')
                owned=db.execute(select(Measurement.id).join(Sensor,Measurement.sensor_id==Sensor.id)
                    .join(Equipment,Sensor.equipment_id==Equipment.id).join(Site,Equipment.site_id==Site.id)
                    .where(Measurement.id==sid,Site.company_id==company)).scalar_one_or_none()
                if owned is None:raise IngestionError(404,'INGESTION_MEASUREMENT_UNAVAILABLE')
                row=db.execute(select(Line,Batch,Source).join(Batch,Line.batch_id==Batch.id)
                    .join(Source,Line.source_id==Source.id).where(Line.measurement_id==sid,Line.is_original.is_(True))).one_or_none()
                if row is None:return dict(measurement_id=sid,company_id=company,documented=False,provenance=None)
                line,batch,source=row
                if any(x.company_id!=company for x in (line,batch,source)):raise CallerForbidden()
                return dict(measurement_id=sid,company_id=company,documented=True,provenance=dict(
                    channel=batch.payload.get('_transport',{}).get('channel','REST_JSON'),source_id=source.id,source_name=batch.source_config['name'],
                    source_state='REVOKED' if source.revoked_at else 'ACTIVE',batch_id=batch.id,
                    declared_origin=batch.source_config['data_origin'],qualification='NOT_QUALIFIED',received_at=batch.received_at))
            if kind=='catalogue':
                resource=query.pop('kind',None)
                if resource not in ('sites','equipments','sensors'):raise IngestionError(422,'INGESTION_INVALID_CATALOGUE')
                return read_business(db,resource,company,query)
            if kind=='sources':
                if sid:
                    if query:raise IngestionError(422,'INGESTION_INVALID_QUERY')
                    return dict(source=self.view(db,self.source(db,company,sid)),can_manage=manage)
                if set(query)-{'page','page_size','search'}:raise IngestionError(422,'INGESTION_INVALID_QUERY')
                page,size=self.page(query);scope=select(Source).where(Source.company_id==company)
                search=query.get('search','')
                if len(search)>100:raise IngestionError(422,'INGESTION_INVALID_QUERY')
                if search:scope=scope.where(Source.name.contains(search,autoescape=True))
                total=db.execute(select(func.count()).select_from(scope.subquery())).scalar_one()
                rows=db.execute(scope.order_by(Source.created_at.desc(),Source.id).offset((page-1)*size).limit(size)).scalars().all()
                active=db.execute(select(func.count()).select_from(Source).where(Source.company_id==company,Source.revoked_at.is_(None))).scalar_one()
                all_count=db.execute(select(func.count()).select_from(Source).where(Source.company_id==company)).scalar_one()
                return dict(items=[self.view(db,s) for s in rows],total=total,page=page,page_size=size,
                    pages=(total+size-1)//size,can_manage=manage,counts=dict(total=all_count,active=active,revoked=all_count-active))
            if sid:
                if query:raise IngestionError(422,'INGESTION_INVALID_QUERY')
                batch=db.execute(select(Batch).where(Batch.id==identifier(sid),Batch.company_id==company)).scalar_one_or_none()
                if batch is None:raise IngestionError(404,'INGESTION_BATCH_UNAVAILABLE')
                source=self.source(db,company,batch.source_id)
                receipt=IngestionRepository(db).receipt(batch)
                details=self.view(db,source)
                for line in receipt['lines']:
                    label=next((m for m in details['mapping'] if m['sensor_id']==line['sensor_id']),None)
                    line['context']=label
                return dict(receipt=receipt,source=details)
            if set(query)-{'page','page_size','source_id','start_time','end_time','status'}:raise IngestionError(422,'INGESTION_INVALID_QUERY')
            page,size=self.page(query);scope=select(Batch,Source.name).join(Source,Batch.source_id==Source.id).where(Batch.company_id==company,Source.company_id==company)
            if query.get('source_id'):
                self.source(db,company,query['source_id']);scope=scope.where(Batch.source_id==query['source_id'])
            dates={}
            for field in ('start_time','end_time'):
                if query.get(field):
                    try:
                        stamp=datetime.fromisoformat(query[field].replace('Z','+00:00'))
                        if stamp.utcoffset() is None:raise ValueError()
                        dates[field]=stamp.astimezone(timezone.utc)
                    except (ValueError,OverflowError):raise IngestionError(422,'INGESTION_INVALID_PERIOD') from None
            if len(dates)==2 and not dates['start_time']<dates['end_time']:raise IngestionError(422,'INGESTION_INVALID_PERIOD')
            if 'start_time' in dates:scope=scope.where(Batch.received_at>=dates['start_time'])
            if 'end_time' in dates:scope=scope.where(Batch.received_at<dates['end_time'])
            if query.get('status'):
                if query['status']!='COMPLETED':raise IngestionError(422,'INGESTION_STATUS_NOT_PERSISTED')
                scope=scope.where(Batch.state=='COMPLETED')
            sub=scope.subquery()
            totals=db.execute(select(func.count(),func.coalesce(func.sum(sub.c.inserted_count),0),func.coalesce(func.sum(sub.c.repeated_count),0)).select_from(sub)).one()
            rows=db.execute(scope.order_by(Batch.received_at.desc(),Batch.id).offset((page-1)*size).limit(size)).all()
            return dict(items=[dict(id=b.id,channel=b.payload.get('_transport',{}).get('channel','REST_JSON'),source_id=b.source_id,source_name=name,batch_key=b.batch_key,state=b.state,received_at=b.received_at,
                row_count=b.row_count,inserted_count=b.inserted_count,repeated_count=b.repeated_count) for b,name in rows],
                total=totals[0],page=page,page_size=size,pages=(totals[0]+size-1)//size,
                counts=dict(batches=totals[0],inserted=totals[1],repeated=totals[2]),only_completed_persisted=True)

    def write(self,reference,company,action,command=None,sid=None,expected=None):
        result=None
        with self.context(reference,company,write=True) as (db,caller):
            def persist(source,operation,version):
                db.execute(text('''SELECT public.ing012_manage_source_v1(:reference,:company,:action,:id,:version,CAST(:config AS jsonb),:digest)'''),
                    dict(reference=reference.digest,company=company,action=operation,id=source.id,version=version,
                        config=canonical(source.config),digest=source.secret_digest))
            if action=='create':
                if command.company_id!=company:raise CallerForbidden()
                source,token=provision(db,command,f'user:{caller.identity.user_id}',self.runtime.clock(),persist=persist)
                sid=source.id
            else:
                source=self.source(db,company,sid)
                source=IngestionRepository(db).source(source.id)
                if source.version!=expected:raise IngestionError(409,'INGESTION_SOURCE_VERSION_CONFLICT')
                token=change_credential(db,sid,company,f'user:{caller.identity.user_id}',self.runtime.clock(),revoke=action=='revoke',persist=persist)
            result=dict(source=self.view(db,self.source(db,company,sid)),can_manage=True)
            if token:result['token']=token
        return result  # context has committed before any secret is delivered
