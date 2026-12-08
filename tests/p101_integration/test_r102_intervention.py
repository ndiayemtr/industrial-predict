"""Isolated business transaction doubles; no DEV or PostgreSQL concurrency claims."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime,timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from app.services import r102_intervention as module
from app.schemas.r102_intervention import InterventionCreate
from app.services.r102_history import RecordConflict
from app.core.caller_session import CallerForbidden,CallerProviderUnavailable

NOW=datetime(2026,12,8,8,tzinfo=timezone.utc)
BODY=dict(expected_tracking_version=1,title='Vérifier le refroidissement',maintenance_type='preventive',priority='low',description=None,planned_at=None)


@pytest.fixture
def case(monkeypatch):
    state=NS(status='ACTION_REQUIRED',version=1,linked=None,maintenance=[],commits=0,allowed=True,
        fail_writer=False,fail_commit=False,actor=17,record=True,statements=[])
    db=Mock()
    def execute(statement):
        state.statements.append(statement);result=Mock();sql=str(statement)
        if 'r102_maintenance_links' in sql:result.one_or_none.return_value=state.linked
        else:
            params=statement.compile().params
            found=state.record and params.get('id_1')==1 and params.get('company_id_1')==2 and params.get('equipment_id_1')==4
            result.one_or_none.return_value=NS(id=1,company_id=2,equipment_id=4,synthetic=True) if found else None
        return result
    db.execute.side_effect=execute
    db.scalar.side_effect=lambda statement:None if state.status=='PENDING' else NS(status=state.status,version=state.version)
    def commit():
        if state.fail_commit:raise CallerForbidden()
        state.commits+=1
    db.commit.side_effect=commit
    @contextmanager
    def authorized(**args):
        if not state.allowed or args['equipment_id']!=4:raise CallerForbidden()
        assert tuple(args['permissions'])==(module.WRITE if args['write'] else module.READ)
        before=deepcopy((state.linked,state.maintenance))
        try:yield db,NS(company_id=2)
        except Exception:state.linked,state.maintenance=before;raise
    def writer(db,reference,company,record,command):
        maintenance=NS(id=71,title=command.title,maintenance_type=command.maintenance_type,
            priority=command.priority,status='planned',planned_at=command.planned_at)
        state.maintenance.append(maintenance)
        if state.fail_writer:raise RuntimeError('Audit insertion failed')
        state.linked=(NS(created_by_user_id=state.actor,created_at=NOW),maintenance)
        return maintenance.id
    runtime=NS(authorized_equipment=authorized,clock=lambda:NOW,_caller=lambda *args:NS(identity=NS(user_id=state.actor)))
    monkeypatch.setattr(module,'member_labels',lambda *args:{17:'actor@example.test'})
    return NS(state=state,db=db,service=module.R102InterventionService(runtime,writer=writer))


def run(case,command=None,**scope):return case.service.execute(**(dict(reference='isolated',company_id=2,equipment_id=4,record_id=1,command=command)|scope))


def test_explicit_creation_reuses_maintenance_and_keeps_decision_version(case):
    result=run(case,InterventionCreate(**BODY))
    assert result.intervention.maintenance_id==71 and result.intervention.status=='planned'
    assert result.intervention.created_by_user_id==17 and result.intervention.creator_label=='actor@example.test'
    assert result.source_synthetic is True and result.decision_status=='ACTION_REQUIRED' and result.tracking_version==1
    assert case.state.commits==1 and len(case.state.maintenance)==1
    assert run(case)==result
    with pytest.raises(RecordConflict,match='EXISTS'):run(case,InterventionCreate(**BODY))
    assert len(case.state.maintenance)==1 and case.state.commits==1


@pytest.mark.parametrize('status',['PENDING','UNDER_REVIEW','REJECTED'])
def test_incompatible_decisions_never_call_writer(case,status):
    case.state.status=status
    with pytest.raises(RecordConflict,match='ACTION_REQUIRED'):run(case,InterventionCreate(**BODY))
    assert not case.state.maintenance and case.state.commits==0


def test_stale_version_and_denied_permission_do_not_create(case):
    with pytest.raises(RecordConflict,match='VERSION'):run(case,InterventionCreate(**(BODY|dict(expected_tracking_version=2))))
    case.state.allowed=False
    with pytest.raises(CallerForbidden):run(case,InterventionCreate(**BODY))
    assert not case.state.maintenance and not case.state.statements[1:]


@pytest.mark.parametrize('scope',[dict(company_id=3),dict(equipment_id=99),dict(record_id=99)])
def test_cross_company_equipment_and_record_never_create(case,scope):
    with pytest.raises((CallerForbidden,LookupError)):run(case,InterventionCreate(**BODY),**scope)
    assert not case.state.maintenance and case.state.commits==0


@pytest.mark.parametrize('failure',['fail_writer','fail_commit'])
def test_maintenance_and_immutable_audit_roll_back_together(case,failure):
    setattr(case.state,failure,True)
    with pytest.raises((CallerProviderUnavailable,CallerForbidden)):run(case,InterventionCreate(**BODY))
    assert not case.state.maintenance and case.state.linked is None and case.state.commits==0


def test_other_authorized_actor_can_create_without_changing_owner(case):
    case.state.actor=23
    result=run(case,InterventionCreate(**BODY))
    assert result.intervention.created_by_user_id==23 and result.intervention.creator_label is None
    assert case.state.status=='ACTION_REQUIRED' and case.state.version==1


@pytest.mark.parametrize('changes',[
    dict(title=' '),dict(title='x'*256),dict(title='line\nbreak'),dict(description='x'*2001),
    dict(priority='urgent'),dict(maintenance_type='repair'),dict(expected_tracking_version=True),
    dict(expected_tracking_version=0),dict(planned_at='2026-12-08T08:00:00'),dict(actor_user_id=1),
    dict(equipment_id=4),dict(status='completed'),dict(started_at='2026-12-08T08:00:00Z'),
])
def test_strict_creation_request(changes):
    with pytest.raises(ValueError):InterventionCreate.model_validate(BODY|changes)


def test_normalization_unicode_timezone_and_explicit_priority():
    value=InterventionCreate(**(BODY|dict(title='  '+('🔧'*255)+' ',description=' \ufeffmotif\r\nsuite ',planned_at='2026-12-08T10:00:00+02:00')))
    assert len(value.title)==255 and value.description=='motif\nsuite' and value.planned_at.hour==8
    with pytest.raises(ValueError):InterventionCreate.model_validate({k:v for k,v in BODY.items() if k!='priority'})


def test_offline_migration_contains_only_link_and_bounded_writer():
    from r102_intervention_migrate import render
    sql=render()
    assert sql.count('CREATE TABLE public.')==1 and 'r102_maintenance_links' in sql
    assert 'SECURITY DEFINER SET search_path=pg_catalog,pg_temp' in sql
    assert 'FOR UPDATE' in sql and 'R102_INTERVENTION_EXISTS' in sql and "tracking.status<>'ACTION_REQUIRED'" in sql
    assert 'GRANT INSERT' not in sql and 'GRANT UPDATE' not in sql and 'GRANT DELETE' not in sql
    assert 'GRANT EXECUTE' in sql and 'r102_immutable' in sql
    assert 'UPDATE public.r102_recommendations' not in sql and 'UPDATE public.r102_recommendation_tracking' not in sql
    assert 'CREATE TRIGGER r102_intervention_equipment_guard' in sql and 'creation_payload' in sql
