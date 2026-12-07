"""Offline business transactions and PostgreSQL statements; no live DEV access."""
from copy import deepcopy
import pytest
from p101_integration.test_r102_tracking import tracking_case, run, COMMAND, NOW
from app.schemas.r102_tracking import TrackingCommand, TrackingRead
from app.services.r102_history import RecordConflict
from app.core.caller_session import CallerForbidden


def command(action='CONFIRM_ACTION',version=0,comment=None):
    return TrackingCommand(action=action,expected_version=version,comment=comment)


@pytest.mark.parametrize('action,target',[('CONFIRM_ACTION','ACTION_REQUIRED'),('REJECT','REJECTED')])
@pytest.mark.parametrize('under_review',[False,True])
def test_decide_from_both_nonterminal_states_preserves_first_owner(tracking_case,action,target,under_review):
    c=tracking_case;snapshot=deepcopy(c.state.snapshot)
    if under_review:
        first=run(c,COMMAND);first_event=deepcopy(first.events[0]);c.state.actor=23
    result=run(c,command(action,int(under_review),'  Justification de recette\r\navec verification  '))
    assert result.status==target and result.version==1+int(under_review)
    assert result.owner_user_id==17 and result.taken_at==NOW
    assert result.events[-1].actor_user_id==(23 if under_review else 17)
    assert result.events[-1].comment=='Justification de recette\navec verification'
    assert result.events[-1].from_status==('UNDER_REVIEW' if under_review else 'PENDING')
    assert len(result.events)==result.version and c.state.snapshot==snapshot
    if under_review:assert result.events[0]==first_event
    assert run(c)==result


@pytest.mark.parametrize('action',['CONFIRM_ACTION','REJECT'])
@pytest.mark.parametrize('next_action',['CONFIRM_ACTION','REJECT','TAKE_OWNERSHIP'])
def test_terminal_states_never_reopen(tracking_case,action,next_action):
    c=tracking_case;first=run(c,command(action,0,'motif valide'));before=deepcopy(c.state.events)
    with pytest.raises(RecordConflict):run(c,command(next_action,1,None if next_action=='TAKE_OWNERSHIP' else 'autre motif'))
    assert c.state.commits==1 and c.state.events==before and run(c)==first


@pytest.mark.parametrize('text',[None,'','   ','\n\t\r','\u00a0\u2003\ufeff'])
def test_rejection_requires_normalized_nonempty_justification(text):
    with pytest.raises(ValueError):command('REJECT',0,text)


@pytest.mark.parametrize('text',['x'*501,'\U0001f527'*501,123,'bad\x00text','bad\x1ctext'])
def test_comment_length_type_and_controls(text):
    with pytest.raises(ValueError):command(comment=text)


def test_normalization_optional_comment_and_unicode_limit():
    assert command(comment=' \u00a0\ufeff ').comment is None
    assert command('REJECT',comment=' \u0085 motif \u00a0').comment=='motif'
    assert command(comment='\U0001f527'*500).comment=='\U0001f527'*500
    assert command(comment='a\rb\r\nc').comment=='a\nb\nc'


@pytest.mark.parametrize('fault',['fail_event','fail_commit','fail_cas'])
def test_existing_state_event_and_owner_survive_failed_decision(tracking_case,fault):
    c=tracking_case;first=run(c,COMMAND);setattr(c.state,fault,True)
    with pytest.raises((RuntimeError,CallerForbidden,RecordConflict)):run(c,command(version=1,comment='motif'))
    assert c.state.commits==1 and run(c)==first


@pytest.mark.parametrize('under_review,version',[(False,1),(False,2),(True,0),(True,2)])
def test_optimistic_version_conflicts_without_event(tracking_case,under_review,version):
    c=tracking_case
    if under_review:run(c,COMMAND)
    count=len(c.state.events)
    with pytest.raises(RecordConflict,match='VERSION_CONFLICT'):run(c,command(version=version))
    assert len(c.state.events)==count


def test_decision_requires_maintenance_permission_and_company_scope(tracking_case):
    c=tracking_case;c.state.permission={p for p in c.state.permission if p.value!='maintenance:write'}
    with pytest.raises(CallerForbidden):run(c,command())
    assert c.state.commits==0


@pytest.mark.parametrize('scope',[dict(company_id=3),dict(equipment_id=999),dict(record_id=999)])
def test_decisions_never_cross_scope(tracking_case,scope):
    with pytest.raises((CallerForbidden,LookupError)):run(tracking_case,command(),**scope)
    assert tracking_case.state.commits==0


def test_legacy_event_json_and_corrupted_history_fail_closed(tracking_case):
    c=tracking_case;first=run(c,COMMAND)
    assert 'comment' not in first.model_dump(mode='json')['events'][0]
    result=run(c,command('REJECT',1,'motif'))
    invalid=result.model_dump();invalid['events'][1]['from_status']='PENDING'
    with pytest.raises(ValueError):TrackingRead.model_validate(invalid)


def test_migration_is_minimal_offline_and_preserves_event_and_snapshot_immutability():
    from r102_decisions_migrate import render
    sql=render()
    assert 'CREATE TABLE' not in sql and 'ADD COLUMN comment TEXT' in sql
    assert 'GRANT UPDATE(status,version)' in sql and 'GRANT UPDATE ON' not in sql
    assert 'AFTER INSERT OR UPDATE' in sql and 'DEFERRABLE INITIALLY DEFERRED' in sql
    assert 'R102_TRACKING_TRANSITION_REFUSED' in sql and 'r102_normalize_comment' in sql
    assert 'UPDATE public.r102_recommendations' not in sql
    assert 'DROP TRIGGER r102_immutable ON public.r102_recommendation_events' not in sql
    assert 'CREATE OR REPLACE FUNCTION public.r102_immutable' not in sql
    assert "version_num='r102_0003_decisions'" in sql
