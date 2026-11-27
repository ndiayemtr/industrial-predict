"""PostgreSQL adapter unit tests: compiled SQL + fake results, NO live database."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import logging
from types import SimpleNamespace as NS
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.engine import Engine
import psycopg

from app.b2b_runtime import B2BRouteRuntime
from app.company_invitation_store import PostgresInvitationStore, InvitationStorageUnavailable, _Transaction, _values
from app.core.authorization import (AccountState, CompanyMembership, MembershipState, Permission,
                                    Role, VerifiedIdentity)
from app.core.caller_session import CurrentCaller, SessionReference, CallerProviderUnavailable
from app.core.company_invitations import DelegationPolicy, Invitation, InvitationRejected, InvitationState
from app.core.database_runtime import SqlRuntime

NOW = datetime(2026, 11, 23, tzinfo=timezone.utc)
REFERENCE = SessionReference('a' * 64)


def result(value=None, *, row=None, rows=(), rowcount=1):
    return NS(scalar_one=lambda: value, scalar_one_or_none=lambda: value, rowcount=rowcount,
              mappings=lambda: NS(one_or_none=lambda: row, all=lambda: rows))


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    def forbidden(*args, **kwargs): raise AssertionError('Live database forbidden')
    monkeypatch.setattr(Engine, 'connect', forbidden)
    monkeypatch.setattr(Engine, 'raw_connection', forbidden)
    monkeypatch.setattr(psycopg, 'connect', forbidden)
    monkeypatch.setattr(psycopg.Connection, 'connect', forbidden)


@pytest.fixture
def case():
    db = Mock()
    db.execute.return_value = result(NOW)
    engine = NS(dialect=NS(name='postgresql'), echo=False, hide_parameters=True,
                logger=NS(isEnabledFor=lambda level: False))
    runtime = object.__new__(B2BRouteRuntime)
    runtime.sql = SqlRuntime(engine, lambda: db)
    identity = VerifiedIdentity(1, 'fixture:issuer', 'fixture:subject', AccountState.ACTIVE)
    member = CompanyMembership(1, 2, MembershipState.ACTIVE, Role.COMPANY_ADMIN,
                               frozenset({Permission.MEMBERSHIPS_MANAGE}))
    caller = CurrentCaller(REFERENCE, identity, (member,), NOW)
    runtime._configure = Mock()
    runtime._caller = Mock(return_value=caller)
    guard = Mock(return_value=None)
    store = PostgresInvitationStore(runtime, qualification_guard=guard)
    return NS(db=db, runtime=runtime, store=store, caller=caller, guard=guard, engine=engine)


def transaction(case):
    tx = _Transaction(case.store, case.db)
    tx.manager(REFERENCE, 2)
    assert tx.now() == NOW
    case.db.execute.reset_mock()
    return tx


def invitation():
    return Invitation(uuid4(), 2, 'recipient@example.invalid', 1, None, 'b' * 64,
                      NOW, NOW + timedelta(hours=24))


def sql(statement): return str(statement.compile(dialect=dialect()))


def test_guard_configuration_commit_and_close_share_one_session(case):
    with case.store.transaction() as tx:
        assert tx.manager(REFERENCE, 2) is case.caller
        assert tx.now() == NOW
    case.runtime._configure.assert_called_once_with(case.db)
    case.guard.assert_called_once_with(case.db)
    assert case.runtime._caller.call_count == 2  # Including fresh precommit check.
    case.db.commit.assert_called_once()
    case.db.close.assert_called_once()
    case.db.rollback.assert_not_called()


@pytest.mark.parametrize('fault', ['wrong_dialect', 'echo', 'parameters', 'debug'])
def test_engine_must_keep_postgresql_and_secret_logging_guards(case, fault):
    if fault == 'wrong_dialect': case.engine.dialect.name = 'sqlite'
    if fault == 'echo': case.engine.echo = True
    if fault == 'parameters': case.engine.hide_parameters = False
    if fault == 'debug': case.engine.logger.isEnabledFor = lambda level: level == logging.DEBUG
    with pytest.raises(InvitationStorageUnavailable):
        PostgresInvitationStore(case.runtime, qualification_guard=case.guard)
    case.db.execute.assert_not_called()


@pytest.mark.parametrize('phase', ['guard', 'commit'])
def test_failure_is_sanitized_rolled_back_closed_and_never_retried(case, phase):
    target = case.guard if phase == 'guard' else case.db.commit
    target.side_effect = RuntimeError('private-driver-detail')
    with pytest.raises(InvitationStorageUnavailable) as caught:
        with case.store.transaction(): pass
    assert str(caught.value) == 'INVITATION_STORAGE_UNAVAILABLE'
    assert caught.value.__context__ is None and caught.value.__cause__ is None
    case.db.rollback.assert_called_once()
    case.db.close.assert_called_once()
    assert case.db.commit.call_count == (1 if phase == 'commit' else 0)


def test_business_bearer_cannot_be_relabelled_as_restricted_identity(case):
    with pytest.raises(CallerProviderUnavailable):
        _Transaction(case.store, case.db).identity(REFERENCE)
    case.db.execute.assert_not_called()
    case.runtime._caller.assert_not_called()


def test_foreign_company_is_refused_before_invitation_queries(case):
    tx = transaction(case)
    with pytest.raises(InvitationRejected): tx.list_invitations(3, 0, 20)
    with pytest.raises(InvitationRejected): tx.pending_exists(3, 'recipient@example.invalid')
    case.db.execute.assert_not_called()


def test_pending_key_lock_expiry_and_duplicate_query_are_scoped(case):
    tx = transaction(case)
    case.db.execute.side_effect = [result(), result(), result(None)]
    assert not tx.pending_exists(2, 'recipient@example.invalid')
    calls = case.db.execute.call_args_list
    assert 'pg_advisory_xact_lock' in str(calls[0].args[0])
    assert type(calls[0].args[1]['key']) is int
    expiry = calls[1].args[0]
    assert 'UPDATE public.company_invitations' in sql(expiry)
    assert 'expires_at <= clock_timestamp()' in sql(expiry)
    assert expiry.compile().params['company_id_1'] == 2
    assert expiry.compile().params['email_1'] == 'recipient@example.invalid'
    assert expiry.compile().params['state'] == 'expired'
    assert 'FOR UPDATE' in sql(calls[2].args[0])


def test_insert_persists_digest_and_returns_database_identity(case):
    tx = transaction(case)
    draft = invitation()
    tx.pending_key = (2, draft.recipient)
    case.db.execute.side_effect = [result(NOW), result(draft.id)]
    tx.insert_invitation(draft)
    statement = case.db.execute.call_args.args[0]
    params = statement.compile().params
    assert params['secret_digest'] == draft.secret_digest and 'token' not in params
    assert params['requested_role'] is None and params['company_id'] == 2
    assert 'INSERT INTO public.company_invitations' in sql(statement)


def test_delivery_request_is_committed_with_company_state_and_expiry_guards(case):
    from app.core.company_invitations import DeliveryProposal
    draft = invitation()
    case.db.execute.side_effect = [result(NOW), result(row=_values(draft)), result(NOW), result(rowcount=1), result(NOW)]
    changed = case.store.record_delivery(reference=REFERENCE, company_id=2,
        proposal=DeliveryProposal(draft, 'fixture-not-sent'), state='requested')
    assert changed.delivery_state == 'requested' and changed.delivery_requested_at == NOW
    update_statement = case.db.execute.call_args_list[3].args[0]
    assert update_statement.compile().params['company_id_1'] == 2
    assert 'delivery_state' in sql(update_statement) and 'expires_at > clock_timestamp()' in sql(update_statement)
    case.db.commit.assert_called_once()


@pytest.mark.parametrize('role', list(Role))
def test_adapter_cannot_bypass_default_role_denial(case, role):
    tx = transaction(case)
    draft = replace(invitation(), requested_role=role)
    tx.pending_key = (2, draft.recipient)
    with pytest.raises(InvitationRejected): tx.insert_invitation(draft)
    case.db.execute.assert_not_called()


def test_listing_and_row_lock_filter_company_and_keep_stable_order(case):
    tx = transaction(case)
    row = _values(invitation())
    case.db.execute.return_value = result(rows=[row])
    assert tx.list_invitations(2, 20, 20)[0].company_id == 2
    statement = case.db.execute.call_args.args[0]
    assert 'ORDER BY public.company_invitations.created_at, public.company_invitations.id' in sql(statement)
    assert statement.compile().params['company_id_1'] == 2
    case.db.execute.return_value = result(row=row)
    assert tx.invitation_for_update(row['id']).id == row['id']
    locked = case.db.execute.call_args.args[0]
    assert 'FOR UPDATE' in sql(locked) and locked.compile().params['company_id_1'] == 2


def test_corrupt_foreign_listing_is_refused_even_if_driver_returns_it(case):
    tx = transaction(case)
    case.db.execute.return_value = result(rows=[_values(replace(invitation(), company_id=3))])
    with pytest.raises(InvitationRejected): tx.list_invitations(2, 0, 20)


def test_revocation_uses_pending_and_expiry_compare_and_swap(case):
    tx = transaction(case)
    draft = invitation()
    tx.locked = draft
    case.db.execute.return_value = result(rowcount=1)
    tx.replace_invitation(replace(draft, state=InvitationState.REVOKED))
    statement = case.db.execute.call_args.args[0]
    assert 'expires_at > clock_timestamp()' in sql(statement)
    assert statement.compile().params['state_1'] == 'pending'
    assert statement.compile().params['company_id_1'] == 2
    tx.locked = draft
    case.db.execute.return_value = result(rowcount=0)
    with pytest.raises(InvitationRejected): tx.replace_invitation(replace(draft, state=InvitationState.REVOKED))


def test_author_requires_persisted_active_account_membership_and_explicit_grant(case):
    tx = transaction(case)
    tx.locked = invitation()
    case.db.execute.return_value = result(1)
    assert tx.author_can_manage(1, 2)
    statement = case.db.execute.call_args.args[0]
    query = sql(statement)
    assert 'FOR SHARE OF local_users, company_memberships, membership_permissions' in query
    assert 'memberships:manage' in statement.compile().params.values()
    assert 'active' in statement.compile().params.values()
    assert 'membership_permissions.role = company_memberships.role' in query


def test_no_membership_insertion_without_restricted_identity(case):
    tx = transaction(case)
    tx.locked = replace(invitation(), requested_role=Role.READER)
    tx.author_checked = True
    member = CompanyMembership(10, 2, MembershipState.ACTIVE, Role.READER, frozenset())
    with pytest.raises(InvitationRejected): tx.insert_membership_without_permissions(member)
    case.db.execute.assert_not_called()


def test_orphan_membership_cannot_commit_without_consuming_invitation(case):
    tx = transaction(case)
    tx.created_member = (50, None)
    with pytest.raises(InvitationRejected): tx.before_commit()


def test_prepared_acceptance_inserts_only_membership_columns_and_consumes_same_transaction(case):
    # Synthetic restricted proof and reader policy confined to the unit fixture.
    from core.test_company_invitations import MemoryStore, RECIPIENT_REF
    proof_store = MemoryStore()
    proof_store.clock = NOW
    proof = proof_store.identity(RECIPIENT_REF)
    case.store.identity_loader = NS(load_locked=Mock(return_value=proof))
    case.store.delegation = DelegationPolicy(frozenset({Role.READER}))
    tx = _Transaction(case.store, case.db)
    assert tx.identity(RECIPIENT_REF) is proof
    draft = replace(invitation(), requested_role=Role.READER)
    case.db.execute.return_value = result(row=_values(draft))
    tx.invitation_for_update(draft.id)
    tx.author_checked = True  # Separate author SQL guard qualified above.
    member = CompanyMembership(10, 2, MembershipState.ACTIVE, Role.READER, frozenset())
    case.db.execute.return_value = result(50)
    assert tx.insert_membership_without_permissions(member) == 50
    statement = case.db.execute.call_args.args[0]
    assert set(statement.compile().params) == {'user_id', 'company_id', 'state', 'role'}
    assert 'INSERT INTO company_memberships' in sql(statement)
    assert 'membership_permissions' not in sql(statement)
    accepted = replace(draft, state=InvitationState.ACCEPTED, accepted_at=NOW, accepted_by=10, membership_id=50)
    case.db.execute.return_value = result(rowcount=1)
    tx.replace_invitation(accepted)
    case.db.execute.return_value = result(NOW)
    tx.before_commit()
    assert case.store.identity_loader.load_locked.call_count == 2
    assert tx.accepted.membership_id == 50


@pytest.mark.parametrize('constraint', ['uq_invitations_pending_recipient', 'uq_company_memberships_user_company'])
def test_unique_index_races_fail_closed_without_retry_or_parameter_leak(case, constraint):
    class DriverFailure(Exception):
        diag = NS(constraint_name=constraint)
    case.db.commit.side_effect = IntegrityError('private SQL', {'private': 'data'}, DriverFailure())
    with pytest.raises(InvitationRejected) as caught:
        with case.store.transaction(): pass
    assert caught.value.__context__ is None
    case.db.commit.assert_called_once()
    case.db.rollback.assert_called_once()
