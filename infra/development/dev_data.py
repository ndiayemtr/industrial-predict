"""DEV-DATA-01 insert-only dataset core. No engine, credentials or startup I/O."""
from dataclasses import asdict
from datetime import timedelta
from hashlib import sha256
from types import SimpleNamespace
from uuid import uuid5, NAMESPACE_URL
import json
import re

from sqlalchemy import select, text, func, MetaData, Table, insert
from app.models import Company, Site, Equipment, Sensor, Measurement, MaintenanceRecord, PredictionRecord
from app.models.professional_account import LocalUserRecord, ExternalIdentityRecord, MembershipRecord, MembershipPermissionRecord
from app.models.local_credential import LocalCredentialRecord
from app.models.r102_record import R102Record
from app.models.r102_tracking import R102Tracking, R102Event
from app.models.r102_intervention import R102MaintenanceLink
from app.models.maintenance_execution import MaintenanceExecution, MaintenanceExecutionEvent
from app.models.alert_acknowledgement import AlertAcknowledgement
from app.schemas.site import SiteCreate
from app.schemas.equipment import EquipmentCreate
from app.schemas.sensor import SensorCreate
from app.schemas.measurement import MeasurementCreate
from app.schemas.maintenance import MaintenanceCreate
from app.schemas.ingestion import SourceCommand
from app.schemas.p101_analysis import ComputedAnalysis, AnalysisRequest
from app.schemas.r102_record import RecordRequest, RecordRead
from app.schemas.maintenance_execution import StartExecution, CompleteExecution
from app.core.authorization import Role, _role_permissions
from app.local_auth import LOCAL_ISSUER, normalize_email, hash_password
from app.services.ingestion import provision
from app.services.r102_recommendation import recommend
from app.services.r102_history import prepare_record
from app.services.maintenance_execution import transition
from app.p101_dev.adapter import IndustrialChain, IndustrialMeasurement, IndustrialSnapshot, evaluate_snapshot
from app.p101_dev.contracts import DeclaredProvenance, EvidenceReference, Computed

VERSION = 'DEV-DATA-01:v1'
READ_GRANTS=('companies:read','assets:read','measurements:read','predictions:read')
PROFILES = {'admin': ('company_admin', (*READ_GRANTS,'companies:update','predictions:analyze','maintenance:write','maintenance:assign','memberships:manage','permissions:manage')),
            'technicien': ('technician', (*READ_GRANTS,'maintenance:write')),
            'lecture': ('reader', READ_GRANTS), 'sans-acces': ('reader', ())}
TABLES = ('companies','sites','equipments','sensors','measurements','prediction_records',
    'maintenance_recommendations','maintenance_records','r102_recommendations',
    'r102_recommendation_tracking','r102_recommendation_events','r102_maintenance_links',
    'maintenance_execution','maintenance_execution_events','maintenance_assignments','maintenance_effectiveness',
    'maintenance_effectiveness_events','alert_acknowledgements','ingestion_sources','ingestion_batches',
    'ingestion_lines','local_users','external_identities','local_credentials','company_memberships',
    'membership_permissions','sensor_write_grants','platform_administrators','platform_entitlements',
    'platform_admin_audit')


def email(company, profile):
    return f'devdata01.{profile}.{company}@industrial-predict.test'


def grants(profile):
    role, selected = PROFILES[profile]
    return role, sorted(selected)


def schema_name(db):
    name = db.get_bind().get_execution_options().get('schema_translate_map', {}).get(None, 'public')
    if not re.fullmatch(r'public|devdata_test_[a-f0-9]{32}', name):
        raise ValueError('DEV_DATA_SCHEMA_REFUSED')
    return name


def fingerprint(connection, schema='public'):
    if not re.fullmatch(r'public|devdata_test_[a-f0-9]{32}', schema):raise ValueError('DEV_DATA_SCHEMA_REFUSED')
    result = {}
    for name in TABLES:
        if not connection.execute(text('SELECT to_regclass(:name)'), {'name':schema+'.'+name}).scalar():continue
        keys = connection.execute(text("SELECT a.attname FROM pg_index i JOIN LATERAL unnest(i.indkey) WITH ORDINALITY k(n,p) ON true JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=k.n WHERE i.indrelid=CAST(:name AS regclass) AND i.indisprimary ORDER BY k.p"),{'name':schema+'.'+name}).scalars().all()
        if not keys or any(not re.fullmatch(r'[a-z_]+', k) for k in keys):raise ValueError('DEV_DATA_KEY_REQUIRED')
        fields=','.join('t."'+k+'"' for k in keys)
        rows=connection.exec_driver_sql(f'SELECT {fields},md5(row_to_json(t)::text) FROM {schema}.{name} t').all()
        result[name]={json.dumps(list(r[:-1]),default=str,separators=(',',':')):r[-1] for r in rows}
    return result


def preserved(before, after):
    for table, rows in before.items():
        for key, digest in rows.items():
            if after.get(table,{}).get(key)!=digest:raise ValueError('DEV_DATA_EXISTING_ROW_CHANGED:'+table)


def owned(before, after):
    return {t:{k:v for k,v in rows.items() if k not in before.get(t,{})} for t,rows in after.items()}


def existing_owned(expected, current):
    # Manual changes to dataset rows are retained, never repaired or overwritten.
    missing=[(t,k) for t,rows in expected.items() for k in rows if k not in current.get(t,{})]
    if missing:raise ValueError('DEV_DATA_OWNED_ROWS_MISSING')
    return sum(current[t][k]!=v for t,rows in expected.items() for k,v in rows.items())


def quantities(db):
    result={}
    for company in (1,2):
        equipment=select(Equipment.id).join(Site).where(Site.company_id==company)
        sensors=select(Sensor.id).where(Sensor.equipment_id.in_(equipment))
        result[str(company)]={
            'sites':db.scalar(select(func.count()).select_from(Site).where(Site.company_id==company)),
            'equipments':db.scalar(select(func.count()).select_from(Equipment).where(Equipment.id.in_(equipment))),
            'sensors':db.scalar(select(func.count()).select_from(Sensor).where(Sensor.id.in_(sensors))),
            'measurements':db.scalar(select(func.count()).select_from(Measurement).where(Measurement.sensor_id.in_(sensors))),
            'maintenance':db.scalar(select(func.count()).select_from(MaintenanceRecord).where(MaintenanceRecord.equipment_id.in_(equipment))),
            'recommendations':db.scalar(select(func.count()).select_from(R102Record).where(R102Record.company_id==company)),
        }
        schema=schema_name(db)
        for table in ('ingestion_sources','company_memberships','maintenance_execution','maintenance_execution_events'):
            if table=='maintenance_execution_events':
                sql=f'SELECT count(*) FROM {schema}.{table} WHERE maintenance_id IN (SELECT maintenance_id FROM {schema}.maintenance_execution WHERE company_id=:c)'
            else:sql=f'SELECT count(*) FROM {schema}.{table} WHERE company_id=:c'
            result[str(company)][table]=db.execute(text(sql),{'c':company}).scalar_one()
    return result


def populate(db, *, anchor, passwords):
    """Caller owns the guarded transaction and outcome journal. Never updates old rows."""
    schema=schema_name(db);created={};accounts=[]
    for company in (1,2):
        expected_code='UI47-COMP-'+('A' if company==1 else 'B')
        if db.scalar(select(Company.code).where(Company.id==company))!=expected_code:raise ValueError('DEV_DATA_COMPANY_MISMATCH')
    # Refuse adoption of any unjournaled row with this namespace.
    for model,column in ((Site,Site.code),(Equipment,Equipment.code),(Sensor,Sensor.code)):
        if db.scalar(select(column).where(column.like('DD01-%')).limit(1)) is not None:raise ValueError('DEV_DATA_NAMESPACE_CONFLICT')
    if db.scalar(select(LocalCredentialRecord.user_id).where(LocalCredentialRecord.email.like('devdata01.%')).limit(1)) is not None:
        raise ValueError('DEV_DATA_ACCOUNT_CONFLICT')

    def add(model, **values):
        if 'id' in model.__table__.c and 'id' not in values:
            # Standard sequence consumption only; never reset or rewind a sequence.
            for _ in range(32):
                identifier=db.execute(text('SELECT nextval(pg_get_serial_sequence(:table,\'id\'))'),{'table':schema+'.'+model.__tablename__}).scalar_one()
                if db.scalar(select(model.__table__.c.id).where(model.__table__.c.id==identifier)) is None:break
            else:raise ValueError('DEV_DATA_SEQUENCE_CONFLICT')
            values['id']=identifier
        if model is PredictionRecord:
            # Daily DEV deliberately retains its historical, unjournaled P101 SQL
            # contract. Do not install the newer optional p101_operation_id column.
            table=Table('prediction_records',MetaData(),schema=schema,autoload_with=db.connection())
            if set(values)-set(table.c.keys()):raise ValueError('DEV_DATA_PREDICTION_CONTRACT_MISMATCH')
            db.execute(insert(table).values(**values));row=SimpleNamespace(**values)
        else:
            row=model(**values);db.add(row);db.flush()
        created[model.__tablename__]=created.get(model.__tablename__,0)+1
        return row

    def validated(model, validator, **values):
        return add(model,**validator.model_validate(values).model_dump())

    for company in (1,2):
        users={}
        for profile in PROFILES:
            role,permissions=grants(profile);address=normalize_email(email(company,profile))
            password=passwords[address];uid=uuid5(NAMESPACE_URL,VERSION+':'+address)
            user=add(LocalUserRecord,state='active')
            identity=add(ExternalIdentityRecord,user_id=user.id,issuer=LOCAL_ISSUER,subject=str(uid))
            add(LocalCredentialRecord,user_id=user.id,credential_id=uid,external_identity_id=identity.id,
                email=address,password_hash=hash_password(password))
            member=add(MembershipRecord,user_id=user.id,company_id=company,state='active',role=role)
            for permission in permissions:add(MembershipPermissionRecord,membership_id=member.id,role=role,permission=permission)
            if profile=='admin':
                db.execute(text(f'INSERT INTO {schema}.sensor_write_grants (membership_id,can_create,can_update) VALUES (:m,true,true)'),{'m':member.id})
                created['sensor_write_grants']=created.get('sensor_write_grants',0)+1
            users[profile]=user.id
            accounts.append(dict(email=address,company_id=company,profile=profile,role=role,user_id=user.id,
                membership_id=member.id,permissions=permissions,sensors_write=profile=='admin'))

        assets=[];sensor_mapping={};recommendations=[]
        provenance=DeclaredProvenance(source_id=VERSION,declaration_ref='docs/dev-data-01.md',synthetic=True,
            evidence=(EvidenceReference('operator_declaration','DEV-DATA-01 synthetic operator dataset'),))
        for index in (0,1):
            prefix=f'DD01-C{company}-{index+1}'
            site=validated(Site,SiteCreate,name=f'DEV-DATA-01 SYNTHÉTIQUE — Atelier {index+1}',code=prefix+'-SITE',
                description='Données synthétiques DEV-DATA-01, sans acquisition industrielle.',company_id=company)
            equipment=validated(Equipment,EquipmentCreate,name=f'DEV-DATA-01 SYNTHÉTIQUE — '+('Pompe thermique' if index==0 else 'Compresseur normal'),
                code=prefix+'-EQ',equipment_type='pump' if index==0 else 'compressor',site_id=site.id,
                status='operational' if index==0 else 'maintenance',criticality='high' if index==0 else 'medium',
                description='Situation de recette synthétique DEV-DATA-01 ; aucune panne réelle attestée.')
            temperature=validated(Sensor,SensorCreate,name='DEV-DATA-01 SYNTHÉTIQUE — Température',code=prefix+'-TEMP',
                sensor_type='temperature',unit='°C',equipment_id=equipment.id,description=VERSION+' historique généré, non acquis physiquement.')
            vibration=validated(Sensor,SensorCreate,name='DEV-DATA-01 SYNTHÉTIQUE — Vibration',code=prefix+'-VIB',
                sensor_type='vibration',unit='mm/s',equipment_id=equipment.id,description=VERSION+' données générées.')
            sensor_mapping[f'temperature_{index+1}']={'sensor_id':temperature.id,'unit':'°C'}
            sensor_mapping[f'vibration_{index+1}']={'sensor_id':vibration.id,'unit':'mm/s'}
            values=[30.,30.5,29.5,30.2,29.8,30.7,29.7,30.1,29.9,30.4]+([90.,130.] if index==0 else [30.3])
            observations=[]
            for pos,value in enumerate(values):
                stamp=anchor-timedelta(days=len(values)-1-pos)
                observations.append(validated(Measurement,MeasurementCreate,sensor_id=temperature.id,timestamp=stamp,value=value,quality='good'))
            for hour in range(12):
                validated(Measurement,MeasurementCreate,sensor_id=vibration.id,timestamp=anchor-timedelta(hours=11-hour),
                    value=2.+hour/20 if index else 2.+hour/10,quality='good' if hour%4 else 'suspect')
            chain=IndustrialChain(company,site.id,company,equipment.id,site.id,temperature.id,equipment.id,'temperature','°C')
            for target_pos in ([10,11] if index==0 else [10]):
                selected=observations[target_pos]
                def convert(row):
                    # Evaluate the actual PostgreSQL projection, not DTO enum objects.
                    db.refresh(row)
                    return IndustrialMeasurement(row.id,temperature.id,row.timestamp,row.value,row.quality)
                result=evaluate_snapshot(IndustrialSnapshot(chain,convert(selected),tuple(convert(row) for row in observations[target_pos-10:target_pos]),
                    selected.timestamp,anchor+timedelta(minutes=1),provenance))
                if type(result) is not Computed:raise ValueError('DEV_DATA_COMPUTATION_REFUSED')
                # Actual deterministic computation, not an invented model result.
                add(PredictionRecord,equipment_id=equipment.id,sensor_id=temperature.id,measurement_id=selected.id,
                    prediction_type='anomaly',score=float(result.score),level='warning' if result.is_alert else 'normal',
                    is_alert=result.is_alert,model_name=result.model_name,model_version=result.model_version,
                    details=result.details,predicted_at=anchor+timedelta(minutes=1),created_at=anchor+timedelta(minutes=1))
                if result.is_alert:
                    advice=recommend(result,provenance)
                    outcome=ComputedAnalysis(equipment_id=equipment.id,target_measurement_id=selected.id,provenance_source=VERSION,
                        synthetic=True,recommendation=advice,score=result.score,is_alert=True,reference_ids=list(result.reference_ids),statistics=asdict(result.statistics))
                    request=RecordRequest(analysis=AnalysisRequest(company_id=company,site_id=site.id,sensor_id=temperature.id,
                        target_measurement_id=selected.id,cutoff_utc=selected.timestamp),expected_business_sha256=advice.evidence['business_sha256'])
                    record=add(R102Record,**prepare_record(outcome,request,SimpleNamespace(company_id=company,id=equipment.id),users['admin'],anchor+timedelta(minutes=2)))
                    RecordRead.model_validate(record);recommendations.append(record)
            assets.append(dict(site=site.id,equipment=equipment.id,temperature=temperature.id,vibration=vibration.id))

        source,_=provision(db,SourceCommand(company_id=company,name=f'DEV-DATA-01 SYNTHÉTIQUE C{company}',
            data_origin='synthetic_test',mapping=sensor_mapping,access_mode='CSV_ONLY',permissions=[]),VERSION,anchor)
        created['ingestion_sources']=created.get('ingestion_sources',0)+1
        # Preserve one pending recommendation and one with an explicit synthetic decision/link.
        record=recommendations[-1];decision_time=anchor+timedelta(minutes=3)
        add(R102Tracking,recommendation_id=record.id,company_id=company,equipment_id=record.equipment_id,
            status='ACTION_REQUIRED',version=1,owner_user_id=users['admin'],taken_at=decision_time)
        add(R102Event,recommendation_id=record.id,action='CONFIRM_ACTION',from_status='PENDING',to_status='ACTION_REQUIRED',
            version=1,actor_user_id=users['admin'],occurred_at=decision_time,comment='DEV-DATA-01 : décision de recette synthétique.')
        maintenance=[]
        for state in ('planned','in_progress','completed','cancelled'):
            entry=validated(MaintenanceRecord,MaintenanceCreate,equipment_id=assets[0 if state=='planned' else 1]['equipment'],
                title=f'DEV-DATA-01 SYNTHÉTIQUE C{company} — {state}',maintenance_type='predictive' if state=='planned' else 'preventive',
                status='planned' if state in ('in_progress','completed') else state,priority='high' if state=='planned' else 'medium',
                description='Scénario de recette généré par DEV-DATA-01, aucune intervention industrielle réelle.',
                planned_at=anchor-timedelta(hours=4) if state in ('in_progress','completed') else anchor+timedelta(days=1))
            entry.created_at=decision_time if state=='planned' else anchor-timedelta(hours=4)
            entry.updated_at=entry.created_at
            db.flush()
            if state in ('in_progress','completed'):
                execution,event=transition(entry,None,StartExecution(action='START',expected_version=0,assignee_user_id=users['technicien']),
                    company=company,actor=users['technicien'],now=anchor-timedelta(hours=3))
                db.add(execution);db.flush();add(MaintenanceExecutionEvent,**{c.name:getattr(event,c.name) for c in event.__table__.columns if c.name!='id'})
                created['maintenance_execution']=created.get('maintenance_execution',0)+1
                if state=='completed':
                    execution,event=transition(entry,execution,CompleteExecution(action='COMPLETE',expected_version=1,
                        completion_report='DEV-DATA-01 : exercice synthétique terminé.',action_taken='Contrôle fictif de calibration, sans intervention réelle.',
                        outcome='RESOLVED',downtime_minutes=25,cost=125.),company=company,actor=users['technicien'],now=anchor-timedelta(hours=2))
                    add(MaintenanceExecutionEvent,**{c.name:getattr(event,c.name) for c in event.__table__.columns if c.name!='id'})
            maintenance.append(entry)
        add(R102MaintenanceLink,recommendation_id=record.id,company_id=company,equipment_id=record.equipment_id,
            maintenance_id=maintenance[0].id,tracking_version=1,created_by_user_id=users['admin'],created_at=decision_time,
            creation_payload=dict(title=maintenance[0].title,maintenance_type='predictive',priority='high',
                description=maintenance[0].description,planned_at=maintenance[0].planned_at.isoformat(),status='planned'))
        # One acknowledged and one new computed alert per company.
        first=recommendations[0]
        add(AlertAcknowledgement,measurement_id=first.target_measurement_id,company_id=company,equipment_id=first.equipment_id,
            sensor_id=first.sensor_id,actor_user_id=users['technicien'],acknowledged_at=decision_time,source_kind='R102',source_id=first.id)
        db.flush()
    return dict(version=VERSION,created=created,accounts=accounts,quantities=quantities(db))
