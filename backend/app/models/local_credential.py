"""Opt-in local credentials and shared throttle metadata; no automatic DDL."""
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.orm import Base


class LocalCredentialRecord(Base):
    __tablename__ = 'local_credentials'
    __table_args__ = (
        ForeignKeyConstraint(['user_id'], ['local_users.id'], ondelete='RESTRICT'),
        ForeignKeyConstraint(['external_identity_id', 'user_id'],
                             ['external_identities.id', 'external_identities.user_id'], ondelete='RESTRICT'),
        CheckConstraint("email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254", name='ck_local_credentials_email'),
        CheckConstraint("password_hash LIKE '$argon2id$%' AND length(password_hash) <= 512", name='ck_local_credentials_hash'),
    )
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    credential_id: Mapped[UUID] = mapped_column(Uuid, nullable=False, unique=True)
    external_identity_id: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)


class LocalLoginBucket(Base):
    __tablename__ = 'local_login_buckets'
    __table_args__ = (CheckConstraint('attempts > 0', name='ck_local_login_buckets_attempts'),)
    bucket: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_started: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False)
