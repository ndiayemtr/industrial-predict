"""New creation scopes use existing shared PostgreSQL-counter logic in memory."""
from copy import deepcopy
import pytest

from app.invitation_delivery import reserve_creation
from app.local_auth import LoginLimited
from app.application_session_store import session_reference
from app.core.company_invitations import InvitationRejected
from core.test_local_auth import case, authenticate


def manager(case):
    for row in case.h.memberships: row['role'] = 'company_admin'
    for row in case.h.permissions: row['role'] = 'company_admin'
    case.h.permissions.append(dict(membership_id=51, role='company_admin', permission='memberships:manage'))
    return session_reference(authenticate(case).json()['session_token'])


def test_actor_company_creation_quota_survives_independent_operations(case):
    reference = manager(case)
    for _ in range(5): reserve_creation(case.runtime, reference, 101, '127.0.0.1')
    with pytest.raises(LoginLimited): reserve_creation(case.runtime, reference, 101, '127.0.0.1')


@pytest.mark.parametrize('fault', ['permission', 'foreign_company'])
def test_unauthorized_actor_cannot_reserve_or_bypass_scope(case, fault):
    reference = manager(case)
    if fault == 'permission':
        case.h.permissions[:] = [p for p in case.h.permissions if p['permission'] != 'memberships:manage']
    before = deepcopy(case.h.buckets)
    with pytest.raises(InvitationRejected): reserve_creation(case.runtime, reference, 102 if fault == 'foreign_company' else 101, '127.0.0.1')
    assert case.h.buckets == before
