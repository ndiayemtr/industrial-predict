"""Offline ASGI/session-store policy plus real ORM transactions in memory.

PostgreSQL session rows/locks use the existing synthetic harness; no DEV I/O.
"""
from datetime import timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.engine import Engine

from app.api.routes import professional_business as business
from app.application_session_store import session_reference
from app.core.authorization import Permission
from core.test_local_auth import case, authenticate, LocalSession

SQLITE_CONNECT = Engine.connect


@pytest.fixture
def update_case(case, monkeypatch):
    def connect(engine):
        assert engine.dialect.name == 'sqlite', 'Only in-memory SQLite is allowed'
        return SQLITE_CONNECT(engine)
    monkeypatch.setattr(Engine, 'connect', connect)
    member = next(m for m in case.h.memberships if m['id'] == 51)
    member['role'] = 'company_admin'
    for grant in case.h.permissions:
        if grant['membership_id'] == 51:
            grant['role'] = 'company_admin'
    case.h.permissions.append(dict(membership_id=51, role='company_admin', permission='companies:update'))
    token = authenticate(case).json()['session_token']
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    business.Company.__table__.create(engine)
    with Session(engine) as db:
        db.add_all([business.Company(id=cid, name=f'Company {cid}', code=f'C{cid}') for cid in (101, 102)])
        db.commit()
    original_caller = case.runtime._caller
    def caller(db, ref, now):
        simulated = LocalSession(case.h)
        try:
            return original_caller(simulated, ref, now)
        finally:
            simulated.close()
    # Only PostgreSQL configuration and storage are simulated, not authorization,
    # endpoint validation, service update, flush, commit events or rollback.
    monkeypatch.setattr(case.runtime, '_configure', lambda db: None)
    monkeypatch.setattr(case.runtime, '_caller', caller)
    monkeypatch.setattr(case.runtime.sql, '_factory', lambda: Session(engine, autoflush=False))
    case.app.include_router(business.create_professional_business_router(runtime=case.runtime, profile=case.profile))
    case.token, case.engine = token, engine
    case.patch = lambda body, target=101, company=101, **kw: case.request(
        'PATCH', f'/api/v1/companies/{target}', token=token, headers={'X-Company-ID': str(company)}, json=body, **kw)
    yield case
    engine.dispose()


def names(case):
    with Session(case.engine) as db:
        return list(db.scalars(select(business.Company.name).order_by(business.Company.id)))


def test_explicit_admin_grant_updates_only_own_company(update_case):
    c = update_case
    response = c.patch({'name': 'Modified', 'description': None})
    assert response.status_code == 200, response.text
    assert response.json()['name'] == 'Modified'
    assert names(c) == ['Modified', 'Company 102']
    # A fresh GET supplies the post-save detail page.
    assert c.request('GET', '/api/v1/companies/101', token=c.token,
                     headers={'X-Company-ID': '101'}).json()['name'] == 'Modified'


@pytest.mark.parametrize('denial', ['missing_grant', 'inactive', 'foreign_target', 'foreign_header', 'revoked', 'expired'])
def test_denied_updates_never_change_data(update_case, denial):
    c = update_case
    target = company = 101
    if denial == 'missing_grant':
        c.h.permissions[:] = [p for p in c.h.permissions if p['permission'] != 'companies:update']
    elif denial == 'inactive':
        next(m for m in c.h.memberships if m['id'] == 51)['state'] = 'inactive'
    elif denial == 'foreign_target':
        target = 102
    elif denial == 'foreign_header':
        target = company = 102
    elif denial == 'revoked':
        c.h.rows[session_reference(c.token).digest]['revoked_at'] = c.h.now
    else:
        c.h.now += timedelta(days=2)
        c.h.server_now = c.h.now
    assert c.patch({'name': 'Forbidden'}, target=target, company=company).status_code == (401 if denial in ('revoked', 'expired') else 403)
    assert names(c) == ['Company 101', 'Company 102']


@pytest.mark.parametrize('body', [{'name': None}, {'name': ''}, {'code': '  '}, {'name': 'x' * 151},
    {'code': 'x' * 51}, {'name': 12}, {'name': 'Changed', 'memberships': []}, {'company_id': 102}, {'permissions': ['companies:update']}])
def test_invalid_payload_has_no_partial_update(update_case, body):
    assert update_case.patch(body).status_code == 422
    assert names(update_case) == ['Company 101', 'Company 102']


def test_code_conflict_rolls_back_and_keeps_session_usable(update_case):
    c = update_case
    assert c.patch({'name': 'Changed', 'code': 'C102'}).status_code == 409
    assert names(c) == ['Company 101', 'Company 102']
    assert c.patch({'name': 'Valid'}).status_code == 200


@pytest.mark.parametrize('change', ['expired', 'permission_removed'])
def test_commit_rechecks_and_rolls_back_flushed_data(update_case, monkeypatch, change):
    c = update_case
    original = business.CompanyService.update
    def update(service, row, data):
        if change == 'expired':
            c.h.now += timedelta(days=2)
            c.h.server_now = c.h.now
        else:
            c.h.permissions[:] = [p for p in c.h.permissions if p['permission'] != 'companies:update']
        return original(service, row, data)
    monkeypatch.setattr(business.CompanyService, 'update', update)
    assert c.patch({'name': 'Flushed but refused'}).status_code == (401 if change == 'expired' else 403)
    assert names(c) == ['Company 101', 'Company 102']


def test_platform_create_permission_is_never_granted_by_company_admin(update_case):
    c = update_case
    caller = c.runtime._caller(None, session_reference(c.token), c.h.now)
    assert not c.runtime._allowed(caller, 101, (Permission.COMPANIES_CREATE,))
