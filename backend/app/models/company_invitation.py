"""Preparatory metadata only; no registration in runtime schema or automatic DDL."""
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, Index, Integer, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm import Base


class CompanyInvitationRecord(Base):
    __tablename__ = 'company_invitations'
    __table_args__ = (
        ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['author_id'], ['local_users.id'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['accepted_by'], ['local_users.id'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['membership_id'], ['company_memberships.id'], ondelete='RESTRICT'),
        CheckConstraint('company_id > 0 AND author_id > 0', name='ck_invitations_positive_ids'),
        CheckConstraint("email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254", name='ck_invitations_email'),
        CheckConstraint("requested_role IS NULL OR requested_role IN ('reader','technician','company_admin')",
                        name='ck_invitations_role'),
        CheckConstraint("state IN ('pending','accepted','expired','revoked')", name='ck_invitations_state'),
        CheckConstraint("length(secret_digest) = 64 AND secret_digest ~ '^[0-9a-f]{64}$'", name='ck_invitations_digest'),
        CheckConstraint('created_at < expires_at', name='ck_invitations_times'),
        CheckConstraint("delivery_state IN ('created','requested','transport_accepted','failed')",
                        name='ck_invitations_delivery_state'),
        CheckConstraint("(delivery_state='created' AND delivery_requested_at IS NULL) OR "
                        "(delivery_state<>'created' AND delivery_requested_at IS NOT NULL "
                        "AND created_at <= delivery_requested_at AND delivery_requested_at < expires_at)",
                        name='ck_invitations_delivery_request'),
        CheckConstraint("(delivery_state='transport_accepted' AND transport_accepted_at IS NOT NULL "
                        "AND delivery_channel_id IS NOT NULL AND delivery_requested_at <= transport_accepted_at "
                        "AND transport_accepted_at < expires_at) OR (delivery_state<>'transport_accepted' "
                        "AND transport_accepted_at IS NULL AND delivery_channel_id IS NULL)",
                        name='ck_invitations_delivery_acceptance'),
        CheckConstraint("email_verified_at IS NULL OR (delivery_state='transport_accepted' "
                        "AND transport_accepted_at <= email_verified_at AND email_verified_at < expires_at)",
                        name='ck_invitations_email_verification'),
        CheckConstraint("(state = 'accepted' AND requested_role IS NOT NULL AND accepted_at IS NOT NULL "
                        "AND accepted_by IS NOT NULL AND accepted_by > 0 AND membership_id IS NOT NULL "
                        "AND membership_id > 0 AND created_at <= accepted_at AND accepted_at < expires_at) OR "
                        "(state <> 'accepted' AND accepted_at IS NULL AND accepted_by IS NULL AND membership_id IS NULL)",
                        name='ck_invitations_acceptance'),
        Index('uq_invitations_pending_recipient', 'company_id', 'email', unique=True,
              postgresql_where=text("state = 'pending'")),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    author_id: Mapped[int] = mapped_column(Integer, nullable=False)
    requested_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    secret_digest: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    membership_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    delivery_state: Mapped[str] = mapped_column(String(24), nullable=False)
    delivery_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    transport_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_channel_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
