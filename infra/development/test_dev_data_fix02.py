"""Targeted assignment/execution tests in a disposable schema on the same PostgreSQL."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace as NS
from concurrent.futures import ThreadPoolExecutor
import sys
import pytest
from sqlalchemy import text,select,event
from sqlalchemy.orm import Session

sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'backend'),str(Path(__file__).resolve().parent)]
from test_dev_data_01 import database
from app.models import Site,Equipment,MaintenanceRecord
from app.models.professional_account import LocalUserRecord,MembershipRecord,MembershipPermissionRecord
from app.models.maintenance_execution import MaintenanceAssignment,MaintenanceExecution,MaintenanceExecutionEvent
from app.schemas.maintenance_execution import AssignExecution,StartExecution,CompleteExecution
from app.services import maintenance_execution as module
from app.core.caller_session import CallerForbidden
from app.services.r102_history import RecordConflict

NOW=datetime(2026,12,31,12,tzinfo=timezone.utc)


@pytest.fixture
def fixture(database,monkeypatch):
    engine,schema=database
    root=Path(__file__).resolve().parents[2]
    with engine.begin() as c:
        c.exec_driver_sql(f'SET LOCAL search_path TO {schema},pg_catalog')
        c.exec_driver_sql('SET LOCAL ROLE ui47_migrator')
        c.exec_driver_sql(f'DROP TABLE {schema}.maintenance_assignments')
        sql=(root/'backend/r102_migrations/r102_0001.review.sql').read_text(encoding='utf-8')
        immutable=sql.split('CREATE FUNCTION public.r102_immutable()',1)[1].split('CREATE TRIGGER r102_immutable',1)[0]
        c.exec_driver_sql(('CREATE FUNCTION public.r102_immutable()'+immutable).replace('public.',schema+'.'))
        c.exec_driver_sql((root/'backend/r102_migrations/dev_data_01_fix_02.sql').read_text(encoding='utf-8').replace('public.',schema+'.'),execution_options={'no_parameters':True})
        c.exec_driver_sql(f'ALTER TABLE {schema}.maintenance_execution_events ALTER COLUMN payload TYPE jsonb USING payload::jsonb')
        normalizer=c.exec_driver_sql("SELECT pg_get_functiondef('public.r102_normalize_comment(text)'::regprocedure)").scalar_one()
        c.exec_driver_sql(normalizer.replace('public.',schema+'.'),execution_options={'no_parameters':True})
        # Same execution transaction guards as installed DEV.
        c.exec_driver_sql((root/'backend/r102_migrations/r102_0005_execution.sql').read_text(encoding='utf-8').replace('public.',schema+'.'),execution_options={'no_parameters':True})
    with Session(engine) as db:
        db.add_all([Site(id=1,company_id=1,name='SYNTHETIC A',code='FIX02-A'),Site(id=2,company_id=2,name='SYNTHETIC B',code='FIX02-B')]);db.flush()
        db.add_all([Equipment(id=1,site_id=1,name='SYNTHETIC A',code='FIX02-A',equipment_type='pump'),Equipment(id=2,site_id=2,name='SYNTHETIC B',code='FIX02-B',equipment_type='pump')]);db.flush()
        for uid,company,role,permissions in ((1,1,'company_admin',['assets:read','maintenance:write','maintenance:assign']),
                (2,1,'technician',['assets:read','maintenance:write']),(3,1,'technician',['assets:read','maintenance:write']),
                (4,1,'reader',['assets:read']),(5,1,'reader',[]),(6,2,'technician',['assets:read','maintenance:write'])):
            db.add(LocalUserRecord(id=uid,state='active'));db.flush()
            db.add(MembershipRecord(id=uid,user_id=uid,company_id=company,state='active',role=role));db.flush()
            db.add_all([MembershipPermissionRecord(membership_id=uid,role=role,permission=p) for p in permissions])
        db.add_all([MaintenanceRecord(id=i,equipment_id=1,title='SYNTHETIC FIX02',maintenance_type='preventive',status='planned',priority='low') for i in (1,2,3)])
        db.commit()
    original=module.eligible
    class Scoped:
        def __init__(self,db):self.db=db
        def execute(self,statement,*args,**kwargs):
            if isinstance(statement,type(text(''))):statement=text(str(statement).replace('public.',schema+'.'))
            return self.db.execute(statement,*args,**kwargs)
    monkeypatch.setattr(module,'eligible',lambda db,c,u,locking:original(Scoped(db),c,u,'postgresql'))
    monkeypatch.setattr(module,'member_labels',lambda *args:{})
    fault=NS(commit=False)
    @contextmanager
    def authorized(*,reference,company_id,maintenance_id,permissions,write=False):
        with Session(engine,expire_on_commit=False,autoflush=False) as db:
            db.execute(text(f'SET LOCAL search_path TO {schema},pg_catalog'))
            def check():
                member=db.scalar(select(MembershipRecord).where(MembershipRecord.user_id==reference,MembershipRecord.company_id==company_id,MembershipRecord.state=='active'))
                grants=set(db.scalars(select(MembershipPermissionRecord.permission).where(MembershipPermissionRecord.membership_id==member.id))) if member else set()
                if not {p.value for p in permissions}<=grants:raise CallerForbidden()
            check()
            row=db.scalar(select(MaintenanceRecord).join(Equipment,Equipment.id==MaintenanceRecord.equipment_id).join(Site,Site.id==Equipment.site_id).where(MaintenanceRecord.id==maintenance_id,Site.company_id==company_id))
            if row is None:raise LookupError()
            def before_commit(session):
                check()
                if fault.commit:raise RuntimeError('isolated commit refusal')
            if write:event.listen(db,'before_commit',before_commit)
            yield db,NS(equipment_id=row.equipment_id)
    runtime=NS(sessions=NS(_locking='postgresql'),authorized_maintenance=authorized,clock=lambda:NOW,_caller=lambda db,r,t:NS(identity=NS(user_id=r)))
    service=module.MaintenanceExecutionService(runtime)
    def call(user,command=None,mid=1,company=1,page=None):return service.execute(reference=user,company_id=company,maintenance_id=mid,command=command,page=page)
    return NS(engine=engine,schema=schema,call=call,fault=fault)


def assign(version=0,user=2):return AssignExecution(action='ASSIGN',expected_version=version,assignee_user_id=user)
def start(user=2,version=1):return StartExecution(action='START',expected_version=0,assignee_user_id=user,expected_assignment_version=version)
def complete():return CompleteExecution(action='COMPLETE',expected_version=1,completion_report='SYNTHETIC contrôle',action_taken='SYNTHETIC inspection',outcome='UNRESOLVED',cost=0,downtime_minutes=0)


def test_assignment_own_execution_and_foreign_denials(fixture):
    f=fixture
    for user in (2,3,4,5,6):
        with pytest.raises((CallerForbidden,LookupError)):f.call(user,assign())
        with pytest.raises((CallerForbidden,LookupError)):f.call(user,page=1)
    with pytest.raises(CallerForbidden):f.call(1,assign(user=6))
    with pytest.raises(CallerForbidden):f.call(2,start())
    a=f.call(1,assign());assert a.status=='planned' and not a.managed and a.assignments[-1].version==1
    with pytest.raises(CallerForbidden):f.call(3,start(user=3))
    with pytest.raises(RecordConflict):f.call(2,start(version=2))
    v=f.call(2,start());assert v.started_by_user_id==v.assignee_user_id==2
    with pytest.raises(RecordConflict):f.call(1,assign(version=1,user=3))
    with pytest.raises(CallerForbidden):f.call(3,complete())
    v=f.call(2,complete());assert v.status=='completed' and v.completed_by_user_id==2 and len(v.events)==2
    with pytest.raises(RecordConflict):f.call(2,complete())


def test_concurrent_assignment_has_one_winner_and_no_partial_execution(fixture):
    f=fixture
    def attempt(user):
        try:f.call(1,assign(user=user));return 'ok'
        except RecordConflict:return 'conflict'
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(attempt,(2,3)))
    assert sorted(results)==['conflict','ok']
    v=f.call(1);assert len(v.assignments)==1 and not v.managed and v.events==[]
    f.call(1,assign(version=1,user=3))
    with pytest.raises(CallerForbidden):f.call(2,start())
    def launch(_):
        try:f.call(3,start(user=3,version=2));return 'ok'
        except RecordConflict:return 'conflict'
    with ThreadPoolExecutor(2) as pool:assert sorted(pool.map(launch,(1,2)))==['conflict','ok']
    with pytest.raises(CallerForbidden):f.call(2,complete())


def test_sql_constraints_immutable_history_and_transaction_rollback(fixture):
    f=fixture;f.call(1,assign())
    with pytest.raises(Exception):
        with f.engine.begin() as c:c.exec_driver_sql(f'UPDATE {f.schema}.maintenance_assignments SET assignee_user_id=3')
    with pytest.raises(Exception):
        with f.engine.begin() as c:c.exec_driver_sql(f"INSERT INTO {f.schema}.membership_permissions VALUES (2,'maintenance:assign','technician')")
    f.fault.commit=True
    with pytest.raises(module.CallerProviderUnavailable):f.call(2,start())
    f.fault.commit=False
    v=f.call(2);assert v.status=='planned' and not v.managed and not v.events
    with Session(f.engine) as db:
        assert db.get(MaintenanceRecord,2).title=='SYNTHETIC FIX02'
        assert len(db.scalars(select(MaintenanceAssignment)).all())==1
        assert not db.scalars(select(MaintenanceExecution)).all()
