"""AL-01: one immutable acknowledgement per observed measurement, no alert copy."""
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base


class AlertAcknowledgement(Base):
    __tablename__ = 'alert_acknowledgements'
    __table_args__ = (
        ForeignKeyConstraint(['actor_user_id', 'company_id'],
            ['company_memberships.user_id', 'company_memberships.company_id'], ondelete='RESTRICT'),
        CheckConstraint("source_kind IN ('P101','R102') AND source_id > 0", name='ck_alert_ack_source'),
    )
    measurement_id: Mapped[int] = mapped_column(ForeignKey('measurements.id', ondelete='RESTRICT'), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id', ondelete='RESTRICT'), index=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey('equipments.id', ondelete='RESTRICT'))
    sensor_id: Mapped[int] = mapped_column(ForeignKey('sensors.id', ondelete='RESTRICT'))
    actor_user_id: Mapped[int] = mapped_column(ForeignKey('local_users.id', ondelete='RESTRICT'))
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_kind: Mapped[str] = mapped_column(String(8))
    source_id: Mapped[int]
