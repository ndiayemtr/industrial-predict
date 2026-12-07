"""Scoped platform reads and bounded SQL writer. No tenant authorization shortcut."""
from app.services.user_identity import member_labels
from uuid import uuid4
from sqlalchemy import select,text
from app.core.platform_policy import CAPABILITIES,COMPANY_ACCESS,POLICY_VERSION,AUTH_FRESHNESS,delegation_error
from app.core.caller_session import CallerForbidden,CallerUnauthenticated,CallerProviderUnavailable
from app.models.platform_admin import PlatformAdministrator,PlatformEntitlement,PlatformSession
from app.models.professional_account import LocalUserRecord,MembershipRecord,MembershipPermissionRecord
from app.models.company import Company
from app.models.company_permission_management import MembershipPermissionVersion
from app.schemas.company_permissions import permission_etag,parse_permission_etag

class PlatformError(Exception):
    def __init__(self,status,code):self.status,self.code=status,code;super().__init__(code)

def sql_writer(db,*,reference,company_id,target_id,member,version,request):
    return dict(db.execute(text('SELECT * FROM public.admin01_change_permissions(:ref,:company,:target,:member,:version,CAST(:add AS text[]),CAST(:remove AS text[]),:reason,:audit)'),
        dict(ref=reference.digest,company=company_id,target=target_id,member=member,version=version,
             add=request.add,remove=request.remove,reason=request.reason,audit=str(uuid4()))).mappings().one())

class PlatformService:
    def __init__(self,runtime,writer=sql_writer):self.runtime,self.writer=runtime,writer
    def actor(self,db,reference,capability):
        now=self.runtime.clock()
        caller=self.runtime._caller(db,reference,now)
        _,record,_=self.runtime.sessions._load(db,reference)
        if now<record.authenticated_at or now-record.authenticated_at>AUTH_FRESHNESS:raise PlatformError(428,'PLATFORM_REAUTHENTICATION_REQUIRED')
        # Locks are retained by the bounded owner helper; runtime cannot UPDATE authority tables.
        db.execute(text('SELECT public.admin01_lock_authority(:user)'),{'user':caller.identity.user_id})
        _,record,_=self.runtime.sessions._load(db,reference)
        now=self.runtime.clock()
        if now<record.authenticated_at or now-record.authenticated_at>AUTH_FRESHNESS:raise PlatformError(428,'PLATFORM_REAUTHENTICATION_REQUIRED')
        principal=db.scalar(select(PlatformAdministrator).where(PlatformAdministrator.user_id==caller.identity.user_id))
        marker=db.scalar(select(PlatformSession.user_id).where(PlatformSession.secret_digest==reference.digest))
        if principal is None or principal.state!='active' or marker!=caller.identity.user_id:raise CallerForbidden()
        if not set(principal.capabilities)<=CAPABILITIES or capability not in principal.capabilities:raise CallerForbidden()
        entitlements=db.scalars(select(PlatformEntitlement).where(PlatformEntitlement.user_id==caller.identity.user_id)).all()
        return caller.identity.user_id,principal.capabilities,{(e.company_id,e.permission):(e.can_add,e.can_remove) for e in entitlements}
    def profile(self,reference):
        with self.runtime.sql.session() as db:
            self.runtime._configure(db);actor,caps,rights=self.actor(db,reference,'directory:read')
            _,record,_=self.runtime.sessions._load(db,reference)
            return dict(userId=actor,capabilities=sorted(caps),companyIds=sorted({c for c,p in rights if p==COMPANY_ACCESS}),policyVersion=POLICY_VERSION,reauthenticateAt=(record.authenticated_at+AUTH_FRESHNESS).isoformat())
    def read(self,reference,*,company_id=None,target_id=None,page=1):
        with self.runtime.sql.session() as db:
            self.runtime._configure(db)
            cap='directory:read' if company_id is None else 'admins:read' if target_id is None else 'permissions:read'
            actor,caps,rights=self.actor(db,reference,cap)
            companies=sorted({c for c,p in rights if p==COMPANY_ACCESS})
            if company_id is None:
                rows=db.execute(select(Company.id,Company.name,Company.code).where(Company.id.in_(companies)).order_by(Company.id).offset((page-1)*20).limit(21)).mappings().all()
                return dict(items=[dict(r) for r in rows[:20]],page=page,hasMore=len(rows)>20)
            if company_id not in companies:raise CallerForbidden()
            if target_id is None:
                rows=db.execute(select(MembershipRecord.user_id,LocalUserRecord.state.label('account_state'),MembershipRecord.state.label('membership_state')).join(LocalUserRecord,LocalUserRecord.id==MembershipRecord.user_id)
                    .where(MembershipRecord.company_id==company_id,MembershipRecord.role=='company_admin').order_by(MembershipRecord.user_id).offset((page-1)*20).limit(21)).mappings().all()
                labels=member_labels(db,company_id,{r['user_id'] for r in rows[:20]},active_only=False,role='company_admin')
                return dict(items=[dict(r) | ({'displayName':labels[r['user_id']]} if r['user_id'] in labels else {}) for r in rows[:20]],companyId=company_id,page=page,hasMore=len(rows)>20)
            return self.detail(db,actor,caps,rights,company_id,target_id)
    def detail(self,db,actor,caps,rights,company,target):
        if (company,COMPANY_ACCESS) not in rights:raise CallerForbidden()
        # One PostgreSQL statement/snapshot ties grants and version to the same target state.
        rows=db.execute(select(MembershipRecord,LocalUserRecord.state,MembershipPermissionVersion.version,MembershipPermissionRecord.permission)
            .join(LocalUserRecord,LocalUserRecord.id==MembershipRecord.user_id)
            .outerjoin(MembershipPermissionVersion,MembershipPermissionVersion.membership_id==MembershipRecord.id)
            .outerjoin(MembershipPermissionRecord,MembershipPermissionRecord.membership_id==MembershipRecord.id)
            .where(MembershipRecord.company_id==company,MembershipRecord.user_id==target,MembershipRecord.role=='company_admin')).all()
        if not rows:raise PlatformError(404,'PLATFORM_TARGET_UNAVAILABLE')
        member,state,stored_version,_=rows[0]
        assigned=sorted(row[3] for row in rows if row[3] is not None)
        from app.core.professional_permission_delegation import prepared_role_ceiling,DELEGABLE_PERMISSIONS
        from app.core.authorization import Role
        if not set(assigned)<=prepared_role_ceiling(Role.COMPANY_ADMIN):raise CallerProviderUnavailable()
        version=stored_version if stored_version is not None else 0
        def allowed(p,remove):
            return 'permissions:write' in caps and delegation_error(actor_id=actor,target_id=target,target_role=member.role,
              target_active=state=='active' and member.state=='active',company_id=company,permission=p,entitlements=rights,remove=remove) is None
        return dict(companyId=company,userId=target,membershipId=member.id,role=member.role,
            accountState=state,membershipState=member.state,assignedPermissions=assigned,
            effectivePermissions=assigned if state==member.state=='active' else [],
            addablePermissions=sorted(p for p in DELEGABLE_PERMISSIONS if allowed(p,False)),
            removablePermissions=sorted(p for p in DELEGABLE_PERMISSIONS if allowed(p,True)),
            version=version,etag=permission_etag(member.id,version),policyVersion=POLICY_VERSION)
    def patch(self,reference,*,company_id,target_id,request,etag):
        if etag is None:raise PlatformError(428,'PLATFORM_PRECONDITION_REQUIRED')
        try:member,version=parse_permission_etag(etag)
        except ValueError:raise PlatformError(422,'PLATFORM_INVALID_PRECONDITION') from None
        phase='work'
        try:
            with self.runtime.sql.session() as db:
                self.runtime._configure(db)
                # The SQL writer admits actor/scope before locking both users in sorted order.
                receipt=self.writer(db,reference=reference,company_id=company_id,target_id=target_id,member=member,version=version,request=request)
                actor,caps,rights=self.actor(db,reference,'permissions:write')
                after=self.detail(db,actor,caps,rights,company_id,target_id)
                if after['version']!=receipt['next_version']:raise CallerProviderUnavailable()
                changed=receipt['audit_event_id'] is not None
                if changed and after['version']<=version:raise CallerProviderUnavailable()
                result=dict(changed=changed,previousVersion=version,access=after,auditEventId=receipt['audit_event_id'],revokedSessions=receipt['revoked_sessions'])
                phase='commit';db.commit();return result
        except (PlatformError,CallerForbidden,CallerUnauthenticated):raise
        except Exception as error:
            code=getattr(getattr(getattr(error,'orig',None),'diag',None),'message_primary',None)
            errors={'ADMIN01_FORBIDDEN':403,'ADMIN01_SESSION_REQUIRED':401,'ADMIN01_REAUTHENTICATION_REQUIRED':428,
                'ADMIN01_VERSION_CONFLICT':412,'ADMIN01_TARGET_UNAVAILABLE':404,'ADMIN01_INVALID_REQUEST':422}
            if phase=='work' and code in errors:raise PlatformError(errors[code],code) from None
            raise PlatformError(503,'PLATFORM_COMMIT_UNCERTAIN' if phase=='commit' else 'PLATFORM_UNAVAILABLE') from None
