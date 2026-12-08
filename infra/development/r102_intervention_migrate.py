"""Offline SQL review only; no connection, migration application or DEV defaults."""
import argparse
import io
from alembic import command
from r102_migrate import configuration


def render():
    config=configuration();config.output_buffer=io.StringIO()
    command.upgrade(config,'r102_0003_decisions:r102_0004_intervention',sql=True)
    return config.output_buffer.getvalue()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--sql',action='store_true',required=True)
    parser.parse_args();print(render(),end='')
