"""Current display labels; callers must authorize the specific context first."""
import re
from sqlalchemy import select
from app.models.professional_account import LocalUserRecord, MembershipRecord
from app.models.local_credential import LocalCredentialRecord

def identity_label(*, first_name=None, last_name=None, full_name=None, email=None):
    """Choose one current label; no guessed identity or email from external subjects."""
    def clean(value):
        result = ' '.join(value.split()) if isinstance(value, str) else ''
        return result if len(result) <= 254 and not re.search(r'[\x00-\x1f\x7f]', result) else ''
    first, last = clean(first_name), clean(last_name)
    combined = clean(f'{first} {last}') if first and last else ''
    return combined or clean(full_name) or clean(email) or None


def member_identities(db, company_id, participants, *, active_only=True, role=None):
    if not participants:
        return []
    # One bounded query AFTER R102 scope authorization. Never select password hashes,
    # external subjects, invitations or any user's identity outside this company.
    statement = (select(LocalUserRecord.id.label('identity_user_id'), LocalCredentialRecord.email)
        .select_from(LocalUserRecord)
        .join(MembershipRecord, MembershipRecord.user_id == LocalUserRecord.id)
        .join(LocalCredentialRecord, LocalCredentialRecord.user_id == LocalUserRecord.id)
        .where(MembershipRecord.company_id == company_id, LocalUserRecord.id.in_(participants)))
    if active_only:
        statement = statement.where(MembershipRecord.state == 'active', LocalUserRecord.state == 'active')
    if role is not None:
        statement = statement.where(MembershipRecord.role == role)
    rows = db.execute(statement.order_by(LocalUserRecord.id)).mappings().all()
    # The current user model has no persisted name fields. Local email is the
    # only available display source; names can be preferred here when supported.
    return [dict(user_id=row['identity_user_id'], label=label) for row in rows
            if (label := identity_label(email=row['email']))]


def self_identity(db, user_id):
    # Only call after verifying this caller. No global-directory endpoint.
    return identity_label(email=db.execute(select(LocalCredentialRecord.email).where(
        LocalCredentialRecord.user_id == user_id)).scalar_one_or_none())

def member_labels(db, company_id, participants, *, active_only=True, role=None):
    return {row['user_id']: row['label'] for row in member_identities(
        db,company_id,participants,active_only=active_only,role=role)}
