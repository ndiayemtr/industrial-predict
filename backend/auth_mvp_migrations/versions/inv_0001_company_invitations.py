"""RBAC-03F: invitation and AUTH-MVP purpose-binding storage, guarded opt-in.

The AUTH-MVP launcher requires separate confirmation and exact DEV preconditions.
This revision issues no session or business grant. Its owner-only tables require
the separately reviewed column ACL delta in the same launcher transaction.
The migration authority must supply the approved identity guard before execution.
"""
from alembic import op
from sqlalchemy import text

from app.models.company import Company  # Resolve existing foreign keys, no I/O.
from app.models.professional_account import LocalUserRecord, MembershipRecord
from app.models.company_invitation import CompanyInvitationRecord
from app.models.invitation_identity import InvitationIdentityRecord

revision = 'inv_0001_company_invitations'
down_revision = 'perm_0001_companies_update'
branch_labels = None
depends_on = None


def upgrade():
    attributes = op.get_context().config.attributes
    guard = attributes.get('rbac03_schema_identity_guard')
    if (attributes.get('rbac03_schema_explicit') is not True
            or attributes.get('auth_mvp_explicit') is not True or not callable(guard)):
        raise RuntimeError('INVITATION_SCHEMA_SEPARATE_APPROVAL_REQUIRED')
    connection = op.get_bind()
    # Guard must check approved cluster/database/owner/source revision and table absence.
    if guard(connection) is not None:
        raise RuntimeError('INVITATION_SCHEMA_IDENTITY_REJECTED')
    op.execute(text("SET LOCAL lock_timeout = '5s'"))
    op.execute(text("SET LOCAL statement_timeout = '30s'"))
    op.execute(text('SET LOCAL search_path TO public,pg_catalog'))
    # Same metadata creation pattern as AUTH-MVP; only these two new tables/indexes.
    CompanyInvitationRecord.__table__.create(connection, checkfirst=False)
    InvitationIdentityRecord.__table__.create(connection, checkfirst=False)
    op.execute(text('REVOKE ALL ON TABLE public.company_invitations, public.invitation_identity_proofs FROM PUBLIC, ui47_app'))


def downgrade():
    # Preserve pending deliveries and acceptance evidence, even if the feature is disabled.
    raise RuntimeError('INVITATION_DOWNGRADE_REQUIRES_SEPARATE_REVIEW')
