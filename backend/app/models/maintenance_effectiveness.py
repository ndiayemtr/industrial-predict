"""Append-only evidence, with no cascade into historical business records."""
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, ForeignKeyConstraint, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base


class MaintenanceEffectiveness(Base):
    __tablename__ = 'maintenance_effectiveness'
    __table_args__ = (
        UniqueConstraint('maintenance_id', 'sequence', name='uq_effectiveness_sequence'),
        ForeignKeyConstraint(['actor_user_id', 'company_id'],
                             ['company_memberships.user_id', 'company_memberships.company_id'], ondelete='RESTRICT'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    maintenance_id: Mapped[int] = mapped_column(ForeignKey('maintenance_records.id', ondelete='RESTRICT'), index=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id', ondelete='RESTRICT'), index=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey('equipments.id', ondelete='RESTRICT'))
    sequence: Mapped[int]
    actor_user_id: Mapped[int] = mapped_column(ForeignKey('local_users.id', ondelete='RESTRICT'))
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    rules_version: Mapped[str] = mapped_column(String(60))
    outcome: Mapped[str] = mapped_column(String(30))
    evidence_sha256: Mapped[str] = mapped_column(String(64))
    evidence: Mapped[dict] = mapped_column(JSON)
