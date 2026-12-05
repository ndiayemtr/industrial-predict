"""Append-only R102 snapshots, independent of legacy recommendation records."""
from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base


class R102Record(Base):
    __tablename__ = 'r102_recommendations'
    __table_args__ = (
        UniqueConstraint('deduplication_key', name='uq_r102_business'),
        Index('ix_r102_equipment_history', 'company_id', 'equipment_id', 'id'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id', ondelete='RESTRICT'))
    equipment_id: Mapped[int] = mapped_column(ForeignKey('equipments.id', ondelete='RESTRICT'))
    sensor_id: Mapped[int] = mapped_column(ForeignKey('sensors.id', ondelete='RESTRICT'))
    target_measurement_id: Mapped[int] = mapped_column(ForeignKey('measurements.id', ondelete='RESTRICT'))
    rule_id: Mapped[str] = mapped_column(String(64))
    rule_version: Mapped[str] = mapped_column(String(32))
    synthetic: Mapped[bool] = mapped_column(Boolean)
    author_user_id: Mapped[int] = mapped_column(ForeignKey('local_users.id', ondelete='RESTRICT'))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deduplication_key: Mapped[str] = mapped_column(String(64))
    snapshot: Mapped[dict] = mapped_column(JSON)
