"""Separate opt-in history revision; public.alembic_version remains unchanged."""
from alembic import context

cfg = context.config
if cfg.attributes.get('r102_explicit') is not True:
    raise RuntimeError('R102_EXPLICIT_MIGRATION_REQUIRED')
options = dict(version_table='r102_alembic_version', version_table_schema='public', transactional_ddl=True)
if context.is_offline_mode():
    context.configure(dialect_name='postgresql', literal_binds=True, **options)
else:
    connection = cfg.attributes.get('connection')
    if connection is None or connection.dialect.name != 'postgresql':
        raise RuntimeError('R102_OWNER_CONNECTION_REQUIRED')
    from auth_mvp import identity
    identity(connection, cfg.attributes['r102_dev_config'], 'migrator', revision='rbac_042_permissions')
    context.configure(connection=connection, **options)
with context.begin_transaction():
    context.run_migrations()
