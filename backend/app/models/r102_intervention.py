"""Immutable creation trace; the intervention itself reuses MaintenanceRecord."""
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base
from app.models.maintenance_record import MaintenanceRecord
from app.models.r102_tracking import R102Tracking


class R102MaintenanceLink(Base):
    __tablename__ = 'r102_maintenance_links'
    __table_args__ = (UniqueConstraint('maintenance_id', name='uq_r102_maintenance_link'),
        CheckConstraint('tracking_version IN (1,2)', name='ck_r102_link_version'))
    recommendation_id: Mapped[int] = mapped_column(ForeignKey('r102_recommendations.id', ondelete='RESTRICT'), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id', ondelete='RESTRICT'), index=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey('equipments.id', ondelete='RESTRICT'))
    maintenance_id: Mapped[int] = mapped_column(ForeignKey('maintenance_records.id', ondelete='RESTRICT'))
    tracking_version: Mapped[int] = mapped_column(Integer)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey('local_users.id', ondelete='RESTRICT'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    creation_payload: Mapped[dict] = mapped_column(JSON)
