"""Additive ING-01.2 metadata. Historical measurements are never rewritten."""
from datetime import datetime
from sqlalchemy import (JSON, Boolean, CheckConstraint, DateTime, ForeignKey,
                        ForeignKeyConstraint, Index, String, UniqueConstraint, text)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.orm import Base


class IngestionSource(Base):
    __tablename__ = 'ingestion_sources'
    __table_args__ = (
        UniqueConstraint('id', 'company_id', name='uq_ing_source_company'),
        CheckConstraint('company_id > 0 AND version > 0', name='ck_ing_source_version'),
        CheckConstraint('length(secret_digest) = 64', name='ck_ing_source_digest'),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id', ondelete='RESTRICT'))
    name: Mapped[str] = mapped_column(String(150))
    secret_digest: Mapped[str] = mapped_column(String(64))
    version: Mapped[int]
    config: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    audit: Mapped[list] = mapped_column(JSON)


class IngestionBatch(Base):
    __tablename__ = 'ingestion_batches'
    __table_args__ = (
        ForeignKeyConstraint(['source_id', 'company_id'], ['ingestion_sources.id', 'ingestion_sources.company_id'], ondelete='RESTRICT'),
        UniqueConstraint('source_id', 'batch_key', name='uq_ing_batch_key'),
        UniqueConstraint('id', 'source_id', 'company_id', name='uq_ing_batch_scope'),
        CheckConstraint("state = 'COMPLETED' AND inserted_count >= 0 AND repeated_count >= 0 AND row_count = inserted_count + repeated_count AND row_count > 0", name='ck_ing_batch_counts'),
        Index('ix_ing_batch_source_time', 'source_id', 'received_at'),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(36))
    company_id: Mapped[int]
    batch_key: Mapped[str] = mapped_column(String(100))
    payload: Mapped[dict] = mapped_column(JSON)
    source_version: Mapped[int]
    source_config: Mapped[dict] = mapped_column(JSON)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    retain_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state: Mapped[str] = mapped_column(String(16))
    row_count: Mapped[int]
    inserted_count: Mapped[int]
    repeated_count: Mapped[int]


class IngestionLine(Base):
    __tablename__ = 'ingestion_lines'
    __table_args__ = (
        ForeignKeyConstraint(['batch_id', 'source_id', 'company_id'], ['ingestion_batches.id', 'ingestion_batches.source_id', 'ingestion_batches.company_id'], ondelete='RESTRICT'),
        UniqueConstraint('batch_id', 'position', name='uq_ing_line_position'),
        CheckConstraint('position > 0', name='ck_ing_line_position'),
        Index('uq_ing_event', 'source_id', 'event_id', unique=True, postgresql_where=text('is_original'), sqlite_where=text('is_original')),
        Index('uq_ing_sensor_instant', 'sensor_id', 'observed_at', unique=True, postgresql_where=text('is_original'), sqlite_where=text('is_original')),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    batch_id: Mapped[str] = mapped_column(String(36))
    source_id: Mapped[str] = mapped_column(String(36))
    company_id: Mapped[int]
    position: Mapped[int]
    event_id: Mapped[str] = mapped_column(String(100))
    sensor_id: Mapped[int] = mapped_column(ForeignKey('sensors.id', ondelete='RESTRICT'))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    measurement_id: Mapped[int] = mapped_column(ForeignKey('measurements.id', ondelete='RESTRICT'))
    is_original: Mapped[bool] = mapped_column(Boolean)
    canonical_measure: Mapped[dict] = mapped_column(JSON)


class IngestionRefusal(Base):
    __tablename__ = 'ingestion_refusals'
    __table_args__ = (
        ForeignKeyConstraint(['source_id', 'company_id'], ['ingestion_sources.id', 'ingestion_sources.company_id'], ondelete='RESTRICT'),
        CheckConstraint("channel IN ('REST_JSON','CSV_PREVIEW','CSV_CONFIRM') AND status >= 400 AND status <= 599", name='ck_ing_refusal_channel_status'),
        CheckConstraint('retain_until >= received_at', name='ck_ing_refusal_retention'),
        Index('ix_ing_refusal_company_time', 'company_id', 'received_at', 'id'),
        Index('ix_ing_refusal_source_time', 'source_id', 'received_at'),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id', ondelete='RESTRICT'))
    source_id: Mapped[str | None] = mapped_column(String(36))
    channel: Mapped[str] = mapped_column(String(16))
    status: Mapped[int]
    code: Mapped[str] = mapped_column(String(80))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    retain_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    diagnostics: Mapped[dict] = mapped_column(JSON)
