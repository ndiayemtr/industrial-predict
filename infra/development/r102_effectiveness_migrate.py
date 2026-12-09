"""Offline SQL review only; no database connection or apply mode."""
import io
from alembic import command
from r102_migrate import configuration


def render():
    cfg = configuration()
    cfg.output_buffer = io.StringIO()
    command.upgrade(cfg, 'r102_0005_execution:r102_0006_effectiveness', sql=True)
    return cfg.output_buffer.getvalue()


if __name__ == '__main__':
    print(render(), end='')
