"""Explicit supplied owner connection only. Independent migration registry."""
from alembic import context
cfg = context.config
if cfg.attributes.get('ingestion_explicit') is not True:
    raise RuntimeError('INGESTION_EXPLICIT_OWNER_REQUIRED')
connection = cfg.attributes.get('connection')
options = dict(version_table='ingestion_alembic_version', version_table_schema='public', transactional_ddl=True)
if context.is_offline_mode():
    context.configure(dialect_name='postgresql', literal_binds=True, **options)
else:
    if connection is None or connection.dialect.name != 'postgresql':
        raise RuntimeError('INGESTION_POSTGRES_OWNER_REQUIRED')
    cfg.attributes['identity_guard'](connection)
    context.configure(connection=connection, **options)
with context.begin_transaction():
    context.run_migrations()
