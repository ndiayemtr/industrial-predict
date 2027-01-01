"""ING-REFUS-01 append-only evidence, no historic DML or RBAC grant."""
from alembic import op
from sqlalchemy import MetaData
from sqlalchemy.schema import CreateTable, CreateIndex
from app.core.orm import Base
from app.models.ingestion import IngestionRefusal
revision = 'ing_0004_refusals'
down_revision = 'ing_0003_csv_sources'
branch_labels = None
depends_on = None


def upgrade():
    metadata=MetaData()
    for original in Base.metadata.tables.values():
        original.to_metadata(metadata,schema='public',referred_schema_fn=lambda *args:'public')
    table=metadata.tables['public.ingestion_refusals']
    op.execute(CreateTable(table))
    for index in table.indexes: op.execute(CreateIndex(index))
    op.execute('REVOKE ALL ON public.ingestion_refusals FROM PUBLIC')
    op.execute("""
    CREATE TRIGGER ing_refusal_immutable BEFORE UPDATE OR DELETE ON public.ingestion_refusals
      FOR EACH ROW EXECUTE FUNCTION public.ing012_immutable();
    CREATE TRIGGER ing_refusal_truncate BEFORE TRUNCATE ON public.ingestion_refusals
      FOR EACH STATEMENT EXECUTE FUNCTION public.ing012_immutable();
    """)


def downgrade():
    raise RuntimeError('ING_REFUSAL_RETENTION_POLICY_REVIEW_REQUIRED')
