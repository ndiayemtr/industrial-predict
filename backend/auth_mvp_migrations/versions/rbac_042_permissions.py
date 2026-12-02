"""Prepared, approval-gated permissions storage and bounded SQL operation."""
from alembic import op
from app.permissions_management_activation import SOURCE_REVISION, REVISION, storage_sql, writer_sql, check_source

revision = REVISION
down_revision = SOURCE_REVISION
branch_labels = None
depends_on = None


def upgrade():
    attributes = op.get_context().config.attributes
    guard = attributes.get('rbac042_schema_identity_guard')
    if (attributes.get('auth_mvp_explicit') is not True
            or attributes.get('rbac042_schema_explicit') is not True or not callable(guard)):
        raise RuntimeError('RBAC042_SEPARATE_SCHEMA_APPROVAL_REQUIRED')
    connection = op.get_bind()
    if guard(connection) is not None:
        raise RuntimeError('RBAC042_SCHEMA_IDENTITY_REJECTED')
    if not op.get_context().as_sql:
        check_source(connection)
    # The guard must check the approved isolated destination, source revision,
    # owner, existing invariants and new-object absence. No web credential here.
    for sql in ("SET LOCAL lock_timeout='5s'", "SET LOCAL statement_timeout='30s'", storage_sql(), writer_sql()):
        if op.get_context().as_sql:
            from sqlalchemy import text
            op.execute(text(sql))
        else:
            connection.exec_driver_sql(sql, execution_options={'no_parameters': True})


def downgrade():
    raise RuntimeError('RBAC042_AUDIT_DOWNGRADE_REQUIRES_SEPARATE_REVIEW')
