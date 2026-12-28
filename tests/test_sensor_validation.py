"""B-SEN-02: request contracts and isolated CRUD, never a DEV connection."""
from datetime import datetime
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.routes.sensors import router
from app.core.database import get_db
from app.models import Company, Equipment, Sensor, Site
from app.schemas.sensor import SensorCreate, SensorRead, SensorUpdate

PAYLOAD = dict(name="Capteur", code="SEN", sensor_type="temperature", unit="°C", equipment_id=1)
LIMITS = [("name", 150), ("code", 100), ("sensor_type", 100), ("unit", 30)]


@pytest.mark.parametrize("schema,base", [(SensorCreate, PAYLOAD), (SensorUpdate, {})])
@pytest.mark.parametrize("field,limit", LIMITS)
def test_text_boundaries_unicode_and_exact_preservation(schema, base, field, limit):
    for value in ("x", "😀" * limit, " É日本 "):
        assert getattr(schema.model_validate(base | {field: value}), field) == value
    with pytest.raises(ValidationError) as error:
        schema.model_validate(base | {field: "😀" * (limit + 1)})
    assert error.value.errors()[0]["type"] == "string_too_long"


@pytest.mark.parametrize("schema,base", [(SensorCreate, PAYLOAD), (SensorUpdate, {})])
@pytest.mark.parametrize("field,limit", LIMITS)
@pytest.mark.parametrize("value", ["", "   ", "\n\t", "\u00a0\ufeff\u3000"])
def test_empty_and_blank_text_is_rejected(schema, base, field, limit, value):
    with pytest.raises(ValidationError) as error:
        schema.model_validate(base | {field: value})
    assert error.value.errors()[0]["loc"] == (field,)
    assert error.value.errors()[0]["type"] in ("string_too_short", "sensor_blank")


@pytest.mark.parametrize("field", ["name", "code", "sensor_type", "unit", "status", "equipment_id"])
def test_patch_null_rejected_but_omission_preserved(field):
    assert SensorUpdate().model_dump(exclude_unset=True) == {}
    with pytest.raises(ValidationError) as error:
        SensorUpdate.model_validate({field: None})
    assert error.value.errors()[0]["loc"] == (field,)
    assert error.value.errors()[0]["type"] == "sensor_null_not_allowed"
    prop = SensorUpdate.model_json_schema()["properties"][field]
    assert prop.get("type") != "null" and "anyOf" not in prop
    assert field not in SensorUpdate.model_json_schema().get("required", [])
    with pytest.raises(ValidationError):
        SensorCreate.model_validate(PAYLOAD | {field: None})


def test_description_and_defaults_keep_their_existing_contract():
    assert SensorCreate(**PAYLOAD).status == "active"
    assert SensorUpdate(status="inactive").model_dump(exclude_unset=True) == {"status": "inactive"}
    for value in (None, "", "  \n日本  ", "x" * 10000):
        assert SensorCreate(**PAYLOAD, description=value).description == value
        assert SensorUpdate(description=value).model_dump(exclude_unset=True) == {"description": value}
    for invalid in ("ACTIVE", " active", "unknown"):
        with pytest.raises(ValidationError):
            SensorUpdate(status=invalid)


def test_reads_do_not_revalidate_or_normalize_historical_text():
    read = SensorRead(**(PAYLOAD | {"name": "", "code": " historical ", "sensor_type": " "}),
                      id=1, created_at=datetime(2026, 1, 1), updated_at=datetime(2026, 1, 1))
    assert (read.name, read.code, read.sensor_type) == ("", " historical ", " ")


@pytest.fixture
def crud():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
    Company.metadata.create_all(engine, tables=[m.__table__ for m in (Company, Site, Equipment, Sensor)])
    with Session(engine) as db:
        db.add(Company(id=1, name="Isolated", code="C")); db.flush()
        db.add(Site(id=1, company_id=1, name="Isolated", code="S")); db.flush()
        db.add(Equipment(id=1, site_id=1, name="Isolated", code="E", equipment_type="pump")); db.flush()
        db.add(Sensor(id=1, **PAYLOAD, description="Keep")); db.commit()
    def isolated_db():
        with Session(engine) as db:
            yield db
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_db] = isolated_db
    with TestClient(app) as client:
        yield client, engine
    engine.dispose()


def snapshot(engine):
    with Session(engine) as db:
        return [{column.name: getattr(row, column.name) for column in Sensor.__table__.columns}
                for row in db.scalars(select(Sensor).order_by(Sensor.id))]


@pytest.mark.parametrize("method,path,base", [("POST", "/api/v1/sensors", PAYLOAD),
                                               ("PATCH", "/api/v1/sensors/1", {})])
def test_http_invalid_payloads_are_422_and_never_write(crud, method, path, base):
    client, engine = crud
    before = snapshot(engine)
    invalid = [{field: value} for field, limit in LIMITS for value in ("", " \t", "x" * (limit + 1), None)]
    invalid += [{"status": None}, {"equipment_id": None}]
    for changes in invalid:
        response = client.request(method, path, json=base | changes)
        assert response.status_code == 422, response.text
        assert response.json()["detail"][0]["loc"] == ["body", next(iter(changes))]
    assert snapshot(engine) == before


def test_http_valid_create_patch_and_description_removal(crud):
    client, engine = crud
    payload = PAYLOAD | {"code": " SEN-new ", "name": "😀" * 150, "unit": "u" * 30}
    response = client.post("/api/v1/sensors", json=payload)
    assert response.status_code == 201, response.text
    identifier = response.json()["id"]
    for field, value in payload.items():
        assert response.json()[field] == value
    for description in (None, "", " \n日本 "):
        response = client.patch(f"/api/v1/sensors/{identifier}", json={"description": description})
        assert response.status_code == 200, response.text
        assert response.json()["description"] == description
        assert response.json()["code"] == " SEN-new "
    response = client.patch(f"/api/v1/sensors/{identifier}", json={"name": " Nom "})
    assert response.status_code == 200 and response.json()["name"] == " Nom "
    before = snapshot(engine)
    assert client.patch(f"/api/v1/sensors/{identifier}", json={}).status_code == 200
    assert snapshot(engine) == before


def test_patch_unrelated_field_keeps_invalid_legacy_text(crud):
    client, engine = crud
    with Session(engine) as db:
        db.get(Sensor, 1).name = ""
        db.commit()
    response = client.patch("/api/v1/sensors/1", json={"description": "Updated"})
    assert response.status_code == 200 and response.json()["name"] == ""
