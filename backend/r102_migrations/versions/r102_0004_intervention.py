"""Bounded intervention writer and immutable R102 creation trace; not auto-applied."""
from pathlib import Path
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision='r102_0004_intervention'
down_revision='r102_0003_decisions'
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('r102_maintenance_links',
        sa.Column('recommendation_id',sa.Integer,sa.ForeignKey('public.r102_recommendations.id',ondelete='RESTRICT'),primary_key=True),
        sa.Column('company_id',sa.Integer,sa.ForeignKey('public.companies.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('equipment_id',sa.Integer,sa.ForeignKey('public.equipments.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('maintenance_id',sa.Integer,sa.ForeignKey('public.maintenance_records.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('tracking_version',sa.Integer,nullable=False),
        sa.Column('created_by_user_id',sa.Integer,sa.ForeignKey('public.local_users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('creation_payload',JSONB,nullable=False),
        sa.UniqueConstraint('maintenance_id',name='uq_r102_maintenance_link'),
        sa.CheckConstraint('tracking_version IN (1,2)',name='ck_r102_link_version'),schema='public')
    op.create_index('ix_r102_maintenance_links_company_id','r102_maintenance_links',['company_id'],schema='public')
    op.execute((Path(__file__).parent.parent/'r102_0004_intervention.sql').read_text(encoding='utf-8'))


def downgrade():
    raise RuntimeError('R102_INTERVENTION_RETENTION_REQUIRES_SEPARATE_APPROVAL')
