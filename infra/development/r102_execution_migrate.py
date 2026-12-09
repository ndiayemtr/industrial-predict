"""Offline review only. No apply path, connection, or automatic DEV migration."""
import io
from alembic import command
from r102_migrate import configuration

def render():
    cfg=configuration();cfg.output_buffer=io.StringIO()
    command.upgrade(cfg,'r102_0004_intervention:r102_0005_execution',sql=True)
    return cfg.output_buffer.getvalue()
if __name__=='__main__':print(render(),end='')
