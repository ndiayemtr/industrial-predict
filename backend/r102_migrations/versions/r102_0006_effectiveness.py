"""Append-only R102.5 evidence; never rewrites existing business data."""
from pathlib import Path
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = 'r102_0006_effectiveness'
down_revision = 'r102_0005_execution'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('maintenance_effectiveness',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('maintenance_id', sa.Integer, sa.ForeignKey('public.maintenance_records.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('company_id', sa.Integer, sa.ForeignKey('public.companies.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('equipment_id', sa.Integer, sa.ForeignKey('public.equipments.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('sequence', sa.Integer, nullable=False),
        sa.Column('actor_user_id', sa.Integer, sa.ForeignKey('public.local_users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('rules_version', sa.String(60), nullable=False),
        sa.Column('outcome', sa.String(30), nullable=False),
        sa.Column('evidence_sha256', sa.String(64), nullable=False),
        sa.Column('evidence', JSONB, nullable=False),
        sa.ForeignKeyConstraint(['actor_user_id', 'company_id'],
            ['public.company_memberships.user_id', 'public.company_memberships.company_id'], ondelete='RESTRICT'),
        sa.UniqueConstraint('maintenance_id', 'sequence', name='uq_effectiveness_sequence'),
        sa.CheckConstraint("sequence>0 AND outcome IN ('EFFECTIVE','PARTIALLY_EFFECTIVE','INEFFECTIVE','INSUFFICIENT_DATA')", name='ck_effectiveness_outcome'),
        sa.CheckConstraint("evidence_sha256 ~ '^[0-9a-f]{64}$' AND jsonb_typeof(evidence)='object'", name='ck_effectiveness_evidence'),
        schema='public')
    op.create_index('ix_maintenance_effectiveness_company_id', 'maintenance_effectiveness', ['company_id'], schema='public')
    op.create_index('ix_maintenance_effectiveness_maintenance_id', 'maintenance_effectiveness', ['maintenance_id'], schema='public')
    op.execute((Path(__file__).parent.parent / 'r102_0006_effectiveness.sql').read_text(encoding='utf-8'))


def downgrade():
    raise RuntimeError('MAINTENANCE_EFFECTIVENESS_RETENTION_REQUIRES_APPROVAL')
