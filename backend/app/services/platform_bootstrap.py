"""Trusted operator-only bootstrap/revocation; never exposed by HTTP."""
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import select,text,update
from app.local_auth import normalize_email,verify_locked_local_credential,hash_password,LOCAL_ISSUER
from app.models.local_credential import LocalCredentialRecord
from app.models.professional_account import LocalUserRecord,ExternalIdentityRecord,MembershipRecord
from app.models.platform_admin import PlatformAdministrator,PlatformEntitlement,PlatformAudit
from app.models.application_session import ApplicationSessionRecord
from app.schemas.platform_admin import BootstrapPlan

def operator_identity(db,email,password):
    if db.execute(text('SELECT current_user')).scalar_one()!='ui47_migrator':raise ValueError('OWNER_OPERATOR_REQUIRED')
    email=normalize_email(email)
    user_id=db.scalar(select(LocalCredentialRecord.user_id).where(LocalCredentialRecord.email==email))
    if user_id is None:raise ValueError('OPERATOR_IDENTITY_REQUIRED')
    return email,user_id

def verify_operator(db,user_id,email,password):
    state=db.scalar(select(LocalUserRecord.state).where(LocalUserRecord.id==user_id).with_for_update())
    if state!='active':raise ValueError('OPERATOR_IDENTITY_REQUIRED')
    verify_locked_local_credential(db,user_id=user_id,email=email,password=password,dummy_hash=hash_password('invalid-operator-dummy-value'))

def bootstrap_first(db,*,operator_email,operator_password,plan:BootstrapPlan,beneficiary_password):
    plan=BootstrapPlan.model_validate(plan.model_dump());email=normalize_email(plan.email)
    operator_email,operator=operator_identity(db,operator_email,operator_password)
    if email==operator_email:raise ValueError('DISTINCT_OPERATOR_REQUIRED')
    db.execute(text('LOCK TABLE public.platform_administrators IN EXCLUSIVE MODE'))
    if db.scalar(select(PlatformAdministrator.user_id).limit(1)) is not None:raise ValueError('FIRST_ADMIN_ALREADY_PROVISIONED')
    verify_operator(db,operator,operator_email,operator_password)
    if db.scalar(select(LocalCredentialRecord.user_id).where(LocalCredentialRecord.email==email)) is not None:raise ValueError('EXISTING_ACCOUNT_REFUSED')
    from app.models.company import Company
    companies=set(db.scalars(select(Company.id).where(Company.id.in_({e.company_id for e in plan.entitlements}))).all())
    if companies!={e.company_id for e in plan.entitlements}:raise ValueError('COMPANY_UNAVAILABLE')
    password_hash=hash_password(beneficiary_password)
    user=LocalUserRecord(state='active');db.add(user);db.flush()
    credential_id=uuid4();identity=ExternalIdentityRecord(user_id=user.id,issuer=LOCAL_ISSUER,subject=str(credential_id));db.add(identity);db.flush()
    db.add(LocalCredentialRecord(user_id=user.id,credential_id=credential_id,external_identity_id=identity.id,email=email,password_hash=password_hash))
    db.add(PlatformAdministrator(user_id=user.id,state='active',capabilities=sorted(plan.capabilities)));db.flush()
    for e in plan.entitlements:db.add(PlatformEntitlement(user_id=user.id,**e.model_dump()))
    audit=str(uuid4());db.add(PlatformAudit(id=audit,event='bootstrap',actor_user_id=operator,target_user_id=user.id,company_id=None,
        occurred_at=datetime.now(timezone.utc),reason=plan.reason,details=dict(policyVersion='platform-administration-v1',plan=plan.model_dump())))
    db.flush()
    if db.scalar(select(MembershipRecord.id).where(MembershipRecord.user_id==user.id)) is not None:raise ValueError('NO_TENANT_MEMBERSHIP_EXPECTED')
    return dict(userId=user.id,auditEventId=audit)

def revoke_authority(db,*,operator_email,operator_password,target_user_id,reason):
    if not 8<=len(reason)<=500 or reason!=reason.strip() or any(ord(c)<32 or ord(c)==127 for c in reason):raise ValueError('INVALID_REASON')
    email,operator=operator_identity(db,operator_email,operator_password)
    if operator==target_user_id:raise ValueError('SELF_MODIFICATION')
    db.execute(select(LocalUserRecord.id).where(LocalUserRecord.id.in_(sorted((operator,target_user_id)))).order_by(LocalUserRecord.id).with_for_update()).all()
    verify_operator(db,operator,email,operator_password)
    principal=db.scalar(select(PlatformAdministrator).where(PlatformAdministrator.user_id==target_user_id).with_for_update())
    if principal is None or principal.state!='active':raise ValueError('ACTIVE_AUTHORITY_REQUIRED')
    principal.state='revoked'
    db.execute(select(ApplicationSessionRecord.secret_digest).where(ApplicationSessionRecord.user_id==target_user_id,
        ApplicationSessionRecord.revoked_at.is_(None)).order_by(ApplicationSessionRecord.secret_digest).with_for_update()).all()
    now=datetime.now(timezone.utc)
    count=db.execute(update(ApplicationSessionRecord).where(ApplicationSessionRecord.user_id==target_user_id,
        ApplicationSessionRecord.revoked_at.is_(None)).values(revoked_at=now)).rowcount
    audit=str(uuid4());db.add(PlatformAudit(id=audit,event='authority_revoked',actor_user_id=operator,target_user_id=target_user_id,
        company_id=None,occurred_at=now,reason=reason,details=dict(revokedSessions=count)))
    db.flush();return dict(userId=target_user_id,auditEventId=audit,revokedSessions=count)
