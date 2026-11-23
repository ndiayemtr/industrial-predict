"""Add local credentials/throttling and explicit native row-lock privileges."""
from alembic import op
from sqlalchemy import text

from app.auth_mvp import grant_statements, identifier_protection_statements
from app.models.local_credential import LocalCredentialRecord, LocalLoginBucket

revision = 'mvp_0001_local_auth'
down_revision = 'b2b_0002_analyze'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(text('SET LOCAL search_path TO public,pg_catalog'))
    # SQLAlchemy existing metadata; no copied account/session tables or seed data.
    LocalCredentialRecord.__table__.create(op.get_bind(), checkfirst=False)
    LocalLoginBucket.__table__.create(op.get_bind(), checkfirst=False)
    op.execute(text('REVOKE ALL ON public.local_credentials, public.local_login_buckets FROM PUBLIC'))
    for statement in identifier_protection_statements():
        op.execute(text(statement))
    for statement in grant_statements():
        op.execute(text(statement))


def downgrade():
    raise RuntimeError('MVP_DOWNGRADE_REQUIRES_SEPARATE_APPROVAL')
