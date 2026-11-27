"""Purpose binding for existing AUTH-MVP sessions, never a second user store."""
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, Integer, String, Uuid, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm import Base
from app.models.application_session import ApplicationSessionRecord
from app.models.local_credential import LocalCredentialRecord
from app.models.company_invitation import CompanyInvitationRecord


class InvitationIdentityRecord(Base):
    __tablename__ = 'invitation_identity_proofs'
    __table_args__ = (
        UniqueConstraint('invitation_id', name='uq_invitation_identity_once'),
        ForeignKeyConstraint(['session_digest'], ['application_sessions.secret_digest'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['invitation_id'], ['company_invitations.id'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['user_id'], ['local_users.id'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['credential_id'], ['local_credentials.credential_id'], ondelete='RESTRICT'),
        CheckConstraint('company_id > 0 AND user_id > 0', name='ck_invitation_identity_ids'),
        CheckConstraint("session_digest ~ '^[0-9a-f]{64}$'", name='ck_invitation_identity_digest'),
        CheckConstraint("email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254", name='ck_invitation_identity_email'),
        CheckConstraint("created_at < expires_at AND expires_at <= created_at + interval '5 minutes'",
                        name='ck_invitation_identity_times'),
        CheckConstraint('used_at IS NULL OR (created_at <= used_at AND used_at < expires_at)',
                        name='ck_invitation_identity_use'),
        CheckConstraint('created_at <= email_verified_at AND email_verified_at < expires_at',
                        name='ck_invitation_identity_email_time'),
    )
    session_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    invitation_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    company_id: Mapped[int] = mapped_column(Integer, nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False)
    credential_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    email_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
