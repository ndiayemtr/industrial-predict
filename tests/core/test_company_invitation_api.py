"""Vertical ASGI tests with existing AUTH-MVP harness + MEMORY persistence only.

Recipient proof/delivery are explicit test doubles, not a real issuer or email.
No PostgreSQL integration or real concurrent-acceptance qualification is claimed.
"""
from types import SimpleNamespace as NS
from dataclasses import replace
from unittest.mock import Mock

import pytest

from app.api.routes.company_invitations import (InvitationBinding, INVITATIONS_PATH, ACCEPT_PATH,
    create_company_invitations_router)
from app.company_invitation_store import PostgresInvitationStore
from app.core.company_invitations import READER_CANDIDATE, DEFAULT_DELEGATION
from app.core.authorization import Role
from app.core.caller_session import CallerUnauthenticated
from core.test_local_auth import case, authenticate
from core.test_company_invitations import MemoryStore, RECIPIENT_REF


@pytest.fixture
def api(case, monkeypatch):
    # The existing session harness is not a SQLAlchemy Session. Match the
    # established RBAC-02 fixture's event-hook registration adapter.
    monkeypatch.setattr('app.b2b_runtime.event.listen', Mock())
    monkeypatch.setattr('app.b2b_runtime.event.remove', Mock())
    for row in case.h.memberships: row['role'] = 'company_admin'
    for row in case.h.permissions: row['role'] = 'company_admin'
    case.h.permissions.append(dict(membership_id=51, role='company_admin', permission='memberships:manage'))
    memory = MemoryStore()
    memory.clock = case.h.now
    memory.manager = lambda reference, company: case.runtime.current_caller(reference=reference, now=memory.clock)
    memory.company_active = lambda company: company in (101, 102)
    # Exact adapter type for deployment composition, with transaction substituted
    # only in this fixture. This does not execute or qualify PostgreSQL storage.
    store = object.__new__(PostgresInvitationStore)
    store.runtime, store.delegation, store.identity_loader = case.runtime, READER_CANDIDATE, NS()
    store.transaction = memory.transaction
    def record_delivery(*, reference, company_id, proposal, state, receipt=None):
        current = memory.rows[proposal.invitation.id]
        changed = replace(current, delivery_state=state,
            delivery_requested_at=memory.clock if state == 'requested' else current.delivery_requested_at,
            transport_accepted_at=memory.clock if state == 'transport_accepted' else None,
            delivery_channel_id=receipt.channel_id if state == 'transport_accepted' else None)
        memory.rows[changed.id] = changed
        return changed
    store.record_delivery = record_delivery
    sent = []
    from app.invitation_delivery import ConfidentialReceipt
    class SyntheticDelivery:
        fail = False
        def qualify(self): return None
        def __call__(self, proposal):
            assert proposal.invitation.id in memory.rows  # Delivery after commit.
            if self.fail: raise RuntimeError('fixture transport failure')
            sent.append(proposal)
            return ConfidentialReceipt(proposal.invitation.id, proposal.invitation.recipient,
                                        proposal.invitation.created_at, 'test-only')
    def restricted_reference(request):
        if request.headers.get('authorization') != 'Bearer restricted-fixture':
            raise CallerUnauthenticated()
        return RECIPIENT_REF
    delivery = SyntheticDelivery()
    binding = InvitationBinding(store, lambda: None, restricted_reference, delivery, None, lambda *args: None)
    case.app.include_router(create_company_invitations_router(runtime=case.runtime, profile=case.profile, binding=binding))
    token = authenticate(case).json()['session_token']
    return NS(case=case, memory=memory, sent=sent, token=token, store=store, delivery=delivery)


def request(api, method, path=INVITATIONS_PATH, **kwargs):
    return api.case.request(method, path, token=api.token, headers={'X-Company-ID': '101'}, **kwargs)


def create(api):
    response = request(api, 'POST', json={'email': 'recipient@example.invalid', 'role': 'reader'})
    assert response.status_code == 201
    return response.json()['invitation']


def accept(api, row):
    return api.case.request('POST', ACCEPT_PATH, headers={'Authorization': 'Bearer restricted-fixture'},
        json={'invitationId': row['id'], 'companyId': 101, 'token': api.sent[-1].token})


def test_candidate_does_not_change_default_or_allow_privileged_roles():
    assert not DEFAULT_DELEGATION.roles
    assert READER_CANDIDATE.roles == frozenset({Role.READER})
    assert not READER_CANDIDATE.permits(Role.TECHNICIAN)
    assert not READER_CANDIDATE.permits(Role.COMPANY_ADMIN)
    assert not READER_CANDIDATE.permits('platform_admin')


def test_memory_vertical_create_list_accept_once_and_refresh_collaborators(api):
    assert request(api, 'GET', INVITATIONS_PATH + '/readiness').json()['roles'] == ['reader']
    row = create(api)
    assert row['state'] == 'pending' and not api.memory.members
    listing = request(api, 'GET').json()
    assert listing['items'][0]['id'] == row['id']
    safe = api.sent[0].token not in str(listing) and 'secret_digest' not in str(listing)
    assert safe
    assert accept(api, row).status_code == 200
    assert accept(api, row).status_code == 403
    assert request(api, 'GET').json()['items'][0]['state'] == 'accepted'
    assert len(api.memory.members) == 1 and not next(iter(api.memory.members.values())).permissions


@pytest.mark.parametrize('fault', ['permission', 'foreign', 'session'])
def test_manager_refusals_do_not_create_any_pending_row(api, fault):
    if fault == 'permission':
        api.case.h.permissions[:] = [p for p in api.case.h.permissions if p['permission'] != 'memberships:manage']
    if fault == 'session': api.case.request('POST', '/api/v1/auth/logout', token=api.token)
    capability = api.case.request('GET', INVITATIONS_PATH + '/readiness', token=api.token,
        headers={'X-Company-ID': '102' if fault == 'foreign' else '101'})
    assert capability.status_code == (401 if fault == 'session' else 403)
    if fault == 'foreign':
        response = api.case.request('POST', INVITATIONS_PATH, token=api.token, headers={'X-Company-ID': '102'},
            json={'email': 'recipient@example.invalid', 'role': 'reader'})
    else:
        response = request(api, 'POST', json={'email': 'recipient@example.invalid', 'role': 'reader'})
    assert response.status_code == (401 if fault == 'session' else 403)
    assert not api.memory.rows


@pytest.mark.parametrize('role', ['company_admin', 'technician', 'platform_admin', 'unknown'])
def test_role_request_cannot_expand_candidate_policy(api, role):
    assert request(api, 'POST', json={'email': 'recipient@example.invalid', 'role': role}).status_code == 403
    assert not api.memory.rows


@pytest.mark.parametrize('fault', ['revoked', 'expired', 'identity', 'business_bearer'])
def test_acceptance_refusals_never_create_membership(api, fault):
    row = create(api)
    if fault == 'revoked':
        assert request(api, 'POST', INVITATIONS_PATH + '/' + row['id'] + '/revoke').status_code == 200
    if fault == 'expired': api.memory.clock = next(iter(api.memory.rows.values())).expires_at
    if fault == 'identity': api.memory.email = 'wrong@example.invalid'
    if fault == 'business_bearer':
        response = request(api, 'POST', ACCEPT_PATH,
            json={'invitationId': row['id'], 'companyId': 101, 'token': api.sent[0].token})
    else: response = accept(api, row)
    assert response.status_code == (401 if fault == 'business_bearer' else 403)
    assert not api.memory.members


def test_invalid_duplicate_and_extra_json_are_refused_without_reflection(api):
    assert request(api, 'POST', json={'email': 'invalid', 'role': 'reader'}).status_code == 403
    assert request(api, 'POST', json={'email': 'recipient@example.invalid', 'role': 'reader', 'companyId': 102}).status_code == 422
    create(api)
    assert request(api, 'POST', json={'email': 'recipient@example.invalid', 'role': 'reader'}).status_code == 403
    assert len(api.memory.rows) == 1


def test_failed_transport_preserves_created_invitation_without_verifying_email(api):
    api.delivery.fail = True
    response = request(api, 'POST', json={'email': 'recipient@example.invalid', 'role': 'reader'})
    assert response.status_code == 201
    value = response.json()
    assert value['delivery'] == 'unavailable'
    assert value['invitation']['deliveryState'] == 'failed' and value['invitation']['emailVerifiedAt'] is None
    assert not api.sent and len(api.memory.rows) == 1
    assert 'secret_digest' not in response.text and 'token' not in value['invitation']


def test_binding_cannot_enable_a_local_loader_without_purpose_authority(api):
    from app.restricted_invitation_identity import LocalRestrictedIdentityLoader
    api.store.identity_loader = LocalRestrictedIdentityLoader(api.case.runtime.sessions)
    assert request(api, 'GET', INVITATIONS_PATH + '/readiness').status_code == 503
    assert request(api, 'POST', json={'email': 'recipient@example.invalid', 'role': 'reader'}).status_code == 503
    assert not api.memory.rows


def test_cross_origin_write_and_invalid_revocation_id_are_constant_refusals(api):
    foreign = api.case.request('POST', INVITATIONS_PATH, token=api.token,
        headers={'X-Company-ID': '101', 'Origin': 'https://foreign.invalid'},
        json={'email': 'recipient@example.invalid', 'role': 'reader'})
    assert foreign.status_code == 403 and not api.memory.rows
    invalid = request(api, 'POST', INVITATIONS_PATH + '/invalid/revoke')
    assert invalid.status_code == 422 and invalid.json() == {'detail': 'INVITATION_INPUT_INVALID'}


def test_closed_runtime_reports_unavailable_without_creating_anything(case, monkeypatch):
    monkeypatch.setattr('app.b2b_runtime.event.listen', Mock())
    monkeypatch.setattr('app.b2b_runtime.event.remove', Mock())
    case.h.memberships[0]['role'] = 'company_admin'
    for row in case.h.permissions: row['role'] = 'company_admin'
    case.h.permissions.append(dict(membership_id=51, role='company_admin', permission='memberships:manage'))
    case.app.include_router(create_company_invitations_router(runtime=case.runtime, profile=case.profile))
    token = authenticate(case).json()['session_token']
    headers = {'X-Company-ID': '101'}
    ready = case.request('GET', INVITATIONS_PATH + '/readiness', token=token, headers=headers)
    assert ready.json() == {'companyId': 101, 'available': False, 'roles': []}
    assert case.request('POST', INVITATIONS_PATH, token=token, headers=headers,
        json={'email': 'recipient@example.invalid', 'role': 'reader'}).status_code == 503
