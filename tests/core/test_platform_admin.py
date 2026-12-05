"""Isolated SQL/HTTP doubles; never evidence of real PostgreSQL locking."""
from copy import deepcopy
from datetime import timedelta
from types import SimpleNamespace as NS
from unittest.mock import Mock
from contextlib import contextmanager
import pytest
from app.core.platform_policy import delegation_error,COMPANY_ACCESS
from app.core.caller_session import CallerForbidden
from app.models.platform_admin import PlatformSession,PlatformAdministrator
from app.services.platform_login import PlatformPasswordLogin
from app.services.platform_admin import PlatformService,PlatformError
from app.api.routes.platform_admin import create_platform_router
from app.application_session_store import session_reference
from app.schemas.platform_admin import BootstrapPlan
from app.schemas.company_permissions import PermissionPatchRequest
from core.test_local_auth import case,LocalSession,authenticate
from core.test_application_session_store import Result

RIGHTS={(101,COMPANY_ACCESS):(False,False),(101,'maintenance:write'):(True,True)}

def policy(**changes):
    args=dict(actor_id=17,target_id=18,target_role='company_admin',target_active=True,company_id=101,permission='maintenance:write',entitlements=RIGHTS)
    args.update(changes);return delegation_error(**args)

@pytest.mark.parametrize('changes,expected',[
 ({},None),({'remove':True},None),({'actor_id':18},'SELF_MODIFICATION'),
 ({'target_role':'reader'},'TARGET_INELIGIBLE'),({'target_active':False},'TARGET_INELIGIBLE'),
 ({'company_id':102},'COMPANY_FORBIDDEN'),({'permission':'permissions:manage'},'PERMISSION_NOT_DELEGABLE'),
 ({'permission':'assets:read'},'DELEGATION_FORBIDDEN'),
 ({'remove':True,'entitlements':{(101,COMPANY_ACCESS):(False,False),(101,'maintenance:write'):(True,False)}},'DELEGATION_FORBIDDEN')])
def test_policy(changes,expected):assert policy(**changes)==expected

class PlatformSql(LocalSession):
    def __init__(self,h):super().__init__(h);self.markers=deepcopy(h.markers)
    def scalar(self,q):return self.execute(q).scalar_one_or_none()
    def scalars(self,q):return self.execute(q).scalars()
    def execute(self,q,params=None):
        sql=str(q)
        if 'platform_administrators' in sql:
            return Result(values=[self.h.principal] if self.h.principal else [])
        if 'platform_sessions' in sql:
            found=[r for r in self.markers.values() if self._matches(q,r)]
            return Result(values=[r['user_id'] for r in found])
        if 'platform_entitlements' in sql:return Result(values=[])
        return super().execute(q,params)
    def add(self,row):
        assert isinstance(row,PlatformSession)
        self.markers[row.secret_digest]=dict(secret_digest=row.secret_digest,user_id=row.user_id)
    def flush(self):pass
    def commit(self):super().commit();self.h.markers=deepcopy(self.markers)

@pytest.fixture
def platform(case):
    case.h.principal=NS(user_id=17,state='active',capabilities=['directory:read','permissions:read','permissions:write'])
    case.h.markers={};case.h.runtime._factory=lambda:PlatformSql(case.h)
    login=PlatformPasswordLogin(runtime=case.runtime,qualification_guard=case.profile.qualification_guard,enabled=True,clock=lambda:case.h.now)
    case.app.include_router(create_platform_router(runtime=case.runtime,profile=case.profile,login=login))
    return case

def platform_login(c):return c.request('POST','/api/v1/platform/auth/login',json=dict(email='pilot1@example.invalid',password=c.passwords[17]))

def test_platform_without_membership_never_grants_industrial_access(platform):
    c=platform;c.h.memberships=[];c.h.permissions=[]
    assert authenticate(c).status_code==401
    reply=platform_login(c);assert reply.status_code==200
    token=reply.json()['session_token'];assert len(c.h.markers)==1
    response=c.request('GET','/api/v1/platform/profile',token=token)
    assert response.status_code==200 and response.json()['companyIds']==[]
    caller=c.runtime.current_caller(reference=session_reference(token),now=c.h.now)
    from app.core.authorization import Permission
    assert not c.runtime._allowed(caller,101,(Permission.ASSETS_READ,))
    assert c.request('GET','/api/v1/platform/companies/101/administrators',token=token).status_code==403

@pytest.mark.parametrize('principal',[None,NS(user_id=17,state='revoked',capabilities=['directory:read']),NS(user_id=17,state='active',capabilities=['permissions:write'])])
def test_ordinary_or_revoked_login_rejected(platform,principal):
    platform.h.principal=principal
    assert platform_login(platform).status_code==401
    assert not platform.h.rows and not platform.h.markers

def test_ordinary_session_cannot_use_platform_even_for_authority(platform):
    c=platform;response=authenticate(c);assert response.status_code==200
    assert c.request('GET','/api/v1/platform/profile',token=response.json()['session_token']).status_code==403

def test_freshness_revocation_and_origin(platform):
    c=platform;token=platform_login(c).json()['session_token']
    assert c.request('GET','/api/v1/platform/profile',token=token,headers={'Origin':'https://foreign.invalid'}).status_code==403
    assert c.request('GET','/api/v1/platform/profile',token=token,headers={'X-Company-ID':'101'}).status_code==403
    c.h.now+=timedelta(minutes=11);c.h.server_now=c.h.now
    assert c.request('GET','/api/v1/platform/profile',token=token).status_code==428

def test_password_and_marker_share_atomic_session_creation(platform):
    c=platform;c.h.failure='commit_before'
    assert platform_login(c).status_code==503
    assert not c.h.rows and not c.h.markers

@pytest.mark.parametrize('extra',[{'role':'super_admin'},{'capabilities':['*']},{'email':'bad'}])
def test_bootstrap_plan_rejects_implicit_or_invalid_privileges(extra):
    plan=dict(email='platform@example.invalid',capabilities=['directory:read'],entitlements=[dict(company_id=101,permission=COMPANY_ACCESS,can_add=False,can_remove=False)],reason='Approved operator request')
    plan.update(extra)
    with pytest.raises(ValueError):BootstrapPlan.model_validate(plan)

def test_bootstrap_plan_requires_explicit_company_access():
    with pytest.raises(ValueError):BootstrapPlan.model_validate(dict(email='platform@example.invalid',capabilities=['directory:read'],entitlements=[dict(company_id=101,permission='maintenance:write',can_add=True,can_remove=True)],reason='Approved operator request'))

class Transaction:
    def __init__(self):self.pending=[];self.committed=[];self.fail=False
    def commit(self):
        if self.fail:raise RuntimeError('private')
        self.committed=list(self.pending)

@contextmanager
def transaction(db):
    try:yield db
    finally:db.pending=[]

def write_case():
    db=Transaction();runtime=NS(sql=NS(session=lambda:transaction(db)),_configure=lambda db:None)
    def writer(db,**kw):db.pending.extend(['grant','version','audit','revoke']);return dict(next_version=5,audit_event_id='audit',revoked_sessions=2)
    service=PlatformService(runtime,writer=writer);service.actor=lambda *a:(17,['permissions:write'],RIGHTS)
    service.detail=lambda *a:dict(version=5)
    return db,service

@pytest.mark.parametrize('remove',[False,True])
def test_writer_receipt_only_after_commit(remove):
    db,s=write_case();req=PermissionPatchRequest(add=[] if remove else ['maintenance:write'],remove=['maintenance:write'] if remove else [],reason='Approved operator request')
    result=s.patch(NS(digest='a'*64),company_id=101,target_id=18,request=req,etag='"permissions-v1-51-4"')
    assert result['changed'] and result['revokedSessions']==2 and db.committed==['grant','version','audit','revoke']

def test_failed_postcheck_rolls_back_whole_operation():
    db,s=write_case();s.detail=lambda *a:dict(version=7)
    with pytest.raises(PlatformError):s.patch(NS(digest='a'*64),company_id=101,target_id=18,request=Mock(),etag='"permissions-v1-51-4"')
    assert not db.committed and not db.pending

def test_uncertain_commit_never_reports_success():
    db,s=write_case();db.fail=True
    with pytest.raises(PlatformError,match='PLATFORM_COMMIT_UNCERTAIN'):s.patch(NS(digest='a'*64),company_id=101,target_id=18,request=Mock(),etag='"permissions-v1-51-4"')

@pytest.mark.parametrize('code,status',[('ADMIN01_VERSION_CONFLICT',412),('ADMIN01_FORBIDDEN',403),('ADMIN01_REAUTHENTICATION_REQUIRED',428)])
def test_writer_private_errors_mapped(code,status):
    db,s=write_case()
    class DbFailure(Exception):pass
    error=DbFailure();error.orig=NS(diag=NS(message_primary=code))
    def fail(*a,**kw):raise error
    s.writer=fail
    with pytest.raises(PlatformError) as e:s.patch(NS(digest='a'*64),company_id=101,target_id=18,request=Mock(),etag='"permissions-v1-51-4"')
    assert e.value.status==status and not db.committed

@pytest.fixture
def bootstrap_db(monkeypatch):
    from sqlalchemy import create_engine,MetaData
    from sqlalchemy.orm import Session
    from app.models.company import Company
    from app.models.professional_account import LocalUserRecord,ExternalIdentityRecord,MembershipRecord
    from app.models.local_credential import LocalCredentialRecord
    from app.models.platform_admin import PlatformEntitlement,PlatformAudit
    from app.local_auth import hash_password,LOCAL_ISSUER
    from uuid import uuid4
    import socket
    monkeypatch.setattr(socket,'create_connection',lambda *a,**k:(_ for _ in ()).throw(AssertionError('No live database')))
    engine=create_engine('sqlite://');metadata=MetaData()
    for model in (Company,LocalUserRecord,ExternalIdentityRecord,MembershipRecord,LocalCredentialRecord,PlatformAdministrator,PlatformEntitlement,PlatformAudit):model.__table__.to_metadata(metadata)
    metadata.create_all(engine)
    class OperatorSession(Session):
        def execute(self,statement,*a,**kw):
            if str(statement)=='SELECT current_user':return NS(scalar_one=lambda:'ui47_migrator')
            if str(statement).startswith('LOCK TABLE'):return None # SQL lock not qualified by SQLite
            return super().execute(statement,*a,**kw)
    with OperatorSession(engine,autoflush=False) as db:
        db.add(Company(id=101,name='Synthetic client',code='TEST'))
        db.add(LocalUserRecord(id=17,state='active'));db.flush()
        cid=uuid4();ext=ExternalIdentityRecord(user_id=17,issuer=LOCAL_ISSUER,subject=str(cid));db.add(ext);db.flush()
        db.add(LocalCredentialRecord(user_id=17,credential_id=cid,external_identity_id=ext.id,email='operator@example.invalid',password_hash=hash_password('synthetic-operator-secret')));db.commit()
        yield db
    engine.dispose()

def bootstrap_plan(**extra):
    data=dict(email='new-platform@example.invalid',capabilities=['directory:read','permissions:write'],entitlements=[dict(company_id=101,permission=COMPANY_ACCESS,can_add=False,can_remove=False),dict(company_id=101,permission='maintenance:write',can_add=True,can_remove=True)],reason='Explicit operator approval')
    data.update(extra);return BootstrapPlan.model_validate(data)

def do_bootstrap(db,**extra):
    from app.services.platform_bootstrap import bootstrap_first
    args=dict(operator_email='operator@example.invalid',operator_password='synthetic-operator-secret',beneficiary_password='synthetic-beneficiary-secret',plan=bootstrap_plan())
    args.update(extra);return bootstrap_first(db,**args)

def test_bootstrap_distinct_identity_audit_no_tenant_membership(bootstrap_db):
    from sqlalchemy import select
    from app.models.platform_admin import PlatformAudit,PlatformEntitlement
    from app.models.professional_account import MembershipRecord
    db=bootstrap_db;result=do_bootstrap(db)
    assert result['userId']!=17
    assert db.scalar(select(MembershipRecord.id).where(MembershipRecord.user_id==result['userId'])) is None
    audit=db.get(PlatformAudit,result['auditEventId']);assert audit.actor_user_id==17 and audit.target_user_id==result['userId']
    assert len(db.scalars(select(PlatformEntitlement)).all())==2
    db.rollback()
    assert db.get(PlatformAudit,result['auditEventId']) is None and db.get(PlatformAdministrator,result['userId']) is None

@pytest.mark.parametrize('extra',[
 {'operator_password':'wrong-password'},
 {'plan':bootstrap_plan(email='operator@example.invalid')},
 {'beneficiary_password':'short'},
 {'plan':bootstrap_plan(entitlements=[dict(company_id=999,permission=COMPANY_ACCESS,can_add=False,can_remove=False)])}])
def test_bootstrap_refuses_without_partial_account(bootstrap_db,extra):
    from sqlalchemy import select,func
    from app.models.professional_account import LocalUserRecord
    from app.models.platform_admin import PlatformAudit
    db=bootstrap_db
    with pytest.raises(ValueError):do_bootstrap(db,**extra)
    db.rollback()
    assert db.scalar(select(func.count()).select_from(LocalUserRecord))==1
    assert db.scalar(select(func.count()).select_from(PlatformAudit))==0

def test_bootstrap_only_once(bootstrap_db):
    db=bootstrap_db;do_bootstrap(db)
    with pytest.raises(ValueError,match='FIRST_ADMIN_ALREADY_PROVISIONED'):do_bootstrap(db)
    db.rollback()

def test_generated_migration_is_independent_and_writer_scoped():
    import admin01
    sql=admin01.render()
    assert 'platform_alembic_version' in sql and 'r102_' not in sql
    assert 'UPDATE public.alembic_version' not in sql
    assert 'SECURITY DEFINER' in sql and 'FROM PUBLIC' in sql
    assert 'FOR UPDATE' in sql and 'ADMIN01_VERSION_CONFLICT' in sql
    assert 'ADMIN01_AUDIT_IMMUTABLE' in sql
    assert 'ALTER TABLE public.membership_permissions' not in sql
    assert 'admin01_lock_authority' in sql and 'FOR SHARE' in sql
    # Structural evidence only, not PostgreSQL runtime proof.


def test_real_detail_queries_are_scoped_and_protect_authorities(bootstrap_db):
    from app.models.professional_account import LocalUserRecord,MembershipRecord,MembershipPermissionRecord
    from app.models.company_permission_management import MembershipPermissionVersion
    db=bootstrap_db
    MembershipPermissionRecord.__table__.create(db.bind)
    MembershipPermissionVersion.__table__.create(db.bind)
    db.add(LocalUserRecord(id=18,state='active'))
    db.add(MembershipRecord(id=51,user_id=18,company_id=101,role='company_admin',state='active'));db.flush()
    db.add(MembershipPermissionRecord(membership_id=51,role='company_admin',permission='assets:read'));db.flush()
    service=PlatformService(NS())
    result=service.detail(db,17,['permissions:write'],RIGHTS,101,18)
    assert result['addablePermissions']==['maintenance:write'] and result['assignedPermissions']==['assets:read']
    assert result['effectivePermissions']==['assets:read'] and result['version']==0
    assert service.detail(db,18,['permissions:write'],RIGHTS,101,18)['addablePermissions']==[]
    with pytest.raises(CallerForbidden):service.detail(db,17,['permissions:write'],RIGHTS,102,18)
    assert service.detail(db,17,[],RIGHTS,101,18)['addablePermissions']==[]
    db.rollback()


def test_bootstrap_existing_other_account_is_not_overwritten(bootstrap_db):
    from uuid import uuid4
    from app.models.professional_account import LocalUserRecord,ExternalIdentityRecord
    from app.models.local_credential import LocalCredentialRecord
    from app.local_auth import LOCAL_ISSUER,hash_password
    db=bootstrap_db;db.add(LocalUserRecord(id=18,state='active'));db.flush()
    cid=uuid4();identity=ExternalIdentityRecord(user_id=18,issuer=LOCAL_ISSUER,subject=str(cid));db.add(identity);db.flush()
    db.add(LocalCredentialRecord(user_id=18,credential_id=cid,external_identity_id=identity.id,email='new-platform@example.invalid',password_hash=hash_password('existing-beneficiary-secret')));db.commit()
    before=db.get(LocalCredentialRecord,18).password_hash
    with pytest.raises(ValueError,match='EXISTING_ACCOUNT_REFUSED'):do_bootstrap(db)
    db.rollback();assert db.get(LocalCredentialRecord,18).password_hash==before
