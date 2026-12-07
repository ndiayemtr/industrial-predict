"""Scoped identity projection only; ephemeral in-memory SQL, no DEV writes."""
from unittest.mock import Mock
import pytest
from sqlalchemy import create_engine, event
from app.services.r102_tracking import identity_label, display_identities
from app.schemas.r102_tracking import TrackingRead
from p101_integration.test_r102_tracking import tracking_case, run, COMMAND


@pytest.mark.parametrize('values,expected',[
    (dict(first_name=' Ada ',last_name=' Lovelace ',full_name='Other',email='hidden@example.test'),'Ada Lovelace'),
    (dict(first_name='Ada',last_name=' ',full_name='Ada Lovelace',email='hidden@example.test'),'Ada Lovelace'),
    (dict(first_name=' ',last_name=None,full_name=' Grace   Hopper ',email='hidden@example.test'),'Grace Hopper'),
    (dict(full_name=' \t ',email=' person@example.test '),'person@example.test'),
    (dict(first_name=None,email=' '),None),
])
def test_display_priority_and_empty_values(values,expected):
    assert identity_label(**values)==expected


def test_real_scoped_query_batches_participants_and_never_selects_secret_columns():
    # Narrow SQL unit test, unrelated to the thirteen historical SQLite integrations.
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.exec_driver_sql('CREATE TABLE local_users(id integer primary key,state text)')
        c.exec_driver_sql('CREATE TABLE company_memberships(user_id integer,company_id integer,state text)')
        c.exec_driver_sql('CREATE TABLE local_credentials(user_id integer primary key,email text)')
        for i in range(1,8):c.exec_driver_sql('INSERT INTO local_users VALUES (?,?)',(i,'suspended' if i==5 else 'active'))
        for i in range(1,8):c.exec_driver_sql('INSERT INTO company_memberships VALUES (?,?,?)',(i,3 if i==4 else 2,'inactive' if i==3 else 'active'))
        for i in range(1,7):c.exec_driver_sql('INSERT INTO local_credentials VALUES (?,?)',(i,' ' if i==6 else f'person{i}@example.test'))
        statements=[]
        event.listen(engine,'before_cursor_execute',lambda conn,cursor,statement,*args:statements.append(statement))
        result=display_identities(c,2,set(range(1,8)))
        assert result==[dict(user_id=1,label='person1@example.test'),dict(user_id=2,label='person2@example.test')]
        assert len(statements)==1
        assert 'password_hash' not in statements[0] and 'credential_id' not in statements[0]
        assert display_identities(c,3,{1,2})==[]
        statements.clear();assert display_identities(c,2,set())==[];assert not statements
    engine.dispose()


def test_same_tracking_contract_resolves_owner_and_distinct_actor_once_per_projection(tracking_case):
    from app.schemas.r102_tracking import TrackingCommand
    c=tracking_case
    c.state.identities=[dict(identity_user_id=17,email='owner@example.test')]
    first=run(c,COMMAND)
    assert first.identities[0].label=='owner@example.test'
    c.state.actor=23
    c.state.identities.append(dict(identity_user_id=23,email='decider@example.test'))
    before=len(c.state.statements)
    result=run(c,TrackingCommand(action='CONFIRM_ACTION',expected_version=1))
    assert result.owner_user_id==17 and result.events[-1].actor_user_id==23
    assert [item.user_id for item in result.identities]==[17,23]
    assert sum('identity_user_id' in str(s) for s in c.state.statements[before:])==1
    assert c.state.snapshot=={'immutable':'synthetic R102 fixture'}


@pytest.mark.parametrize('identities',[
    [dict(user_id=99,label='foreign@example.test')],
    [dict(user_id=17,label=' ')],
    [dict(user_id=17,label='person\n@example.test')],
    [dict(user_id=17,label='person@example.test')]*2,
    [dict(user_id=17,label='person@example.test',password_hash='forbidden')],
])
def test_projection_rejects_unrelated_or_invalid_display_metadata(tracking_case,identities):
    data=run(tracking_case,COMMAND).model_dump()
    with pytest.raises(ValueError):TrackingRead.model_validate(data|dict(identities=identities))
