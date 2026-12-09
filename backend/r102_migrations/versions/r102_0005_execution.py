"""Maintenance execution only; explicit migration, no rewrite/backfill of legacy rows."""
from pathlib import Path
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
revision='r102_0005_execution'
down_revision='r102_0004_intervention'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('maintenance_execution',
        sa.Column('maintenance_id',sa.Integer,sa.ForeignKey('public.maintenance_records.id',ondelete='RESTRICT'),primary_key=True),
        sa.Column('company_id',sa.Integer,sa.ForeignKey('public.companies.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('equipment_id',sa.Integer,sa.ForeignKey('public.equipments.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('version',sa.Integer,nullable=False),sa.Column('status',sa.String(30),nullable=False),
        sa.Column('assignee_user_id',sa.Integer,sa.ForeignKey('public.local_users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('started_by_user_id',sa.Integer,sa.ForeignKey('public.local_users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('started_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('completed_by_user_id',sa.Integer,sa.ForeignKey('public.local_users.id',ondelete='RESTRICT')),
        sa.Column('completed_at',sa.DateTime(timezone=True)),sa.Column('completion_report',sa.Text),sa.Column('outcome',sa.String(30)),
        *(sa.ForeignKeyConstraint([field,'company_id'],['public.company_memberships.user_id','public.company_memberships.company_id'],ondelete='RESTRICT',name='fk_execution_'+field+'_company') for field in ['assignee_user_id','started_by_user_id','completed_by_user_id']),
        sa.CheckConstraint("(version=1 AND status='in_progress' AND completed_at IS NULL AND completed_by_user_id IS NULL AND completion_report IS NULL AND outcome IS NULL) OR (version=2 AND status='completed' AND completed_at IS NOT NULL AND completed_at>=started_at AND completed_by_user_id IS NOT NULL AND completion_report IS NOT NULL AND length(completion_report) BETWEEN 1 AND 5000 AND outcome IS NOT NULL AND outcome IN ('RESOLVED','PARTIALLY_RESOLVED','UNRESOLVED'))",name='ck_execution_lifecycle'),schema='public')
    op.create_index('ix_maintenance_execution_company_id','maintenance_execution',['company_id'],schema='public')
    op.create_table('maintenance_execution_events',
        sa.Column('id',sa.Integer,primary_key=True),
        sa.Column('maintenance_id',sa.Integer,sa.ForeignKey('public.maintenance_execution.maintenance_id',ondelete='RESTRICT'),nullable=False),
        sa.Column('version',sa.Integer,nullable=False),sa.Column('action',sa.String(20),nullable=False),
        sa.Column('from_status',sa.String(30),nullable=False),sa.Column('to_status',sa.String(30),nullable=False),
        sa.Column('actor_user_id',sa.Integer,sa.ForeignKey('public.local_users.id',ondelete='RESTRICT'),nullable=False),
        sa.Column('occurred_at',sa.DateTime(timezone=True),nullable=False),sa.Column('payload',JSONB,nullable=False),
        sa.UniqueConstraint('maintenance_id','version',name='uq_maintenance_execution_event_version'),
        sa.CheckConstraint("(version=1 AND action='START' AND from_status='planned' AND to_status='in_progress') OR (version=2 AND action='COMPLETE' AND from_status='in_progress' AND to_status='completed')",name='ck_execution_event_transition'),schema='public')
    op.create_index('ix_execution_events_maintenance','maintenance_execution_events',['maintenance_id'],schema='public')
    op.execute((Path(__file__).parent.parent/'r102_0005_execution.sql').read_text(encoding='utf-8'))

def downgrade():raise RuntimeError('MAINTENANCE_EXECUTION_RETENTION_REQUIRES_APPROVAL')
