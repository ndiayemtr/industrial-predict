"""Opt-in platform metadata; never extends company Role or tenant ceilings."""
from datetime import datetime
from sqlalchemy import String, ForeignKey, JSON, DateTime, Boolean, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base

class PlatformAdministrator(Base):
    __tablename__='platform_administrators'
    user_id: Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'),primary_key=True)
    state: Mapped[str]=mapped_column(String(16))
    capabilities: Mapped[list[str]]=mapped_column(JSON().with_variant(JSONB,'postgresql'))

class PlatformEntitlement(Base):
    __tablename__='platform_entitlements'
    user_id: Mapped[int]=mapped_column(ForeignKey('platform_administrators.user_id',ondelete='RESTRICT'),primary_key=True)
    company_id: Mapped[int]=mapped_column(ForeignKey('companies.id',ondelete='RESTRICT'),primary_key=True)
    permission: Mapped[str]=mapped_column(String(64),primary_key=True)
    can_add: Mapped[bool]=mapped_column(Boolean)
    can_remove: Mapped[bool]=mapped_column(Boolean)

class PlatformSession(Base):
    __tablename__='platform_sessions'
    secret_digest: Mapped[str]=mapped_column(ForeignKey('application_sessions.secret_digest',ondelete='CASCADE'),primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('platform_administrators.user_id',ondelete='RESTRICT'))

class PlatformAudit(Base):
    __tablename__='platform_admin_audit'
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    event: Mapped[str]=mapped_column(String(32))
    actor_user_id: Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    target_user_id: Mapped[int]=mapped_column(ForeignKey('local_users.id',ondelete='RESTRICT'))
    company_id: Mapped[int|None]=mapped_column(ForeignKey('companies.id',ondelete='RESTRICT'),nullable=True)
    occurred_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    reason: Mapped[str]=mapped_column(String(500))
    details: Mapped[dict]=mapped_column(JSON().with_variant(JSONB,'postgresql'))
