"""AL-01 explicit additive migration; no grants, role changes or data backfill."""
import io
from pathlib import Path
from alembic.config import Config
from alembic import command


def configuration():
    cfg=Config()
    cfg.set_main_option('script_location',str(Path(__file__).resolve().parents[2]/'backend/alerts_migrations'))
    cfg.attributes['alerts_explicit']=True
    return cfg


def render():
    cfg=configuration();cfg.output_buffer=io.StringIO()
    command.upgrade(cfg,'al_0001_acknowledgements',sql=True)
    return cfg.output_buffer.getvalue()


def apply(config):
    from auth_mvp import engine
    owner=engine(config,'migrator')
    try:
        with owner.begin() as connection:
            cfg=configuration();cfg.attributes.update(connection=connection,dev_config=config)
            command.upgrade(cfg,'al_0001_acknowledgements')
            # Only the new AL-01 table: no grants on historical objects or memberships.
            from manage import db_url
            role=connection.dialect.identifier_preparer.quote(db_url(config,'app').username)
            connection.exec_driver_sql(f'REVOKE ALL ON public.alert_acknowledgements FROM {role}')
            connection.exec_driver_sql(f'GRANT SELECT, INSERT ON public.alert_acknowledgements TO {role}')
    finally: owner.dispose()


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--sql',action='store_true');p.add_argument('--apply',dest='apply',action='store_true');p.add_argument('--config')
    args=p.parse_args()
    if args.sql and not args.apply: print(render(),end='')
    elif args.apply and not args.sql and args.config:
        import manage
        apply(manage.load_config(args.config))
    else: p.error('Choose --sql or explicitly authorized --apply --config PATH')
