"""Transaction/statement doubles only: no PostgreSQL concurrency claim."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from sqlalchemy.dialects.postgresql.dml import Insert
from sqlalchemy.sql.dml import Update
from app.core.authorization import VerifiedIdentity, AccountState, CompanyMembership, MembershipState, Role
from app.core.caller_session import CallerForbidden
from app.b2b_runtime import B2BRouteRuntime
from app.schemas.r102_tracking import TakeOwnership, TrackingRead
from app.services.r102_tracking import R102TrackingService, WRITE
from app.services.r102_history import RecordConflict

NOW = datetime(2026, 12, 5, 14, tzinfo=timezone.utc)
COMMAND = TakeOwnership(action='TAKE_OWNERSHIP', expected_version=0)


@pytest.fixture
def tracking_case():
    state = NS(row=None, events=[], commits=0, permission=set(WRITE), company=2, actor=17,
        fail_event=False, fail_commit=False, statements=[], snapshot={'immutable': 'synthetic R102 fixture'})
    def caller():
        identity = VerifiedIdentity(state.actor, 'https://issuer.example', 'isolated-test', AccountState.ACTIVE)
        return NS(identity=identity, memberships=(CompanyMembership(state.actor, state.company,
            MembershipState.ACTIVE, Role.COMPANY_ADMIN, frozenset(state.permission)),))
    db = Mock()
    def execute(statement):
        state.statements.append(statement)
        params = statement.compile().params
        result = Mock()
        if isinstance(statement, Insert):
            if statement.table.name == 'r102_recommendation_tracking':
                assert 'ON CONFLICT (recommendation_id) DO NOTHING' in str(statement)
                created = state.row is None
                if created:
                    state.row = NS(**params)
                result.scalar_one_or_none.return_value = 1 if created else None
            else:
                assert statement.table.name == 'r102_recommendation_events'
                if state.fail_event:
                    raise RuntimeError('event unavailable')
                state.events.append(NS(**(params | {'id': 1})))
                state.events[-1].id=len(state.events)
        elif isinstance(statement, Update):
            assert statement.table.name=='r102_recommendation_tracking'
            if state.row and state.row.status=='UNDER_REVIEW' and state.row.version==params['version_1'] and not getattr(state,'fail_cas',False):
                state.row.status=params['status'];state.row.version=params['version']
                result.scalar_one_or_none.return_value=1
            else:result.scalar_one_or_none.return_value=None
        elif 'identity_user_id' in str(statement):
            result.mappings.return_value.all.return_value = getattr(state, 'identities', [])
        else:
            found = (params.get('id_1') == 1 and params.get('company_id_1') == 2
                and params.get('equipment_id_1') == 4)
            result.one_or_none.return_value = NS(id=1, company_id=2, equipment_id=4) if found else None
        return result
    db.execute.side_effect = execute
    db.scalar.side_effect = lambda statement: state.row
    db.scalars.return_value.all.side_effect = lambda: state.events
    def commit():
        if state.fail_commit:
            raise CallerForbidden()
        state.commits += 1
    db.commit.side_effect = commit
    @contextmanager
    def authorized(*, reference, equipment_id, permissions, write=False):
        if equipment_id != 4 or not B2BRouteRuntime._allowed(caller(), 2, permissions):
            raise CallerForbidden()
        before = deepcopy((state.row, state.events))
        try:
            yield db, NS(id=4, company_id=2)
        except Exception:
            state.row, state.events = before
            raise
    runtime = NS(authorized_equipment=authorized, clock=lambda: NOW, _caller=lambda *a: caller())
    return NS(state=state, db=db, service=R102TrackingService(runtime))


def run(c, command=None, **scope):
    return c.service.execute(**(dict(reference='isolated', company_id=2, equipment_id=4,
        record_id=1, command=command) | scope))


def test_pending_is_logical_without_any_insert_or_commit(tracking_case):
    c=tracking_case; result=run(c)
    assert result.status=='PENDING' and result.version==0
    assert result.owner_user_id is None and result.taken_at is None and result.events==[]
    assert c.state.commits==0 and not any(isinstance(s,Insert) for s in c.state.statements)
    c.db.scalars.assert_not_called()  # No second read racing with a newly committed tracking row.


def test_transition_persists_responsible_and_chronological_event_atomically(tracking_case):
    c=tracking_case; before=deepcopy(c.state.snapshot); result=run(c,COMMAND)
    assert result.status=='UNDER_REVIEW' and result.version==1
    assert result.owner_user_id==17 and result.taken_at==NOW
    assert result.events[0].actor_user_id==17 and result.events[0].occurred_at==NOW
    assert result.events[0].from_status=='PENDING' and result.events[0].action=='TAKE_OWNERSHIP'
    assert c.state.commits==1 and run(c)==result and c.state.snapshot==before
    assert not any(str(s).startswith(('UPDATE','DELETE')) for s in c.state.statements)


@pytest.mark.parametrize('permission',WRITE)
def test_each_required_grant_is_checked_before_storage(tracking_case,permission):
    c=tracking_case;c.state.permission.remove(permission)
    with pytest.raises(CallerForbidden):run(c,COMMAND)
    assert not c.state.statements and c.state.commits==0


def test_reader_can_consult_but_not_take_ownership(tracking_case):
    c=tracking_case;c.state.permission.remove(next(p for p in WRITE if p.value=='maintenance:write'))
    assert run(c).status=='PENDING'
    with pytest.raises(CallerForbidden):run(c,COMMAND)


@pytest.mark.parametrize('scope',[dict(company_id=3),dict(equipment_id=999),dict(record_id=999)])
def test_foreign_scopes_and_missing_recommendation_never_write(tracking_case,scope):
    c=tracking_case
    with pytest.raises((CallerForbidden,LookupError)):run(c,COMMAND,**scope)
    assert c.state.commits==0 and c.state.row is None


def test_duplicate_and_concurrent_loser_cannot_overwrite_owner(tracking_case):
    c=tracking_case; first=run(c,COMMAND); preserved=deepcopy(c.state.row)
    # Simulates the unique-key winner already visible to a losing INSERT.
    with pytest.raises(RecordConflict,match='ALREADY_UNDER_REVIEW'):run(c,COMMAND)
    assert c.state.row.__dict__==preserved.__dict__ and len(c.state.events)==1 and c.state.commits==1
    assert run(c)==first


@pytest.mark.parametrize('version',[1,2,2147483647])
def test_stale_versions_are_409_conflicts_without_insert(tracking_case,version):
    c=tracking_case
    with pytest.raises(RecordConflict,match='VERSION_CONFLICT'):run(c,COMMAND.model_copy(update={'expected_version':version}))
    assert c.state.row is None and c.state.events==[] and c.state.commits==0


@pytest.mark.parametrize('failure',['fail_event','fail_commit'])
def test_no_half_transition_survives_event_failure_or_commit_refusal(tracking_case,failure):
    c=tracking_case;setattr(c.state,failure,True)
    with pytest.raises((RuntimeError,CallerForbidden)):run(c,COMMAND)
    assert c.state.row is None and c.state.events==[] and c.state.commits==0


@pytest.mark.parametrize('body',[
    {'action':'ACTION_REQUIRED','expected_version':0}, {'action':'TAKE_OWNERSHIP','expected_version':True},
    {'action':'TAKE_OWNERSHIP','expected_version':-1}, {'action':'TAKE_OWNERSHIP','expected_version':0,'owner_user_id':4},
])
def test_command_never_accepts_final_decisions_or_client_identity(body):
    with pytest.raises(ValueError):TakeOwnership.model_validate(body)


def test_incomplete_event_projection_is_never_a_success(tracking_case):
    c=tracking_case;run(c,COMMAND);c.state.events=[]
    with pytest.raises(ValueError):run(c)


def test_offline_migration_adds_only_tracking_and_events_with_retention_guards():
    from r102_tracking_migrate import render
    from r102_migrate import configuration
    from alembic.script import ScriptDirectory
    sql=render()
    assert ScriptDirectory.from_config(configuration()).get_heads()==['r102_0006_effectiveness']
    assert sql.count('CREATE TABLE public.')==2
    assert 'DEFERRABLE INITIALLY DEFERRED' in sql and 'r102_event_matches' in sql
    assert 'uq_r102_event_version UNIQUE' in sql and 'BEFORE UPDATE OR DELETE' in sql
    assert 'UPDATE public.r102_alembic_version' in sql
    assert 'ALTER TABLE public.r102_recommendations' not in sql and 'CREATE TABLE public.r102_recommendations' not in sql
    assert 'UPDATE public.r102_recommendations' not in sql and 'GRANT SELECT, INSERT' in sql
    assert 'GRANT UPDATE' not in sql and 'GRANT DELETE' not in sql
