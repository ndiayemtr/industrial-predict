"""AUTH-PERM-02: explicit company update ceiling and missing column grants only."""
from alembic import op
from sqlalchemy import text

from app.company_permission_plan import precondition_sql, missing_grants_sql, NEW_CHECK

revision = 'perm_0001_companies_update'
down_revision = 'mvp_0001_local_auth'
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().config.attributes.get('auth_perm_02_explicit') is not True:
        raise RuntimeError('AUTH_PERM_EXPLICIT_REVIEW_AUTHORITY_REQUIRED')
    op.execute(text("SET LOCAL lock_timeout = '5s'"))
    op.execute(text("SET LOCAL statement_timeout = '30s'"))
    op.execute(text('SET LOCAL search_path TO pg_catalog,public'))
    op.execute(text(precondition_sql()))
    op.drop_constraint('ck_membership_permissions_role_cap', 'membership_permissions', type_='check', schema='public')
    op.create_check_constraint('ck_membership_permissions_role_cap', 'membership_permissions', NEW_CHECK, schema='public')
    op.execute(text(missing_grants_sql()))


def downgrade():
    # Existing grants may predate this migration. Never revoke them speculatively
    # or discard company-update grants to make the previous CHECK pass.
    raise RuntimeError('AUTH_PERM_DOWNGRADE_REQUIRES_SEPARATE_APPROVAL')
