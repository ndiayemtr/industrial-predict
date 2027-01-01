"""ING-01.2 explicit additive migration over the existing qualified DEV procedure."""
import io
from pathlib import Path
import sys
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'backend')]
from alembic import command
from alembic.config import Config


def configuration():
    cfg = Config()
    cfg.set_main_option('script_location', str(Path(__file__).resolve().parents[2] / 'backend/ingestion_migrations'))
    cfg.attributes['ingestion_explicit'] = True
    return cfg


def render(target='ing_0001_admission'):
    cfg = configuration()
    cfg.output_buffer = io.StringIO()
    command.upgrade(cfg, target, sql=True)
    return cfg.output_buffer.getvalue()


def grants(connection, role):
    role = connection.dialect.identifier_preparer.quote(role)
    for table in ('ingestion_sources', 'ingestion_batches', 'ingestion_lines'):
        connection.exec_driver_sql(f'REVOKE ALL ON public.{table} FROM {role}')
        connection.exec_driver_sql(f'GRANT SELECT ON public.{table} TO {role}')
    connection.exec_driver_sql(f'GRANT UPDATE(id) ON public.ingestion_sources TO {role}')
    connection.exec_driver_sql(f'GRANT INSERT ON public.ingestion_batches, public.ingestion_lines TO {role}')
    connection.exec_driver_sql(f'GRANT SELECT ON public.ingestion_alembic_version TO {role}')


def apply(config, *, dry_run=False):
    from auth_mvp import engine, identity
    from manage import db_url
    from app.ingestion_activation import qualify
    owner = engine(config, 'migrator')
    try:
        with owner.begin() as connection:
            identity(connection, config, 'migrator', revision='rbac_042_permissions')
            connection.exec_driver_sql("SET LOCAL lock_timeout='3s'")
            connection.exec_driver_sql("SET LOCAL statement_timeout='10s'")
            connection.exec_driver_sql('LOCK TABLE public.measurements IN SHARE MODE')
            before = connection.exec_driver_sql('SELECT count(*) FROM public.measurements').scalar_one()
            cfg = configuration()
            cfg.attributes.update(connection=connection, identity_guard=lambda c: identity(c, config, 'migrator', revision='rbac_042_permissions'))
            command.upgrade(cfg, 'ing_0004_refusals')
            grants(connection, db_url(config, 'app').username)
            role=connection.dialect.identifier_preparer.quote(db_url(config,'app').username)
            connection.exec_driver_sql(f'GRANT EXECUTE ON FUNCTION public.ing012_manage_source_v1(text,integer,text,text,integer,jsonb,text) TO {role}')
            connection.exec_driver_sql(f'REVOKE ALL ON public.ingestion_refusals FROM {role}')
            connection.exec_driver_sql(f'GRANT SELECT, INSERT ON public.ingestion_refusals TO {role}')
            from app.ingestion_activation import qualify_refusals
            qualify_refusals(connection)
            qualify(connection)
            from app.ingestion_activation import qualify_management
            qualify_management(connection)
            if connection.exec_driver_sql('SELECT count(*) FROM public.measurements').scalar_one() != before:
                raise ValueError('INGESTION_HISTORICAL_COUNT_CHANGED')
            if dry_run:
                connection.rollback()
    finally:
        owner.dispose()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sql', action='store_true')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--config')
    args = parser.parse_args()
    if args.sql and not args.apply:
        print(render('ing_0004_refusals'), end='')
    elif args.apply and not args.sql and args.config:
        import manage
        from auth_mvp import confirm
        confirm('MIGRATE-ING012', dict(revision='ing_0004_refusals', sql_sha256=manage.b2b.digest(render('ing_0004_refusals').encode())))
        apply(manage.load_config(args.config))
        print('ING-01.2 additive migration qualified; no source or account grant created.')
    else:
        parser.error('Choose --sql or --apply --config PATH')
