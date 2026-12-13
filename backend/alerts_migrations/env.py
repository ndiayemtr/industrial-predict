"""Explicit additive AL-01 migration using the existing DEV owner procedure."""
from alembic import context
cfg=context.config
connection=cfg.attributes.get('connection')
if cfg.attributes.get('alerts_explicit') is not True:
    raise RuntimeError('ALERTS_EXPLICIT_OWNER_CONNECTION_REQUIRED')
options=dict(version_table='alerts_alembic_version',version_table_schema='public',transactional_ddl=True)
if context.is_offline_mode():
    context.configure(dialect_name='postgresql',literal_binds=True,**options)
else:
    if connection is None or connection.dialect.name!='postgresql': raise RuntimeError('ALERTS_EXPLICIT_OWNER_CONNECTION_REQUIRED')
    from auth_mvp import identity
    identity(connection,cfg.attributes['dev_config'],'migrator',revision='rbac_042_permissions')
    context.configure(connection=connection,**options)
with context.begin_transaction(): context.run_migrations()
