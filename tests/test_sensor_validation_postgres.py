"""B-SEN-02 PostgreSQL boundaries in a transaction-local disposable schema only."""
import os
from uuid import uuid4

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.models import Company, Equipment, Sensor, Site
from app.schemas.sensor import SensorCreate, SensorUpdate
from app.services.sensor_service import SensorService


@pytest.fixture(scope="module")
def owner():
    if os.environ.get("BSEN02_POSTGRES_QUALIFY") != "1":
        pytest.skip("Requires explicit isolated PostgreSQL qualification")
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "infra/development"))
    import manage
    import auth_mvp
    config = manage.load_config("D:/integration/industrial-predict/development/config.json")
    engine = auth_mvp.engine(config, "admin")
    try:
        with engine.connect() as connection:
            auth_mvp.identity(connection, config, "admin", revision="rbac_042_permissions")
        yield engine
    finally:
        engine.dispose()


def test_deployed_sensor_column_lengths_and_nullability(owner):
    # Catalogue read only; no seed or business row is read or modified.
    columns = {c["name"]: c for c in inspect(owner).get_columns("sensors", schema="public")}
    for field, length in [("name", 150), ("code", 100), ("sensor_type", 100), ("unit", 30)]:
        assert columns[field]["type"].length == length
        assert columns[field]["nullable"] is False
    assert columns["description"]["nullable"] is True
    assert columns["status"]["nullable"] is False
    assert columns["equipment_id"]["nullable"] is False


def test_isolated_sql_boundaries_and_service_roundtrip(owner):
    name = "bsen02_test_" + uuid4().hex
    with owner.connect() as connection:
        outer = connection.begin()
        try:
            connection.exec_driver_sql(f'CREATE SCHEMA "{name}"')
            connection.exec_driver_sql(f'SET LOCAL search_path TO "{name}",pg_catalog')
            isolated = connection.execution_options(schema_translate_map={None: name})
            Company.metadata.create_all(isolated, tables=[m.__table__ for m in (Company, Site, Equipment, Sensor)])
            with Session(isolated, join_transaction_mode="create_savepoint", expire_on_commit=False) as db:
                db.add(Company(id=1, name="SYNTHETIC", code="C")); db.flush()
                db.add(Site(id=1, company_id=1, name="SYNTHETIC", code="S")); db.flush()
                db.add(Equipment(id=1, site_id=1, name="SYNTHETIC", code="E", equipment_type="pump")); db.commit()
                service = SensorService(db)
                payload = dict(name="😀" * 150, code="😀" * 100, sensor_type="😀" * 100, unit="😀" * 30, equipment_id=1)
                sensor = service.create(SensorCreate(**payload))
                identifier = sensor.id
                db.expire_all()
                assert db.get(Sensor, identifier).name == payload["name"]
                for field, limit in [("name", 150), ("code", 100), ("sensor_type", 100), ("unit", 30)]:
                    # SQL itself rejects the same oversized values as Pydantic.
                    with pytest.raises(DBAPIError):
                        with db.begin_nested():
                            db.execute(Sensor.__table__.update().where(Sensor.id == identifier).values({field: "😀" * (limit + 1)}))
                    with pytest.raises(DBAPIError):
                        with db.begin_nested():
                            db.execute(Sensor.__table__.update().where(Sensor.id == identifier).values({field: None}))
                updated = service.update(sensor, SensorUpdate(name=" Nom conservé ", description=None))
                assert updated.name == " Nom conservé " and updated.description is None
                assert updated.code == payload["code"] and updated.equipment_id == 1
                assert len(db.scalars(select(Sensor)).all()) == 1
        finally:
            outer.rollback()  # Removes schema, rows and LOCAL sequences together.
    with owner.connect() as connection:
        assert name not in inspect(connection).get_schema_names()
