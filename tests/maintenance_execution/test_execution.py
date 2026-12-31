"""Offline execution contracts and transitions; no DEV or PostgreSQL claims."""
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace as NS
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from contextlib import contextmanager
from copy import deepcopy
from unittest.mock import Mock
import pytest
from pydantic import TypeAdapter
from app.schemas.maintenance_execution import ExecutionCommand,StartExecution,CompleteExecution
from app.services.maintenance_execution import transition,MaintenanceExecutionService,WRITE,READ
from app.services.r102_history import RecordConflict
from app.core.caller_session import CallerForbidden,CallerProviderUnavailable

NOW=datetime(2026,12,8,12,tzinfo=timezone.utc)
START=dict(action='START',expected_version=0,assignee_user_id=17)
CLOSE=dict(action='COMPLETE',expected_version=1,completion_report='Contrôle terminé',action_taken='Nettoyage réalisé',outcome='RESOLVED',downtime_minutes=0,cost=0)
parse=TypeAdapter(ExecutionCommand).validate_python

def record(status='planned'):return NS(id=8,equipment_id=4,status=status,started_at=None,completed_at=None,updated_at=NOW,action_taken=None,cost=None,downtime_minutes=None)

def test_start_and_complete_keep_server_actor_time_and_reuse_maintenance():
    r=record();s,event=transition(r,None,parse(START),company=2,actor=23,now=NOW)
    assert r.status=='in_progress' and r.started_at==NOW and s.assignee_user_id==17 and s.started_by_user_id==23
    assert event.actor_user_id==23 and event.payload==dict(assignee_user_id=17) and s.version==1
    s,last=transition(r,s,parse(CLOSE),company=2,actor=29,now=NOW+timedelta(minutes=1))
    assert r.status=='completed' and r.action_taken==CLOSE['action_taken'] and r.cost==0 and r.downtime_minutes==0
    assert s.completion_report==CLOSE['completion_report'] and s.outcome=='RESOLVED' and s.completed_by_user_id==29
    assert last.payload['cost']==0 and last.from_status=='in_progress' and last.version==2
    with pytest.raises(RecordConflict):transition(r,s,parse(CLOSE),company=2,actor=29,now=NOW)

@pytest.mark.parametrize('status',['in_progress','completed','cancelled'])
def test_legacy_states_do_not_restart_or_invent_ownership(status):
    with pytest.raises(RecordConflict):transition(record(status),None,parse(START),company=2,actor=17,now=NOW)

def test_no_direct_completion_no_restart_no_clock_reversal():
    with pytest.raises(RecordConflict):transition(record(),None,parse(CLOSE),company=2,actor=17,now=NOW)
    r=record();s,_=transition(r,None,parse(START),company=2,actor=17,now=NOW)
    with pytest.raises(RecordConflict):transition(r,s,parse(START),company=2,actor=17,now=NOW)
    with pytest.raises(RecordConflict):transition(r,s,parse(CLOSE),company=2,actor=17,now=NOW-timedelta(seconds=1))

@pytest.mark.parametrize('changes',[
    dict(completion_report=' '),dict(action_taken='x'*5001),dict(outcome='OK'),dict(cost=-1),dict(cost=float('inf')),
    dict(cost='2'),dict(cost=True),dict(downtime_minutes=1.5),dict(downtime_minutes=-1),dict(downtime_minutes=True),
    dict(downtime_minutes=2147483648),dict(expected_version=True),dict(completed_at=NOW.isoformat()),dict(actor_user_id=99),
])
def test_invalid_completion(changes):
    with pytest.raises(ValueError):parse(CLOSE|changes)

@pytest.mark.parametrize('changes',[dict(assignee_user_id=True),dict(assignee_user_id=0),dict(expected_version=False),dict(started_at=NOW.isoformat()),dict(company_id=3)])
def test_strict_start(changes):
    with pytest.raises(ValueError):parse(START|changes)

@pytest.mark.parametrize('outcome',['RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED'])
def test_completion_normalization_and_optional_amounts(outcome):
    c=parse(CLOSE|dict(outcome=outcome,cost=None,downtime_minutes=None,completion_report='  🔧\r\n'+('é'*4997)+'  '))
    assert c.cost is None and c.downtime_minutes is None and '\r' not in c.completion_report

def test_serialized_transaction_double_has_one_winner_and_one_event():
    # Exercises the state/version check under a synthetic row lock, not PostgreSQL locking.
    gate=Lock();r=record();state=None;events=[]
    def start():
        nonlocal state
        with gate:
            try:state,e=transition(r,state,parse(START),company=2,actor=17,now=NOW);events.append(e);return 'ok'
            except RecordConflict:return '409'
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(lambda _:start(),range(2)))
    assert sorted(results)==['409','ok'] and len(events)==1 and state.version==1

@pytest.mark.parametrize('failure',['flush','commit'])
def test_service_atomicity_double_rolls_back_status_state_and_history(monkeypatch,failure):
    from app.services import maintenance_execution as m
    storage=NS(record=record(),states=[],events=[]);db=Mock();db.scalar.side_effect=lambda stmt:storage.record if 'FROM maintenance_records' in str(stmt) else None
    db.add.side_effect=lambda x:storage.events.append(x) if type(x).__name__=='MaintenanceExecutionEvent' else storage.states.append(x)
    if failure=='flush':db.flush.side_effect=RuntimeError('audit failed')
    else:db.commit.side_effect=CallerForbidden()
    @contextmanager
    def authorized(**kwargs):
        assert kwargs['company_id']==2 and kwargs['maintenance_id']==8 and kwargs['permissions']==WRITE and kwargs['write']
        before=deepcopy(storage)
        try:yield db,NS(equipment_id=4)
        except Exception:storage.record,storage.states,storage.events=before.record,before.states,before.events;raise
    runtime=NS(sessions=NS(_locking='postgresql'),authorized_maintenance=authorized,clock=lambda:NOW,_caller=lambda *a:NS(identity=NS(user_id=17)))
    monkeypatch.setattr(m,'eligible',lambda *a:None)
    service=MaintenanceExecutionService(runtime);monkeypatch.setattr(service,'view',lambda *a:NS(version=1))
    with pytest.raises((CallerForbidden,CallerProviderUnavailable)):service.execute(reference='synthetic',company_id=2,maintenance_id=8,command=parse(START))
    assert storage.record.status=='planned' and storage.events==[] and storage.states==[]

def test_assignee_query_is_scoped_and_requires_actual_grants():
    from app.services.maintenance_execution import candidates,eligible
    sql=str(candidates(2));assert 'company_memberships.company_id' in sql and sql.count('EXISTS')==2
    db=Mock();db.execute.return_value.one_or_none.return_value=None
    with pytest.raises(CallerForbidden):eligible(db,2,99,'postgresql')

def test_migration_offline_is_additive_and_contains_atomicity_guards():
    from r102_execution_migrate import render
    sql=render();assert sql.count('CREATE TABLE public.')==2
    assert 'maintenance_execution_events' in sql and 'DEFERRABLE INITIALLY DEFERRED' in sql and 'uq_maintenance_execution_event_version' in sql
    assert 'UPDATE public.r102_recommendations' not in sql and 'INSERT INTO public.maintenance_records' not in sql
    assert 'fk_execution_assignee_user_id_company' in sql and 'GRANT' in sql


def test_business_versions_are_accepted_as_integers_then_conflict_409():
    command=parse(START|dict(expected_version=1))
    with pytest.raises(RecordConflict,match='VERSION'):transition(record(),None,command,company=2,actor=17,now=NOW)
    command=parse(CLOSE|dict(expected_version=0))
    with pytest.raises(RecordConflict,match='COMPLETE_REFUSED'):transition(record(),None,command,company=2,actor=17,now=NOW)

def test_eligible_reuses_existing_narrow_lock_functions_and_refuses_foreign_membership():
    from app.services.maintenance_execution import eligible
    db=Mock();first=Mock();first.one_or_none.return_value=NS(id=17,membership_id=4)
    user=Mock();user.scalar_one_or_none.return_value='active'
    members=Mock();members.mappings.return_value.all.return_value=[dict(id=4,user_id=17,company_id=3,state='active',role='technician')]
    db.execute.side_effect=[first,user,members]
    with pytest.raises(CallerForbidden):eligible(db,2,17,'b2b')
    assert 'b2b_lock.lock_user_v1' in str(db.execute.call_args_list[1].args[0])


def test_service_persists_both_transitions_and_history_in_isolated_sqlite(monkeypatch):
    # Real ORM persistence only. SQLite loses zones; restore the fixture's UTC
    # on load in this test only. PostgreSQL locks/triggers are NOT qualified here.
    from sqlalchemy import create_engine,select
    from sqlalchemy.orm import Session
    from app.models.maintenance_record import MaintenanceRecord
    from app.models.maintenance_execution import MaintenanceExecution,MaintenanceExecutionEvent,MaintenanceAssignment
    from app.services import maintenance_execution as module
    from sqlalchemy import event
    from sqlalchemy.orm.attributes import set_committed_value
    def utc_fixture(target,context):
        for name in ['started_at','completed_at','occurred_at']:
            value=getattr(target,name,None)
            if value is not None and value.tzinfo is None:set_committed_value(target,name,value.replace(tzinfo=timezone.utc))
    event.listen(MaintenanceExecution,'load',utc_fixture);event.listen(MaintenanceExecutionEvent,'load',utc_fixture)
    engine=create_engine('sqlite://')
    for model in [MaintenanceRecord,MaintenanceExecution,MaintenanceExecutionEvent,MaintenanceAssignment]:model.__table__.create(engine)
    with Session(engine) as db:
        db.add(MaintenanceRecord(id=8,equipment_id=4,title='SYNTHETIC ORM ONLY',maintenance_type='preventive',status='planned',priority='low'));db.commit()
    @contextmanager
    def authorized(**kwargs):
        assert kwargs['company_id']==2 and kwargs['maintenance_id']==8
        with Session(engine,autoflush=False,expire_on_commit=False) as db:
            yield db,NS(equipment_id=4)
    runtime=NS(sessions=NS(_locking='postgresql'),authorized_maintenance=authorized,clock=lambda:NOW,_caller=lambda *a:NS(identity=NS(user_id=17)))
    monkeypatch.setattr(module,'eligible',lambda *a:None);monkeypatch.setattr(module,'member_labels',lambda *a:{17:'operator@example.test'})
    service=MaintenanceExecutionService(runtime)
    service.execute(reference='test',company_id=2,maintenance_id=8,command=parse(dict(action='ASSIGN',expected_version=0,assignee_user_id=17)));
    first=service.execute(reference='test',company_id=2,maintenance_id=8,command=parse(START|dict(expected_assignment_version=1)));assert first.version==1 and len(first.events)==1
    closed=service.execute(reference='test',company_id=2,maintenance_id=8,command=parse(CLOSE));assert closed.status=='completed' and len(closed.events)==2
    result=service.execute(reference='test',company_id=2,maintenance_id=8);assert result.version==2 and result.outcome=='RESOLVED'
    with pytest.raises(RecordConflict):service.execute(reference='test',company_id=2,maintenance_id=8,command=parse(CLOSE))
    with Session(engine) as db:
        assert len(db.scalars(select(MaintenanceExecutionEvent)).all())==2
        assert db.get(MaintenanceRecord,8).action_taken==CLOSE['action_taken']
    engine.dispose()
    event.remove(MaintenanceExecution,'load',utc_fixture);event.remove(MaintenanceExecutionEvent,'load',utc_fixture)


@pytest.mark.parametrize('sqlstate',['23505','40001','40P01','55P03'])
def test_database_contention_and_unique_versions_are_409_not_retried(sqlstate):
    class Conflict(Exception):pass
    error=Conflict();error.orig=NS(sqlstate=sqlstate)
    @contextmanager
    def authorized(**kwargs):
        raise error
        yield
    runtime=NS(authorized_maintenance=authorized)
    with pytest.raises(RecordConflict,match='CONCURRENT_CHANGE'):
        MaintenanceExecutionService(runtime).execute(reference='test',company_id=2,maintenance_id=8,command=parse(START))


def test_response_event_normalizes_utc_and_rejects_naive_timestamp():
    from app.schemas.maintenance_execution import ExecutionEventRead
    fields=dict(version=1,action='START',from_status='planned',to_status='in_progress',actor_user_id=17,actor_label=None,payload=dict(assignee_user_id=17))
    value=ExecutionEventRead(**fields,occurred_at=NOW.astimezone(timezone(timedelta(hours=2))))
    assert value.model_dump(mode='json')['occurred_at']=='2026-12-08T12:00:00Z'
    with pytest.raises(ValueError):ExecutionEventRead(**fields,occurred_at=NOW.replace(tzinfo=None))


@pytest.mark.parametrize('locking',['postgresql','b2b'])
@pytest.mark.parametrize('case',['eligible','inactive','foreign','inactive_membership','reader','missing_grant','wrong_grant_role'])
def test_eligibility_uses_configured_identity_locks_and_fails_closed(locking,case):
    from app.services.maintenance_execution import eligible
    db=Mock();candidate=Mock();candidate.one_or_none.return_value=NS(id=17,membership_id=4)
    user=Mock();user.scalar_one_or_none.return_value='inactive' if case=='inactive' else 'active'
    member=dict(id=4,user_id=17,company_id=3 if case=='foreign' else 2,
        state='inactive' if case=='inactive_membership' else 'active',role='reader' if case=='reader' else 'technician')
    members=Mock();members.mappings.return_value.all.return_value=[member]
    grants=Mock();grants.mappings.return_value.all.return_value=[dict(permission=p.value,role='reader' if case=='wrong_grant_role' else 'technician') for p in WRITE]
    if case=='missing_grant':grants.mappings.return_value.all.return_value.pop()
    db.execute.side_effect=[candidate,user,members,grants]
    if case=='eligible':eligible(db,2,17,locking)
    else:
        with pytest.raises(CallerForbidden):eligible(db,2,17,locking)
    queries=[str(call.args[0]) for call in db.execute.call_args_list[1:]]
    if locking=='postgresql':
        assert all('b2b_lock' not in q for q in queries)
        assert 'public.local_users' in queries[0] and 'FOR UPDATE' in queries[0]
        if len(queries)>1:assert 'FOR SHARE' in queries[1]
        if len(queries)>2:assert 'FOR SHARE OF p' in queries[2]
    else:assert all('b2b_lock.lock_' in q for q in queries)


def test_unknown_eligibility_mode_never_queries_or_falls_back():
    from app.services.maintenance_execution import eligible
    db=Mock()
    with pytest.raises(CallerProviderUnavailable):eligible(db,2,17,'unknown')
    db.execute.assert_not_called()


def test_identity_resolution_error_rolls_back_and_is_unavailable():
    db=Mock();db.scalar.side_effect=[record(),None]
    db.execute.side_effect=RuntimeError('identity resolution unavailable')
    rolled_back=[]
    @contextmanager
    def authorized(**kwargs):
        try:yield db,NS(equipment_id=4)
        except Exception:rolled_back.append(True);raise
    runtime=NS(sessions=NS(_locking='postgresql'),authorized_maintenance=authorized,clock=lambda:NOW,_caller=lambda *a:NS(identity=NS(user_id=17)))
    with pytest.raises(CallerProviderUnavailable):
        MaintenanceExecutionService(runtime).execute(reference='test',company_id=2,maintenance_id=8,command=parse(START))
    assert rolled_back==[True]
    db.add.assert_not_called();db.commit.assert_not_called()


def test_unresolved_completion_keeps_explicit_outcome_in_state_and_event():
    r=record();state,_=transition(r,None,parse(START),company=2,actor=17,now=NOW)
    state,event=transition(r,state,parse(CLOSE|dict(outcome='UNRESOLVED')),company=2,actor=29,now=NOW+timedelta(minutes=2))
    assert r.status=='completed' and state.outcome=='UNRESOLVED'
    assert event.payload['outcome']=='UNRESOLVED' and event.to_status=='completed'
    assert state.completion_report==CLOSE['completion_report'] and state.version==2
