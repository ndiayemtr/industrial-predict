"""Transactions/ASGI on SQLite + explicit session/SQL-writer simulations only.

No PostgreSQL connection, DDL application or claim of PostgreSQL qualification.
The real session store and bounded SQL text have separate regression/structural
checks; these fixtures exercise transaction ownership and API behavior.
"""
import asyncio
import base64
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID
import socket
import pytest
import httpx
from fastapi import FastAPI
from sqlalchemy import create_engine, select, delete, update, func, MetaData, CheckConstraint
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database_runtime import SqlRuntime
from app.core.authorization import AccountState, MembershipState, Permission, Role, VerifiedIdentity, CompanyMembership
from app.core.caller_session import CurrentCaller, CallerUnauthenticated, CallerForbidden
from app.core.b2b_browser import BrowserAuthProfile
from app.application_session_store import PostgresApplicationSessionStore, session_reference
from app.b2b_runtime import B2BRouteRuntime
from app.models.company import Company
from app.models.professional_account import LocalUserRecord, MembershipRecord, MembershipPermissionRecord, ExternalIdentityRecord
from app.models.application_session import ApplicationSessionRecord
from app.models.company_permission_management import MembershipPermissionVersion, PermissionChangeAudit
from app.services.company_permissions import CompanyPermissionService, PermissionAdministrationError, postgres_permission_writer
from app.schemas.company_permissions import PermissionPatchRequest, permission_etag
from app.local_auth_runtime import install_local_professional

NOW = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)
ORIGIN = 'https://localhost:4443'
PATH = '/api/v1/professional/users/2/permissions'
BODY = dict(add=['predictions:read'], remove=[], reason='Accès pour consultation autorisée')


def test_production_rpc_uses_the_exact_typed_signature_and_bound_values():
    from unittest.mock import Mock
    db=Mock();db.execute.return_value.mappings.return_value.one.return_value={'next_version':1}
    reference=session_reference(base64.urlsafe_b64encode(bytes(32)).rstrip(b'=').decode())
    postgres_permission_writer(db,reference=reference,company_id=7,user_id=2,version=0,
        add=('companies:read',),remove=(),reason='Motif de qualification',audit_id=UUID(int=1))
    statement,parameters=db.execute.call_args.args
    assert reference.digest not in str(statement) and 'Motif de qualification' not in str(statement)
    for typed in ('CAST(:reference AS text)','CAST(:company AS integer)','CAST(:target AS integer)',
                  'CAST(:version AS bigint)','CAST(:added AS text[])','CAST(:removed AS text[])',
                  'CAST(:reason AS text)','CAST(:audit AS uuid)'):
        assert typed in str(statement)
    assert parameters['reference']==reference.digest and parameters['added']==['companies:read']


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


@pytest.fixture
def permissions_case(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        raise AssertionError('Live network is forbidden')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False}, hide_parameters=True)
    models = (Company, LocalUserRecord, ExternalIdentityRecord, MembershipRecord, MembershipPermissionRecord,
              ApplicationSessionRecord, MembershipPermissionVersion, PermissionChangeAudit)
    metadata = MetaData()
    for model in models:
        copied = model.__table__.to_metadata(metadata)
        if model is ApplicationSessionRecord:
            # PostgreSQL regex/interval CHECKs are covered by the real store
            # tests, not emulated by this transaction fixture.
            for constraint in list(copied.constraints):
                if isinstance(constraint, CheckConstraint): copied.constraints.remove(constraint)
        if model is MembershipPermissionRecord:
            # Explicit future schema only; historical ORM/migrations retain their CHECK.
            for constraint in list(copied.constraints):
                if isinstance(constraint, CheckConstraint):
                    copied.constraints.remove(constraint)
                    copied.append_constraint(CheckConstraint(str(constraint.sqltext).replace(
                        "'companies:update'))", "'companies:update', 'permissions:manage'))"), name=constraint.name))
    metadata.create_all(engine)
    state = SimpleNamespace(fault=None, calls=0, commits=0)
    class TestSession(Session):
        def commit(self):
            super().commit()
            state.commits += 1
            if state.fault == 'commit':
                raise RuntimeError('private driver diagnostic')
    sql = SqlRuntime(engine, sessionmaker(bind=engine, class_=TestSession, autoflush=False))
    secrets = {i: base64.urlsafe_b64encode(bytes([i])*32).rstrip(b'=').decode() for i in range(1, 6)}
    refs = {i: session_reference(secret) for i, secret in secrets.items()}
    with sql.session() as db:
        db.add_all([Company(id=7, name='Synthetic', code='SYN'), Company(id=8, name='Other', code='OTH')])
        for uid in range(1, 6):
            db.add(LocalUserRecord(id=uid, state='suspended' if uid == 4 else 'active'))
            db.add(ExternalIdentityRecord(id=uid, user_id=uid, issuer='https://synthetic.invalid', subject=str(uid)))
            db.add(MembershipRecord(id=uid+10, user_id=uid, company_id=8 if uid == 5 else 7,
                role='company_admin' if uid in (1, 2) else 'technician', state='active'))
            grants = [p.value for p in Permission if p is not Permission.COMPANIES_CREATE] if uid == 1 else ['companies:read', 'assets:read']
            for grant in grants:
                db.add(MembershipPermissionRecord(membership_id=uid+10, permission=grant,
                    role='company_admin' if uid in (1, 2) else 'technician'))
            db.add(ApplicationSessionRecord(secret_digest=refs[uid].digest, user_id=uid, external_identity_id=uid,
                csrf_digest='f'*64, authenticated_at=NOW-timedelta(minutes=1), created_at=NOW-timedelta(minutes=1),
                last_activity_at=NOW-timedelta(seconds=10), absolute_expires_at=NOW+timedelta(minutes=59),
                idle_timeout_seconds=600, absolute_timeout_seconds=3600, contract_version='b2b-session-v1'))
        db.commit()
    sessions = PostgresApplicationSessionStore(sql, admission_provider=SimpleNamespace(admit=lambda: None), clock=lambda: NOW, locking='postgresql')
    runtime = B2BRouteRuntime(sql=sql, sessions=sessions, clock=lambda: NOW)
    monkeypatch.setattr(runtime, '_configure', lambda db: None)  # PostgreSQL SETs do not run in SQLite.
    def current_caller(db, reference, now):
        row = db.get(ApplicationSessionRecord, reference.digest)
        if row is None or row.revoked_at is not None or utc(row.absolute_expires_at) <= now:
            raise CallerUnauthenticated()
        user = db.get(LocalUserRecord, row.user_id)
        if user.state != 'active': raise CallerForbidden()
        members = []
        for member in db.execute(select(MembershipRecord).where(MembershipRecord.user_id==user.id)).scalars():
            grants = frozenset(Permission(p) for p in db.execute(select(MembershipPermissionRecord.permission)
                .where(MembershipPermissionRecord.membership_id==member.id)).scalars())
            members.append(CompanyMembership(user.id, member.company_id, MembershipState(member.state), Role(member.role), grants))
        return CurrentCaller(reference, VerifiedIdentity(user.id, 'https://synthetic.invalid', str(user.id), AccountState.ACTIVE), tuple(members), now)
    monkeypatch.setattr(runtime, '_caller', current_caller)
    def simulated_writer(db, **args):
        state.calls += 1
        member = db.execute(select(MembershipRecord).where(MembershipRecord.user_id==args['user_id'],
            MembershipRecord.company_id==args['company_id'])).scalar_one()
        db.execute(delete(MembershipPermissionRecord).where(MembershipPermissionRecord.membership_id==member.id,
            MembershipPermissionRecord.permission.in_(args['remove'])))
        for right in args['add']:
            db.add(MembershipPermissionRecord(membership_id=member.id, role=member.role, permission=right))
        version = db.get(MembershipPermissionVersion, member.id)
        if version is None:
            version = MembershipPermissionVersion(membership_id=member.id, version=0); db.add(version)
        version.version += len(args['add'])+len(args['remove'])
        db.flush()
        if state.fault == 'audit': raise RuntimeError('private audit SQL')
        count = db.execute(select(func.count()).select_from(ApplicationSessionRecord).where(
            ApplicationSessionRecord.user_id==member.user_id, ApplicationSessionRecord.revoked_at.is_(None))).scalar_one()
        db.add(PermissionChangeAudit(id=args['audit_id'], company_id=args['company_id'], actor_user_id=1,
            target_user_id=member.user_id, membership_id=member.id, policy_version='professional-permission-delegation-v1',
            previous_version=args['version'], next_version=version.version, added=list(args['add']), removed=list(args['remove']),
            reason=args['reason'], occurred_at=NOW, revoked_sessions=count))
        db.flush()
        if state.fault == 'revoke': raise RuntimeError('private revoke SQL')
        db.execute(update(ApplicationSessionRecord).where(ApplicationSessionRecord.user_id==member.user_id,
            ApplicationSessionRecord.revoked_at.is_(None)).values(revoked_at=NOW))
        if state.fault == 'actor-right':
            db.execute(delete(MembershipPermissionRecord).where(MembershipPermissionRecord.membership_id==11,
                MembershipPermissionRecord.permission=='permissions:manage'))
        return dict(next_version=version.version, audit_event_id=args['audit_id'], revoked_sessions=count)
    service = CompanyPermissionService(runtime, qualification_guard=lambda c: None, writer=simulated_writer)
    def snapshot():
        with sql.session() as db:
            return dict(grants=sorted(db.execute(select(MembershipPermissionRecord.membership_id,
                    MembershipPermissionRecord.permission)).all()),
                versions=db.execute(select(MembershipPermissionVersion.membership_id, MembershipPermissionVersion.version)).all(),
                audit=db.execute(select(PermissionChangeAudit.id)).scalars().all(),
                sessions=db.execute(select(ApplicationSessionRecord.secret_digest,ApplicationSessionRecord.revoked_at)).all())
    monkeypatch.setattr('app.local_auth_runtime.create_route_runtime', lambda **kwargs: runtime)
    # Only this isolated mount uses a qualification double; production refuses SQLite.
    monkeypatch.setattr('app.permissions_management_activation.qualify', lambda c: None)
    (tmp_path/'index.html').write_text('<html>synthetic offline permissions</html>')
    (tmp_path/'local-auth-profile.json').write_text('{"profile":"local-auth","origin":"https://localhost:4443"}')
    app=FastAPI();app.state.sql_runtime=sql
    install_local_professional(app, sql=sql, profile=BrowserAuthProfile(ORIGIN,lambda sql: None), build=tmp_path,
        permissions_management=True)
    # Keep the real HTTP router while injecting only the SQLite writer into its service.
    app.state.permission_management_service.writer=simulated_writer
    def request(method='GET', path=PATH, headers=None, authenticated=True, **kwargs):
        base={'Origin':ORIGIN,'Sec-Fetch-Site':'same-origin','X-Company-ID':'7'}
        if authenticated: base['Authorization']='Bearer '+secrets[1]
        base.update(headers or {})
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=ORIGIN) as client:
                return await client.request(method,path,headers=base,**kwargs)
        return asyncio.run(send())
    state.commits=0
    yield SimpleNamespace(sql=sql,runtime=runtime,service=service,state=state,refs=refs,snapshot=snapshot,request=request)
    engine.dispose()


def patch(case, **changes):
    return case.service.patch(reference=case.refs[1],company_id=7,user_id=2,
        request=PermissionPatchRequest(**(BODY|changes)),if_match=permission_etag(12,0))


def test_read_then_atomic_delta_audit_revocation_and_other_grants_preserved(permissions_case):
    c=permissions_case; before=c.snapshot()
    value=c.service.read(reference=c.refs[1],company_id=7,user_id=2)
    assert value.canManagePermissions and value.version==0 and c.state.commits==0
    result=patch(c)
    assert result.changed and result.revokedSessions==1 and result.access.version==1
    after=c.snapshot()
    assert set(after['grants'])-set(before['grants'])=={(12,'predictions:read')}
    assert set(before['grants'])-set(after['grants'])==set()
    assert len(after['audit'])==1 and c.state.commits==1
    assert dict(after['sessions'])[c.refs[2].digest] is not None
    for user in (1,3,4,5): assert dict(after['sessions'])[c.refs[user].digest]==dict(before['sessions'])[c.refs[user].digest]


@pytest.mark.parametrize('fault',['audit','revoke','actor-right'])
def test_failure_rolls_back_grants_version_audit_and_sessions(permissions_case,fault):
    c=permissions_case;before=c.snapshot();c.state.fault=fault
    with pytest.raises(PermissionAdministrationError) as error: patch(c)
    assert error.value.status in (403,503)
    assert c.snapshot()==before and c.state.commits==0
    assert 'private' not in str(error.value)


def test_concurrent_stale_version_does_not_repeat_delta(permissions_case):
    c=permissions_case;patch(c);before=c.snapshot()
    with pytest.raises(PermissionAdministrationError) as e:patch(c)
    assert e.value.status==412 and c.snapshot()==before and c.state.calls==1


def test_uncertain_commit_is_not_retried_or_reported_success(permissions_case):
    c=permissions_case;c.state.fault='commit'
    with pytest.raises(PermissionAdministrationError) as e:patch(c)
    assert e.value.code=='PERMISSION_COMMIT_UNCERTAIN'
    assert c.state.calls==1 and len(c.snapshot()['audit'])==1


def test_noop_has_no_commit_audit_or_session_revocation(permissions_case):
    c=permissions_case;before=c.snapshot()
    value=patch(c,add=['companies:read'])
    assert not value.changed and value.auditEventId is None and c.state.commits==0
    assert c.snapshot()==before


def test_explicit_removal_and_all_target_sessions_revoked(permissions_case):
    c=permissions_case
    with c.sql.session() as db:
        original=db.get(ApplicationSessionRecord,c.refs[2].digest)
        values={column.name:getattr(original,column.name) for column in ApplicationSessionRecord.__table__.columns}
        db.add(ApplicationSessionRecord(**(values|{'secret_digest':'9'*64})));db.commit()
    before=c.snapshot()
    result=patch(c,add=[],remove=['companies:read'])
    after=c.snapshot()
    assert result.revokedSessions==2 and result.access.assignedPermissions==['assets:read']
    assert set(before['grants'])-set(after['grants'])=={(12,'companies:read')}
    assert set(after['grants'])-set(before['grants'])==set()
    assert dict(after['sessions'])['9'*64] is not None


@pytest.mark.parametrize('change',['expired','revoked'])
def test_expired_or_revoked_actor_cannot_read_or_write(permissions_case,change):
    c=permissions_case
    with c.sql.session() as db:
        row=db.get(ApplicationSessionRecord,c.refs[1].digest)
        if change=='expired':row.absolute_expires_at=NOW-timedelta(seconds=1)
        else:row.revoked_at=NOW
        db.commit()
    before=c.snapshot()
    for operation in (lambda:c.service.read(reference=c.refs[1],company_id=7,user_id=2),lambda:patch(c)):
        with pytest.raises(PermissionAdministrationError) as e:operation()
        assert e.value.status==401
    assert c.snapshot()==before and c.state.calls==0


def test_truthy_qualification_callback_is_not_accepted_as_proof(permissions_case):
    c=permissions_case;before=c.snapshot()
    c.service.guard=lambda connection:True
    with pytest.raises(PermissionAdministrationError) as e:patch(c)
    assert e.value.status==503 and c.state.calls==0 and c.snapshot()==before


@pytest.mark.parametrize('target,status',[(1,403),(4,409),(5,404),(99,404)])
def test_target_admission(permissions_case,target,status):
    c=permissions_case;before=c.snapshot()
    with pytest.raises(PermissionAdministrationError) as e:
        c.service.read(reference=c.refs[1],company_id=7,user_id=target)
    assert e.value.status==status and c.snapshot()==before


@pytest.mark.parametrize('changes',[dict(add=['permissions:manage']),dict(add=['companies:create'])])
def test_protected_and_platform_delta_denied(permissions_case,changes):
    c=permissions_case;before=c.snapshot()
    with pytest.raises(PermissionAdministrationError) as e:patch(c,**changes)
    assert e.value.status==403 and c.snapshot()==before


def test_actor_must_hold_right_and_target_role_must_allow_it(permissions_case):
    c=permissions_case
    with c.sql.session() as db:
        db.execute(delete(MembershipPermissionRecord).where(MembershipPermissionRecord.membership_id==11,
            MembershipPermissionRecord.permission=='predictions:read'));db.commit()
    with pytest.raises(PermissionAdministrationError) as e:patch(c)
    assert e.value.status==403
    with pytest.raises(PermissionAdministrationError) as e:
        c.service.patch(reference=c.refs[1],company_id=7,user_id=3,request=PermissionPatchRequest(
            **(BODY|{'add':['predictions:analyze']})),if_match=permission_etag(13,0))
    assert e.value.status==403


def test_http_strict_contract_headers_success_and_safe_errors(permissions_case):
    c=permissions_case
    response=c.request();assert response.status_code==200,response.text
    assert response.json()['canManagePermissions'] is True and response.headers['etag']==permission_etag(12,0)
    for headers,status in [({},428),({'If-Match':'*'},422),({'If-Match':permission_etag(12,1)},412)]:
        result=c.request('PATCH',headers=headers,json=BODY);assert result.status_code==status,result.text
    response=c.request('PATCH',headers={'If-Match':permission_etag(12,0)},json=BODY|{'actorToken':'synthetic-private'})
    assert response.status_code==422 and 'synthetic-private' not in response.text
    response=c.request('PATCH',headers={'If-Match':permission_etag(12,0)},json=BODY)
    assert response.status_code==200,response.text
    assert response.json()['changed'] and response.headers['cache-control']=='no-store'


def test_http_session_authority_origin_and_method_boundaries(permissions_case):
    c=permissions_case
    assert c.request(authenticated=False).status_code==401
    assert c.request(headers={'Origin':'https://foreign.invalid'}).status_code==403
    assert c.request('POST',json=BODY).status_code==404
    assert c.request(path=PATH+'/extra').status_code==404
    with c.sql.session() as db:
        db.execute(delete(MembershipPermissionRecord).where(MembershipPermissionRecord.membership_id==11,
            MembershipPermissionRecord.permission=='permissions:manage'));db.commit()
    assert c.request().status_code==403


def test_real_qualification_rejects_sqlite_before_any_writer(permissions_case):
    from importlib import reload
    from app import permissions_management_activation as activation
    qualify=reload(activation).qualify
    with permissions_case.sql.engine.connect() as c, pytest.raises(ValueError):qualify(c)


@pytest.mark.parametrize('target,company,status', [(2,2,200),(1,2,403),(2,8,403),(5,2,404)])
def test_dev_admin_one_reader_two_get_and_denial_boundaries(permissions_case,target,company,status):
    """Observed DEV roles/grants, reproduced only in the isolated SQLite fixture.

    A reader target needs no administration grant; self-targeting remains forbidden.
    No PATCH, session creation or live DEV write is used for this regression.
    """
    c=permissions_case
    observed_admin_grants={'assets:read','companies:read','companies:update','measurements:read',
                           'memberships:manage','permissions:manage'}
    with c.sql.session() as db:
        db.add(Company(id=2,name='Synthetic DEV shape',code='DEV-SHAPE'))
        db.execute(delete(MembershipPermissionRecord).where(MembershipPermissionRecord.membership_id==11,
            MembershipPermissionRecord.permission.not_in(observed_admin_grants)))
        db.execute(delete(MembershipPermissionRecord).where(MembershipPermissionRecord.membership_id==12))
        db.execute(update(MembershipRecord).where(MembershipRecord.id==11).values(company_id=2))
        db.execute(update(MembershipRecord).where(MembershipRecord.id==12).values(company_id=2,role='reader'))
        db.commit()
    before=c.snapshot();commits=c.state.commits
    profile=c.request(path='/api/v1/auth/me')
    assert profile.status_code==200 and profile.json()['userId']==1
    membership=next(m for m in profile.json()['companies'] if m['companyId']==2)
    assert set(membership['permissions'])==observed_admin_grants
    path=f'/api/v1/professional/users/{target}/permissions'
    response=c.request(path=path,headers={'X-Company-ID':str(company)})
    assert response.status_code==status
    if status==200:
        body=response.json()
        assert body['userId']==2 and body['companyId']==2 and body['role']=='reader'
        assert body['canManagePermissions'] is True
        assert body['assignedPermissions']==[]
        assert 'companies:read' in body['delegablePermissions']
        assert 'permissions:manage' not in body['delegablePermissions']
        assert response.headers['etag']==body['etag']
    elif status==403:
        assert response.json()=={'detail':'PERMISSION_ADMINISTRATION_FORBIDDEN'}
    else:
        assert response.json()=={'detail':'COLLABORATOR_UNAVAILABLE'}
    assert c.state.calls==0 and c.state.commits==commits
    assert c.snapshot()==before
