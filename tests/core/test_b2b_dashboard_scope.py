"""Real ORM commit events, with no engine connection or stored credentials."""
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.application_session_store import PostgresApplicationSessionStore
from app.b2b_runtime import B2BRouteRuntime
from app.core.authorization import AccountState, CompanyMembership, MembershipState, Role, VerifiedIdentity
from app.core.b2b_dashboard import DASHBOARD_PERMISSIONS
from app.core.caller_session import CallerForbidden, CurrentCaller, SessionReference
from app.core.database_runtime import SqlRuntime
from core.test_application_session_store import NOW


def test_company_dashboard_cannot_commit_and_removes_listener_after_use(monkeypatch):
    db = Session(autoflush=False)
    sql = SqlRuntime(NS(echo=False, hide_parameters=True,
        logger=NS(isEnabledFor=lambda level: False)), lambda: db)
    store = PostgresApplicationSessionStore(sql, admission_provider=NS(admit=Mock()), clock=lambda: NOW)
    runtime = B2BRouteRuntime(sql=sql, sessions=store, clock=lambda: NOW)
    reference = SessionReference('a' * 64)
    identity = VerifiedIdentity(17, 'https://accounts.google.com', 'fictional-subject', AccountState.ACTIVE)
    caller = CurrentCaller(reference, identity, (CompanyMembership(17, 2, MembershipState.ACTIVE,
        Role.READER, frozenset(DASHBOARD_PERMISSIONS)),), NOW)
    monkeypatch.setattr(runtime, '_configure', Mock())
    monkeypatch.setattr(runtime, '_caller', Mock(return_value=caller))
    with runtime.authorized_company_dashboard(reference=reference, company_id=2) as selected:
        assert selected is db
        with pytest.raises(CallerForbidden):
            db.commit()
    # Session reuse has no leaked business listener. No DB is bound or queried.
    db.rollback()
    db.commit()
    db.close()
