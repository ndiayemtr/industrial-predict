"""Isolated R102.5 contracts, real P101 calculation and ORM; no DEV connection."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from types import SimpleNamespace as NS
from unittest.mock import Mock
from pathlib import Path
import sys

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import set_committed_value
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.models.equipment import Equipment
from app.models.sensor import Sensor
from app.models.measurement import Measurement
from app.models.maintenance_record import MaintenanceRecord
from app.models.maintenance_execution import MaintenanceExecution
from app.models.maintenance_effectiveness import MaintenanceEffectiveness
from app.p101_dev.contracts import AssetIdentity, Measurement as Observation, EvaluationInput, DeclaredProvenance, EvidenceReference, Computed
from app.p101_dev.evaluation import evaluate
from app.schemas.p101_analysis import ComputedAnalysis
from app.schemas.maintenance_effectiveness import EvaluateEffectiveness
from app.services.maintenance_effectiveness import MaintenanceEffectivenessService, decide, identity, digest, READ, WRITE
from app.services.r102_history import RecordConflict

START = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
END = START + timedelta(hours=1)
NOW = END + timedelta(days=4)
COMMAND = EvaluateEffectiveness(expected_version=0)


def p101(target_time, alert, *, synthetic=False, bad_quality=False, target_id=100):
    asset = AssetIdentity(2, 3, 4, 5)
    target = Observation(target_id, asset, target_time.isoformat(), 100 if alert else 20, 'bad' if bad_quality else 'good', '°C')
    references = tuple(Observation(i, asset, (target_time-timedelta(days=11-i)).isoformat(), 20+(i%2), 'good', '°C') for i in range(1,11))
    provenance = DeclaredProvenance('isolated-test-source', 'unit-test-only', synthetic, (EvidenceReference('review','unit-test'),))
    return evaluate(EvaluationInput(asset, 'temperature', target, references, NOW.isoformat(), NOW.isoformat(), provenance))


@pytest.fixture
def isolated(monkeypatch):
    monkeypatch.setattr('app.services.maintenance_effectiveness.member_labels', lambda *a:{17:'operator@example.test'})
    engine = create_engine('sqlite://')
    models = (Equipment, Sensor, Measurement, MaintenanceRecord, MaintenanceExecution, MaintenanceEffectiveness)
    # SQLite erases timezone information: restore these known UTC fixture dates,
    # never do this for production data. PG locks/triggers are not simulated here.
    def utc(target, context):
        for key in ('started_at','completed_at','evaluated_at','timestamp'):
            value = getattr(target,key,None)
            if value is not None and value.tzinfo is None:
                set_committed_value(target,key,value.replace(tzinfo=timezone.utc))
    for model in models:
        model.__table__.create(engine)
        event.listen(model, 'load', utc)
    with Session(engine) as db:
        db.add(Equipment(id=4,site_id=3,name='Test',code='UNIT-4',equipment_type='pump',status='active'))
        db.add(Sensor(id=5,equipment_id=4,name='Test',code='UNIT-5',sensor_type='temperature',unit='°C',status='active'))
        db.add(MaintenanceRecord(id=8,equipment_id=4,title='Isolated fixture',maintenance_type='preventive',status='completed',started_at=START,completed_at=END))
        db.add_all([Measurement(id=20,sensor_id=5,timestamp=START-timedelta(hours=1),value=100,quality='good'),
                    Measurement(id=21,sensor_id=5,timestamp=END+timedelta(hours=1),value=20,quality='good')])
        db.commit()
    rights = dict(allowed=True, commit_allowed=True)
    statements = []
    @contextmanager
    def authorized(**kwargs):
        assert kwargs['permissions'] == (WRITE if kwargs.get('write') or kwargs['permissions'] == WRITE else READ)
        if not rights['allowed'] or kwargs['company_id'] != 2:
            raise CallerForbidden()
        if kwargs['maintenance_id'] != 8:
            raise LookupError()
        with Session(engine, autoflush=False, expire_on_commit=False) as db:
            def before_commit(session):
                if not rights['commit_allowed']:
                    raise CallerForbidden()
            event.listen(db,'before_commit',before_commit)
            yield db, NS(equipment_id=4)
    runtime = NS(authorized_maintenance=authorized, clock=lambda:NOW,
                 _caller=lambda *a:NS(identity=NS(user_id=17)), analysis=None)
    def analyze(**kwargs):
        request = kwargs['request']
        timestamp = START-timedelta(hours=1) if request.target_measurement_id==20 else END+timedelta(hours=1)
        result = p101(timestamp, request.target_measurement_id==20, target_id=request.target_measurement_id)
        assert type(result) is Computed
        return ComputedAnalysis(equipment_id=4,target_measurement_id=request.target_measurement_id,
            provenance_source=result.provenance.source_id,synthetic=result.provenance.synthetic,
            score=result.score,is_alert=result.is_alert,reference_ids=list(result.reference_ids),statistics={}), result
    runtime.analysis = NS(analyze_with_evidence=Mock(side_effect=analyze))
    def sql(connection, cursor, statement, params, context, many):
        statements.append(statement)
    event.listen(engine,'before_cursor_execute',sql)
    yield NS(engine=engine,runtime=runtime,rights=rights,statements=statements,service=MaintenanceEffectivenessService(runtime))
    for model in models:
        event.remove(model,'load',utc)
    engine.dispose()


@pytest.mark.parametrize('status',['planned','in_progress','cancelled'])
def test_only_completed(status):
    with pytest.raises(RecordConflict,match='NOT_COMPLETED'):
        identity(NS(status=status),None)


@pytest.mark.parametrize('changes',[dict(before_hours=True),dict(after_hours=0),dict(before_hours=721),dict(expected_version=-1),dict(actor_user_id=9),dict(outcome='EFFECTIVE')])
def test_untrusted_command_rejected(changes):
    with pytest.raises(ValueError):
        EvaluateEffectiveness.model_validate(dict(expected_version=0)|changes)


@pytest.mark.parametrize('before,after,expected',[
    ([1],[0],'EFFECTIVE'),([1],[1],'INEFFECTIVE'),([1,1],[1,0],'PARTIALLY_EFFECTIVE'),
    ([1],[0,0],'INSUFFICIENT_DATA'),([0],[0],'INSUFFICIENT_DATA')])
def test_four_decisions(before,after,expected):
    samples = [dict(sensor_id=5,period=side,is_alert=bool(alert)) for side,values in [('before',before),('after',after)] for alert in values]
    assert decide(samples,[])[0] == expected


def test_new_anomaly_on_other_sensor_is_not_effective():
    samples = [dict(sensor_id=sensor,period=side,is_alert=alert) for sensor,b,a in [(5,True,False),(6,False,True)] for side,alert in [('before',b),('after',a)]]
    assert decide(samples,[])[0] == 'INEFFECTIVE'


def test_real_p101_is_sole_threshold_authority():
    before,after = p101(START-timedelta(hours=1),True),p101(END+timedelta(hours=1),False)
    assert before.is_alert and not after.is_alert
    assert before.statistics.threshold == 3*before.statistics.sample_std
    assert p101(START,True,bad_quality=True).code.value == 'INVALID_QUALITY'


def test_real_orm_repeat_history_digest_and_no_business_updates(isolated):
    c = isolated
    first = c.service.execute(reference='unit',company_id=2,maintenance_id=8,command=COMMAND)
    second = c.service.execute(reference='unit',company_id=2,maintenance_id=8,command=COMMAND)
    assert first.id != second.id and (first.sequence,second.sequence)==(1,2)
    assert first.outcome=='EFFECTIVE' and first.evidence_sha256==digest(first.evidence)
    assert first.evidence['p101_version']=='p101-dev-stat-v1'
    assert first.evidence['samples'][0]['p101_evidence']['reference']['count']==10
    history=c.service.execute(reference='unit',company_id=2,maintenance_id=8)
    assert [v.id for v in history['items']]==[second.id,first.id]
    assert c.service.execute(reference='unit',company_id=2,maintenance_id=8,evaluation_id=first.id)==first
    assert not any(s.lstrip().upper().startswith(('UPDATE','DELETE')) for s in c.statements)


@pytest.mark.parametrize('fault',['provenance','synthetic','window','quality','execution_reference'])
def test_insufficient_never_business_effective(isolated,fault):
    c=isolated
    if fault=='provenance':c.runtime.analysis=None
    if fault=='window':c.runtime.clock=lambda:END+timedelta(hours=2)
    if fault in ('synthetic','quality','execution_reference'):
        def analyze(**kwargs):
            req=kwargs['request'];t=START-timedelta(hours=1) if req.target_measurement_id==20 else END+timedelta(hours=1)
            result=p101(t,True,synthetic=fault=='synthetic',bad_quality=fault=='quality',target_id=req.target_measurement_id)
            if fault=='execution_reference':result=replace(result,references=(replace(result.references[0],timestamp=START.isoformat()),*result.references[1:]))
            return NS(synthetic=fault=='synthetic',model_dump=lambda **kw:dict(synthetic=fault=='synthetic')),result
        c.runtime.analysis=NS(analyze_with_evidence=analyze)
    result=c.service.execute(reference='unit',company_id=2,maintenance_id=8,command=COMMAND)
    assert result.outcome=='INSUFFICIENT_DATA' and result.evidence['limitations']


def test_window_boundaries_execution_and_future_targets_excluded(isolated):
    with Session(isolated.engine) as db:
        for i,t in enumerate([START,END,START+timedelta(minutes=5),NOW+timedelta(hours=1),START-timedelta(hours=73),END+timedelta(hours=72)],30):
            db.add(Measurement(id=i,sensor_id=5,timestamp=t,value=10,quality='good'))
        db.commit()
    _,evidence=isolated.service.collect('unit',2,8,COMMAND)
    assert [s['target_measurement_id'] for s in evidence['samples']]==[20,21]


def test_permissions_scope_stale_version_and_fresh_commit(isolated):
    c=isolated
    with pytest.raises(CallerForbidden):c.service.execute(reference='unit',company_id=3,maintenance_id=8,command=COMMAND)
    with pytest.raises(RecordConflict):c.service.execute(reference='unit',company_id=2,maintenance_id=8,command=EvaluateEffectiveness(expected_version=2))
    c.rights['commit_allowed']=False
    with pytest.raises(CallerForbidden):c.service.execute(reference='unit',company_id=2,maintenance_id=8,command=COMMAND)
    with Session(c.engine) as db:assert not db.scalars(select(MaintenanceEffectiveness)).all()


def test_changed_intervention_between_collection_and_append_is_conflict(isolated,monkeypatch):
    collect=isolated.service.collect
    def changed(*args):
        result=collect(*args)
        with Session(isolated.engine) as db:
            row=db.get(MaintenanceRecord,8);row.completed_at=END+timedelta(minutes=1);db.commit()
        return result
    monkeypatch.setattr(isolated.service,'collect',changed)
    with pytest.raises(RecordConflict,match='CHANGED_DURING'):
        isolated.service.execute(reference='unit',company_id=2,maintenance_id=8,command=COMMAND)
    with Session(isolated.engine) as db:assert not db.scalars(select(MaintenanceEffectiveness)).all()


def test_immutable_evidence_is_read_independently_and_corruption_fails_closed(isolated):
    c=isolated
    first=c.service.execute(reference='unit',company_id=2,maintenance_id=8,command=COMMAND)
    first.evidence['samples'].clear()  # Mutating a response never changes the stored row.
    stored=c.service.execute(reference='unit',company_id=2,maintenance_id=8,evaluation_id=first.id)
    assert len(stored.evidence['samples'])==2
    with Session(c.engine) as db:
        row=db.get(MaintenanceEffectiveness,first.id);row.evidence_sha256='0'*64;db.commit()
    # SQLite does not implement the PG immutable trigger: deliberately corrupt this
    # isolated fixture to exercise the additional read guard.
    with pytest.raises(CallerProviderUnavailable):c.service.execute(reference='unit',company_id=2,maintenance_id=8,evaluation_id=first.id)


def test_unknown_evaluation_does_not_fall_back_to_another_history(isolated):
    with pytest.raises(LookupError):isolated.service.execute(reference='unit',company_id=2,maintenance_id=8,evaluation_id=999)


def test_concurrent_repeat_double_serializes_append_without_overwrite(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Lock
    gate=Lock();rows=[]
    record=NS(id=8,equipment_id=4,status='completed',started_at=START,completed_at=END)
    baseline=identity(record,None)
    evidence=dict(outcome='INSUFFICIENT_DATA',limitations=['P101_PROVENANCE_UNAVAILABLE'])
    @contextmanager
    def authorized(**kwargs):
        assert kwargs['write']
        with gate:
            db=Mock()
            def scalar(statement):
                sql=str(statement)
                if 'FROM maintenance_records' in sql:
                    assert 'FOR UPDATE' in sql
                    return record
                if 'FROM maintenance_execution' in sql:return None
                return len(rows)
            db.scalar.side_effect=scalar
            db.add.side_effect=lambda row:rows.append(row)
            db.flush.side_effect=lambda:setattr(rows[-1],'id',len(rows))
            yield db,NS(equipment_id=4)
    runtime=NS(authorized_maintenance=authorized,clock=lambda:NOW,_caller=lambda *a:NS(identity=NS(user_id=17)))
    service=MaintenanceEffectivenessService(runtime)
    monkeypatch.setattr(service,'collect',lambda *a:(baseline,evidence))
    monkeypatch.setattr('app.services.maintenance_effectiveness.member_labels',lambda *a:{})
    def run(_):return service.execute(reference='unit',company_id=2,maintenance_id=8,command=COMMAND)
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(run,range(2)))
    assert sorted(r.sequence for r in results)==[1,2] and len(rows)==2


@pytest.mark.parametrize('code',['23505','40001','40P01','55P03'])
def test_concurrency_failures_are_conflicts_without_retry(code):
    error=Exception();error.orig=NS(sqlstate=code)
    @contextmanager
    def authorized(**kwargs):
        raise error
        yield
    with pytest.raises(RecordConflict,match='CONCURRENT'):
        MaintenanceEffectivenessService(NS(authorized_maintenance=authorized)).execute(reference='unit',company_id=2,maintenance_id=8)


def test_offline_migration_immutable_and_additive():
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'infra'/'development'))
    from r102_effectiveness_migrate import render
    sql=render()
    assert 'CREATE TABLE public.maintenance_effectiveness' in sql
    assert 'BEFORE INSERT OR UPDATE OR DELETE' in sql and 'BEFORE TRUNCATE' in sql
    assert 'FOR UPDATE' in sql and 'uq_effectiveness_sequence' in sql
    assert 'UPDATE public.maintenance_records' not in sql
    assert 'GRANT SELECT,INSERT ON public.maintenance_effectiveness TO ui47_app' in sql
    assert 'GRANT UPDATE' not in sql
