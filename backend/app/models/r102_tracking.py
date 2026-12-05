"""Separate processing metadata; R102.2 snapshots are never updated."""
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base
from app.models.r102_record import R102Record  # register the referenced table


class R102Tracking(Base):
    __tablename__ = 'r102_recommendation_tracking'
    __table_args__ = (CheckConstraint("status='UNDER_REVIEW' AND version=1", name='ck_r102_tracking_first_transition'),)
    recommendation_id: Mapped[int] = mapped_column(ForeignKey('r102_recommendations.id', ondelete='RESTRICT'), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id', ondelete='RESTRICT'))
    equipment_id: Mapped[int] = mapped_column(ForeignKey('equipments.id', ondelete='RESTRICT'))
    status: Mapped[str] = mapped_column(String(32))
    version: Mapped[int] = mapped_column(Integer)
    owner_user_id: Mapped[int] = mapped_column(ForeignKey('local_users.id', ondelete='RESTRICT'))
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class R102Event(Base):
    __tablename__ = 'r102_recommendation_events'
    __table_args__ = (
        UniqueConstraint('recommendation_id', 'version', name='uq_r102_event_version'),
        CheckConstraint("action='TAKE_OWNERSHIP' AND from_status='PENDING' AND to_status='UNDER_REVIEW' AND version=1", name='ck_r102_event_first_transition'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    recommendation_id: Mapped[int] = mapped_column(ForeignKey('r102_recommendation_tracking.recommendation_id', ondelete='RESTRICT'))
    action: Mapped[str] = mapped_column(String(32))
    from_status: Mapped[str] = mapped_column(String(32))
    to_status: Mapped[str] = mapped_column(String(32))
    version: Mapped[int] = mapped_column(Integer)
    actor_user_id: Mapped[int] = mapped_column(ForeignKey('local_users.id', ondelete='RESTRICT'))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
