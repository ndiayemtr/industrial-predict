"""Offline review of the decisions revision only. No connection or apply path."""
import argparse
import io
from alembic import command
from r102_migrate import configuration


def render():
    cfg = configuration()
    cfg.output_buffer = io.StringIO()
    command.upgrade(cfg, 'r102_0002_tracking:r102_0003_decisions', sql=True)
    return cfg.output_buffer.getvalue()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sql', action='store_true', required=True)
    parser.parse_args()
    print(render(), end='')
