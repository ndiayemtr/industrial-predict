"""ING-01.2 additive admission/provenance. No historical backfill or grant."""
from alembic import op
from sqlalchemy import MetaData
from sqlalchemy.schema import CreateTable, CreateIndex
from app.core.orm import Base
from app.models.ingestion import IngestionSource, IngestionBatch, IngestionLine

revision = 'ing_0001_admission'
down_revision = None
branch_labels = None
depends_on = None
TABLES = (IngestionSource.__table__, IngestionBatch.__table__, IngestionLine.__table__)


def upgrade():
    metadata = MetaData()
    # Copies are for FK resolution only: create precisely the three additive tables.
    for table in Base.metadata.tables.values():
        table.to_metadata(metadata, schema='public', referred_schema_fn=lambda *args: 'public')
    for original in TABLES:
        table = metadata.tables['public.' + original.name]
        op.execute(CreateTable(table))
        for index in table.indexes:
            op.execute(CreateIndex(index))
        op.execute(f'REVOKE ALL ON public.{original.name} FROM PUBLIC')
    op.execute("""
    CREATE FUNCTION public.ing012_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_EVIDENCE_IMMUTABLE'; END $$;
    CREATE TRIGGER ing012_batch_immutable BEFORE UPDATE OR DELETE ON public.ingestion_batches
      FOR EACH ROW EXECUTE FUNCTION public.ing012_immutable();
    CREATE TRIGGER ing012_batch_truncate BEFORE TRUNCATE ON public.ingestion_batches
      FOR EACH STATEMENT EXECUTE FUNCTION public.ing012_immutable();
    CREATE TRIGGER ing012_line_immutable BEFORE UPDATE OR DELETE ON public.ingestion_lines
      FOR EACH ROW EXECUTE FUNCTION public.ing012_immutable();
    CREATE TRIGGER ing012_line_truncate BEFORE TRUNCATE ON public.ingestion_lines
      FOR EACH STATEMENT EXECUTE FUNCTION public.ing012_immutable();
    CREATE FUNCTION public.ing012_source_guard() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF current_user <> (SELECT tableowner FROM pg_catalog.pg_tables
          WHERE schemaname=TG_TABLE_SCHEMA AND tablename=TG_TABLE_NAME) OR TG_OP <> 'UPDATE'
      THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_OPERATOR_REQUIRED'; END IF;
      IF NEW.id <> OLD.id OR NEW.company_id <> OLD.company_id OR NEW.config::text <> OLD.config::text
        OR NEW.name <> OLD.name OR NEW.created_at <> OLD.created_at OR OLD.revoked_at IS NOT NULL
        OR NEW.version <> OLD.version+1
      THEN RAISE EXCEPTION 'INGESTION_SOURCE_IMMUTABLE_SCOPE'; END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER ing012_source_update BEFORE UPDATE OR DELETE ON public.ingestion_sources
      FOR EACH ROW EXECUTE FUNCTION public.ing012_source_guard();
    CREATE TRIGGER ing012_source_truncate BEFORE TRUNCATE ON public.ingestion_sources
      FOR EACH STATEMENT EXECUTE FUNCTION public.ing012_immutable();
    CREATE FUNCTION public.ing012_line_scope() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF NOT EXISTS (SELECT 1 FROM public.measurements m JOIN public.sensors s ON s.id=m.sensor_id
        JOIN public.equipments e ON e.id=s.equipment_id JOIN public.sites t ON t.id=e.site_id
        WHERE m.id=NEW.measurement_id AND m.sensor_id=NEW.sensor_id AND m.timestamp=NEW.observed_at
        AND t.company_id=NEW.company_id
        AND (NEW.canonical_measure->>'sensor_id')::integer=m.sensor_id
        AND (NEW.canonical_measure->>'observed_at')::timestamptz=m.timestamp
        AND (NEW.canonical_measure->>'value')::double precision=m.value
        AND NEW.canonical_measure->>'quality'=m.quality AND NEW.canonical_measure->>'unit'=s.unit)
      THEN RAISE EXCEPTION 'INGESTION_LINE_SCOPE_INVALID'; END IF;
      IF NOT NEW.is_original AND NOT EXISTS (SELECT 1 FROM public.ingestion_lines l
        WHERE l.source_id=NEW.source_id AND l.event_id=NEW.event_id AND l.is_original
        AND l.measurement_id=NEW.measurement_id AND l.canonical_measure::jsonb=NEW.canonical_measure::jsonb)
      THEN RAISE EXCEPTION 'INGESTION_REPEAT_INVALID'; END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER ing012_line_scope BEFORE INSERT ON public.ingestion_lines
      FOR EACH ROW EXECUTE FUNCTION public.ing012_line_scope();
    CREATE FUNCTION public.ing012_measurement_guard() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF EXISTS (SELECT 1 FROM public.ingestion_lines l WHERE l.measurement_id=OLD.id)
      THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_MEASUREMENT_IMMUTABLE'; END IF;
      IF TG_OP='DELETE' THEN RETURN OLD; ELSE RETURN NEW; END IF;
    END $$;
    CREATE TRIGGER ing012_measurement_guard BEFORE UPDATE OR DELETE ON public.measurements
      FOR EACH ROW EXECUTE FUNCTION public.ing012_measurement_guard();
    REVOKE ALL ON FUNCTION public.ing012_immutable() FROM PUBLIC;
    REVOKE ALL ON FUNCTION public.ing012_source_guard() FROM PUBLIC;
    REVOKE ALL ON FUNCTION public.ing012_line_scope() FROM PUBLIC;
    REVOKE ALL ON FUNCTION public.ing012_measurement_guard() FROM PUBLIC;
    """)


def downgrade():
    raise RuntimeError('INGESTION_RETENTION_REQUIRES_SEPARATE_APPROVAL')
