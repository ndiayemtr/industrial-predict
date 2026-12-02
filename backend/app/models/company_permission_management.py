"""Opt-in metadata, never create_all/startup migrations or default grants."""
from datetime import datetime
from uuid import UUID
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base


class MembershipPermissionVersion(Base):
    __tablename__ = 'membership_permission_versions'
    __table_args__ = (CheckConstraint('version >= 0', name='ck_permission_version_positive'),)
    membership_id: Mapped[int] = mapped_column(Integer, ForeignKey('company_memberships.id', ondelete='RESTRICT'), primary_key=True)
    version: Mapped[int] = mapped_column(BigInteger, nullable=False)


class PermissionChangeAudit(Base):
    __tablename__ = 'permission_change_audit'
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey('companies.id', ondelete='RESTRICT'))
    actor_user_id: Mapped[int] = mapped_column(Integer, ForeignKey('local_users.id', ondelete='RESTRICT'))
    target_user_id: Mapped[int] = mapped_column(Integer, ForeignKey('local_users.id', ondelete='RESTRICT'))
    membership_id: Mapped[int] = mapped_column(Integer, ForeignKey('company_memberships.id', ondelete='RESTRICT'))
    policy_version: Mapped[str] = mapped_column(Text)
    previous_version: Mapped[int] = mapped_column(BigInteger)
    next_version: Mapped[int] = mapped_column(BigInteger)
    added: Mapped[list[str]] = mapped_column(JSON().with_variant(ARRAY(Text), 'postgresql'))
    removed: Mapped[list[str]] = mapped_column(JSON().with_variant(ARRAY(Text), 'postgresql'))
    reason: Mapped[str] = mapped_column(String(500))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_sessions: Mapped[int] = mapped_column(Integer)
