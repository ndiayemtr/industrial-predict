from alembic import context
cfg=context.config
if cfg.attributes.get('admin01_explicit') is not True:raise RuntimeError('ADMIN01_EXPLICIT_OWNER_APPROVAL_REQUIRED')
options=dict(version_table='platform_alembic_version',version_table_schema='public',transactional_ddl=True)
if context.is_offline_mode():context.configure(dialect_name='postgresql',literal_binds=True,**options)
else:
    from auth_mvp import identity
    c=cfg.attributes['connection']
    identity(c,cfg.attributes['admin01_dev_config'],'migrator',revision='rbac_042_permissions')
    context.configure(connection=c,**options)
with context.begin_transaction():context.run_migrations()
