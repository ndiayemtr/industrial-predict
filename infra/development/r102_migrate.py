"""Render without SQL access; application requires explicit human approval."""
import argparse
import io
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'backend'))
from alembic.config import Config
from alembic import command


def configuration():
    cfg = Config()
    cfg.set_main_option('script_location', str(Path(__file__).resolve().parents[2] / 'backend/r102_migrations'))
    cfg.attributes['r102_explicit'] = True
    return cfg


def render():
    cfg = configuration()
    cfg.output_buffer = io.StringIO()
    command.upgrade(cfg, 'r102_0001', sql=True)
    return cfg.output_buffer.getvalue()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sql', action='store_true')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--config')
    args = parser.parse_args()
    if args.sql and not args.apply:
        print(render())
        return
    if not args.apply or args.sql or not args.config:
        parser.error('Choose --sql or --apply --config PATH')
    import manage
    from auth_mvp import engine, identity, confirm
    from hashlib import sha256
    config = manage.load_config(args.config)
    confirm('APPLY-R102-0001', dict(revision='r102_0001', sql_sha256=sha256(render().encode()).hexdigest()))
    owner = engine(config, 'migrator')
    try:
        with owner.begin() as connection:
            identity(connection, config, 'migrator', revision='rbac_042_permissions')
            cfg = configuration()
            cfg.attributes.update(connection=connection, r102_dev_config=config)
            command.upgrade(cfg, 'r102_0001')
    finally:
        owner.dispose()


if __name__ == '__main__':
    main()
