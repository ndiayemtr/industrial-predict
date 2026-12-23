"""Bounded professional source management; no grants to human accounts."""
from pathlib import Path
from alembic import op
revision='ing_0002_management'
down_revision='ing_0001_admission'
branch_labels=None
depends_on=None

def upgrade():
    op.execute((Path(__file__).resolve().parents[1]/'management_writer.sql').read_text(encoding='utf-8'))

def downgrade():
    raise RuntimeError('INGESTION_MANAGEMENT_ROLLBACK_REQUIRES_EXPLICIT_REVIEW')
