"""New loader unit tests only. Purpose proofs/SQL results are SYNTHETIC here."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock
from uuid import uuid4

import pytest
import psycopg
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.engine import Engine

from app.application_session_store import PostgresApplicationSessionStore, SessionStoreRejected
from app.company_invitation_store import PostgresInvitationStore, InvitationStorageUnavailable
from app.core.authorization import AccountState, VerifiedIdentity
from app.core.caller_session import (SessionRecord, SessionReference, SessionPolicy, Reason,
    CallerForbidden, CallerProviderUnavailable, CallerUnauthenticated)
from app.core.database_runtime import SqlRuntime
from app.local_auth import LOCAL_ISSUER
from app.restricted_invitation_identity import LocalRestrictedIdentityLoader

NOW = datetime(2026, 11, 23, tzinfo=timezone.utc)
REFERENCE = SessionReference('e' * 64)


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    def forbidden(*args, **kwargs): raise AssertionError('No live database authorized')
    monkeypatch.setattr(Engine, 'connect', forbidden)
    monkeypatch.setattr(Engine, 'raw_connection', forbidden)
    monkeypatch.setattr(psycopg, 'connect', forbidden)
    monkeypatch.setattr(psycopg.Connection, 'connect', forbidden)


@pytest.fixture
def case():
    engine = NS(dialect=NS(name='postgresql'), echo=False, hide_parameters=True,
                logger=NS(isEnabledFor=lambda level: False))
    db = Mock(autoflush=False, new=(), dirty=(), deleted=())
    db.get_bind.return_value = engine
    db.in_transaction.return_value = True
    runtime = SqlRuntime(engine, lambda: db)
    sessions = PostgresApplicationSessionStore(runtime, admission_provider=NS(admit=Mock()),
        clock=lambda: NOW, locking='postgresql')
    credential_id = uuid4()
    identity = VerifiedIdentity(10, LOCAL_ISSUER, str(credential_id), AccountState.ACTIVE)
    policy = SessionPolicy(timedelta(minutes=5), timedelta(minutes=10))
    record = SessionRecord(REFERENCE, identity, NOW, NOW, NOW, NOW + policy.absolute_timeout, policy)
    sessions._load = Mock(return_value=({'external_identity_id': 23}, record, NOW))
    credential = dict(user_id=10, credential_id=credential_id, external_identity_id=23,
        email='recipient@example.invalid', issuer=LOCAL_ISSUER, subject=str(credential_id))
    db.execute.side_effect = [NS(mappings=lambda: NS(one_or_none=lambda: credential)),
                              NS(scalar_one=lambda: NOW)]
    # Test double only, not a server-persisted purpose or proof of authentication.
    guard = Mock(return_value=None)
    loader = LocalRestrictedIdentityLoader(sessions, purpose_guard=guard)
    return NS(db=db, engine=engine, sessions=sessions, record=record, credential=credential,
              guard=guard, loader=loader)


def test_no_default_purpose_authority_means_no_session_or_credential_read(case):
    loader = LocalRestrictedIdentityLoader(case.sessions)
    with pytest.raises(CallerProviderUnavailable): loader.load_locked(case.db, REFERENCE, NOW)
    case.sessions._load.assert_not_called()
    case.db.execute.assert_not_called()


def test_exact_local_binding_without_password_hash_read_or_any_business_admission(case):
    identity = case.loader.load_locked(case.db, REFERENCE, NOW)
    assert identity.session is case.record and identity.credential_email == 'recipient@example.invalid'
    case.sessions._load.assert_called_once_with(case.db, REFERENCE)
    case.guard.assert_called_once_with(case.db, REFERENCE, identity, NOW)
    query = case.db.execute.call_args_list[0].args[0]
    sql = str(query.compile(dialect=dialect()))
    assert 'password_hash' not in sql and 'credential_id' in sql
    assert 'external_identities.user_id = local_credentials.user_id' in sql
    assert 'FOR UPDATE' not in sql and 'FOR SHARE' not in sql  # Existing user lock protects credential changes.
    case.db.commit.assert_not_called()
    case.db.add.assert_not_called()
    case.sessions._admission.admit.assert_not_called()  # No issuance or provisioning.


@pytest.mark.parametrize('field,value', [('user_id', 11), ('issuer', 'foreign:issuer'),
    ('subject', 'different'), ('credential_id', uuid4()), ('external_identity_id', 99),
    ('email', 'Recipient@example.invalid')])
def test_incoherent_credential_identity_is_refused(case, field, value):
    case.credential[field] = value
    with pytest.raises(CallerUnauthenticated): case.loader.load_locked(case.db, REFERENCE, NOW)
    case.guard.assert_not_called()


def test_unknown_account_is_refused_without_provisioning(case):
    case.db.execute.side_effect = [NS(mappings=lambda: NS(one_or_none=lambda: None))]
    with pytest.raises(CallerUnauthenticated): case.loader.load_locked(case.db, REFERENCE, NOW)
    case.db.add.assert_not_called()
    case.guard.assert_not_called()


@pytest.mark.parametrize('reason,exception', [(Reason.REVOKED, CallerUnauthenticated),
    (Reason.ABSOLUTE_EXPIRED, CallerUnauthenticated), (Reason.ACCOUNT_INACTIVE, CallerForbidden)])
def test_existing_session_rejection_is_preserved_without_error_chain(case, reason, exception):
    case.sessions._load.side_effect = SessionStoreRejected(reason)
    with pytest.raises(exception) as caught: case.loader.load_locked(case.db, REFERENCE, NOW)
    assert caught.value.__context__ is None
    case.db.execute.assert_not_called()


@pytest.mark.parametrize('claim', [True, False])
def test_purpose_boolean_is_never_a_valid_attestation(case, claim):
    case.guard.return_value = claim
    with pytest.raises(CallerForbidden): case.loader.load_locked(case.db, REFERENCE, NOW)


def test_business_purpose_refusal_is_not_bypassed_by_valid_local_session(case):
    case.guard.side_effect = CallerForbidden()
    with pytest.raises(CallerForbidden): case.loader.load_locked(case.db, REFERENCE, NOW)
    case.db.commit.assert_not_called()


def test_invitation_token_cannot_be_substituted_for_session_reference(case):
    # Structurally resembles a secret, but no authenticated session record exists.
    with pytest.raises(CallerUnauthenticated): case.loader.load_locked(case.db, 'fixture-not-a-reference', NOW)
    case.sessions._load.assert_not_called()


def test_expiry_during_credential_read_is_rechecked_against_server_clock(case):
    case.db.execute.side_effect = [NS(mappings=lambda: NS(one_or_none=lambda: case.credential)),
        NS(scalar_one=lambda: case.record.absolute_expires_at)]
    with pytest.raises(CallerUnauthenticated): case.loader.load_locked(case.db, REFERENCE, NOW)
    case.guard.assert_not_called()


@pytest.mark.parametrize('fault', ['other_bind', 'no_transaction', 'dirty', 'logging'])
def test_unsafe_transaction_cannot_supply_identity(case, fault):
    if fault == 'other_bind': case.db.get_bind.return_value = object()
    if fault == 'no_transaction': case.db.in_transaction.return_value = False
    if fault == 'dirty': case.db.dirty = (object(),)
    if fault == 'logging': case.engine.echo = True
    with pytest.raises(CallerProviderUnavailable): case.loader.load_locked(case.db, REFERENCE, NOW)
    case.sessions._load.assert_not_called()


def test_driver_error_does_not_escape_or_retain_private_details(case):
    case.db.execute.side_effect = RuntimeError('private-fixture-error')
    with pytest.raises(CallerProviderUnavailable) as caught:
        case.loader.load_locked(case.db, REFERENCE, NOW)
    assert caught.value.__context__ is None and caught.value.__cause__ is None


def test_loader_from_another_runtime_is_refused(case):
    from app.b2b_runtime import B2BRouteRuntime
    runtime = object.__new__(B2BRouteRuntime)
    runtime.sessions = object()  # Different store, even though the binding might look identical.
    with pytest.raises(InvitationStorageUnavailable):
        PostgresInvitationStore(runtime, qualification_guard=Mock(), identity_loader=case.loader)
