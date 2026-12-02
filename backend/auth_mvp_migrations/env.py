"""Standard Alembic DEV configuration, using an explicitly supplied connection.

Historical environments, revisions and their execution guards stay untouched.
"""
from alembic import context

cfg = context.config
if cfg.attributes.get('auth_mvp_explicit') is not True:
    raise RuntimeError('MVP_MIGRATION_EXPLICIT_AUTHORITY_REQUIRED')
if context.is_offline_mode():
    context.configure(dialect_name='postgresql', dialect_opts={'paramstyle': 'named'},
                      literal_binds=True, version_table_schema='public',
                      transactional_ddl=True)
else:
    connection = cfg.attributes.get('connection')
    if connection is None or connection.dialect.name != 'postgresql':
        raise RuntimeError('MVP_MIGRATION_OWNER_CONNECTION_REQUIRED')
    dev_config = cfg.attributes.get('auth_mvp_dev_config')
    if type(dev_config) is not dict:
        raise RuntimeError('MVP_MIGRATION_DEV_CONFIG_REQUIRED')
    # The environment also enforces the DEV boundary; an injected connection
    # alone cannot activate a migration against another database.
    import manage
    from auth_mvp import identity
    manage.runtime_connect_args(dev_config)
    if cfg.attributes.get('rbac042_schema_explicit') is True:
        from app.permissions_management_activation import SOURCE_REVISION, REVISION
        if context.get_revision_argument() != REVISION:
            raise RuntimeError('RBAC042_EXACT_TARGET_REQUIRED')
        identity(connection, dev_config, 'migrator', revision=SOURCE_REVISION)
        guard = cfg.attributes.get('rbac042_schema_identity_guard')
        if not callable(guard) or guard(connection) is not None:
            raise RuntimeError('RBAC042_SCHEMA_IDENTITY_REQUIRED')
    elif cfg.attributes.get('rbac03_schema_explicit') is True:
        from app.invitation_activation import SOURCE_REVISION, REVISION
        if context.get_revision_argument() != REVISION:
            raise RuntimeError('INVITATION_EXACT_TARGET_REQUIRED')
        identity(connection, dev_config, 'migrator', revision=SOURCE_REVISION)
        guard = cfg.attributes.get('rbac03_schema_identity_guard')
        if not callable(guard) or guard(connection) is not None:
            raise RuntimeError('INVITATION_SCHEMA_IDENTITY_REQUIRED')
    elif cfg.attributes.get('auth_perm_02_explicit') is True:
        from app.company_permission_plan import SOURCE_REVISION, REVISION
        if context.get_revision_argument() != REVISION:
            raise RuntimeError('AUTH_PERM_EXACT_TARGET_REQUIRED')
        identity(connection, dev_config, 'migrator', revision=SOURCE_REVISION)
    else:
        identity(connection, dev_config, 'migrator', revision='b2b_0002_analyze')
    context.configure(connection=connection, version_table_schema='public', transactional_ddl=True,
                      transaction_per_migration=False)
with context.begin_transaction():
    context.run_migrations()
    if not context.is_offline_mode() and cfg.attributes.get('auth_perm_02_explicit') is True:
        from app.company_permission_plan import postcondition_sql
        from sqlalchemy import text
        connection.execute(text(postcondition_sql()))
