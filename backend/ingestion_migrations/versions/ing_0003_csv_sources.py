"""CSV-only sources without technical credentials; no table or historical DML."""
from pathlib import Path
from alembic import op
revision = 'ing_0003_csv_sources'
down_revision = 'ing_0002_management'
branch_labels = None
depends_on = None


def upgrade():
    op.execute((Path(__file__).resolve().parents[1] / 'management_writer_csv.sql').read_text(encoding='utf-8'))


def downgrade():
    raise RuntimeError('INGESTION_CSV_SOURCE_ROLLBACK_REQUIRES_EXPLICIT_REVIEW')
