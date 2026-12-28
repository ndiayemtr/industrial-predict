"""B-SEN-03: bounded transaction/HTTP failures on the existing isolated Sensors fixture."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from test_sensor_validation import crud, snapshot, PAYLOAD
from app.models.sensor import Sensor
from app.schemas.sensor import SensorCreate, SensorRead, SensorUpdate
from app.services.sensor_service import SensorService
from app.services.sensor_errors import SensorWriteError, integrity_failure
from app.api.routes.professional_business import read_business


@pytest.mark.parametrize("operation", ["create", "update"])
def test_one_commit_no_post_commit_read(crud, operation):
    _, engine = crud
    with Session(engine, expire_on_commit=True) as db:
        committed, reads_after = [], []
        event.listen(db, "after_commit", lambda session: committed.append(True))
        def statement(*args):
            if committed:
                reads_after.append(args[2])
        event.listen(engine, "before_cursor_execute", statement)
        try:
            service = SensorService(db)
            result = (service.create(SensorCreate(**(PAYLOAD | {"code": "NEW"}))) if operation == "create"
                      else service.update(db.get(Sensor, 1), SensorUpdate(name="Updated", description=None)))
            assert SensorRead.model_validate(result).code in ("NEW", "SEN")
            assert len(committed) == 1 and not reads_after
            assert db.expire_on_commit is True
        finally:
            event.remove(engine, "before_cursor_execute", statement)


@pytest.mark.parametrize("operation,failure", [("create", "refresh"), ("update", "refresh"),
    ("create", "commit"), ("update", "commit"), ("delete", "commit")])
def test_failure_after_flush_rolls_back_every_field_and_session_is_reusable(crud, monkeypatch, operation, failure):
    _, engine = crud
    if operation == "delete":
        # Empty dependent table needed by Sensor's existing ORM cascade only.
        # No Measurement CRUD, rule or fixture data is exercised here.
        from app.models.measurement import Measurement
        Measurement.__table__.create(engine)
    before = snapshot(engine)
    with Session(engine) as db:
        service = SensorService(db)
        original = db.get(Sensor, 1)
        target = "refresh" if failure == "refresh" else "commit"
        actual = getattr(db, target)
        monkeypatch.setattr(db, target, Mock(side_effect=RuntimeError("injected before commit")))
        with pytest.raises(RuntimeError, match="injected"):
            if operation == "create": service.create(SensorCreate(**(PAYLOAD | {"code": "NEW"})))
            elif operation == "update": service.update(original, SensorUpdate(name="Changed", code="NEW", description=None))
            else: service.delete(original)
        assert db.is_active and not db.in_transaction()
        assert snapshot(engine) == before
        monkeypatch.setattr(db, target, actual)
        service.create(SensorCreate(**(PAYLOAD | {"code": "RECOVERY"})))
    assert len(snapshot(engine)) == 2


def test_delete_uses_the_same_single_transaction_owner_without_changing_cascade_rules(crud):
    _, engine = crud
    from app.models.measurement import Measurement
    Measurement.__table__.create(engine)
    with Session(engine) as db:
        commits = []
        event.listen(db, "after_commit", lambda session: commits.append(True))
        SensorService(db).delete(db.get(Sensor, 1))
        assert len(commits) == 1
    assert not snapshot(engine)


@pytest.mark.parametrize("method,path,body", [
    ("POST", "/api/v1/sensors", PAYLOAD),
    ("PATCH", "/api/v1/sensors/1", {"name": "Must rollback", "code": "USED"}),
])
def test_real_unique_failure_is_sanitized_and_atomic(crud, monkeypatch, method, path, body):
    client, engine = crud
    with Session(engine) as db:
        db.add(Sensor(**(PAYLOAD | {"code": "USED"}))); db.commit()
    before = snapshot(engine)
    monkeypatch.setattr("app.repositories.sensor_repository.SensorRepository.get_by_code", lambda *args: None)
    response = client.request(method, path, json=body)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "SENSOR_CODE_CONFLICT"
    assert "UNIQUE" not in response.text and "INSERT" not in response.text and "UPDATE" not in response.text
    assert snapshot(engine) == before


def test_fk_failure_after_precheck_does_not_leave_insert(crud, monkeypatch):
    client, engine = crud
    before = snapshot(engine)
    monkeypatch.setattr("app.repositories.equipment_repository.EquipmentRepository.get_by_id", lambda *args: object())
    response = client.post("/api/v1/sensors", json=PAYLOAD | {"equipment_id": 999, "code": "NEW"})
    assert response.status_code == 409 and response.json()["detail"]["code"] == "SENSOR_EQUIPMENT_UNAVAILABLE"
    assert "FOREIGN KEY" not in response.text
    assert snapshot(engine) == before


@pytest.mark.parametrize("state,code,status", [("40001", "SENSOR_CONCURRENT_WRITE", 409),
    ("40P01", "SENSOR_CONCURRENT_WRITE", 409), ("55P03", "SENSOR_CONCURRENT_WRITE", 409),
    ("08006", "SENSOR_WRITE_UNCONFIRMED", 503)])
def test_database_write_errors_are_public_codes_without_sql(crud, monkeypatch, state, code, status):
    client, engine = crud
    before = snapshot(engine)
    error = OperationalError("PRIVATE SQL", {"secret": "PRIVATE"}, Exception("PRIVATE DRIVER"))
    error.orig.sqlstate = state
    monkeypatch.setattr("app.repositories.sensor_repository.SensorRepository.create", Mock(side_effect=error))
    response = client.post("/api/v1/sensors", json=PAYLOAD | {"code": "NEW"})
    assert response.status_code == status and response.json()["detail"]["code"] == code
    assert "PRIVATE" not in response.text and snapshot(engine) == before


def test_unknown_constraint_never_echoes_sql_or_constraint_name(crud, monkeypatch):
    client, engine = crud
    error = IntegrityError("PRIVATE SQL", {}, Exception("PRIVATE constraint"))
    monkeypatch.setattr("app.repositories.sensor_repository.SensorRepository.create", Mock(side_effect=error))
    response = client.post("/api/v1/sensors", json=PAYLOAD | {"code": "NEW"})
    assert response.status_code == 409 and response.json()["detail"]["code"] == "SENSOR_CONSTRAINT_CONFLICT"
    assert "PRIVATE" not in response.text


def test_rollback_failure_invalidates_session_and_never_claims_a_known_outcome(crud, monkeypatch):
    _, engine = crud
    with Session(engine) as db:
        service = SensorService(db)
        monkeypatch.setattr(db, "rollback", Mock(side_effect=SQLAlchemyError("PRIVATE")))
        invalidate = Mock(); monkeypatch.setattr(db, "invalidate", invalidate)
        with pytest.raises(SensorWriteError) as caught:
            service.create(SensorCreate(**(PAYLOAD | {"equipment_id": 999})))
        assert caught.value.status == 503 and caught.value.code == "SENSOR_WRITE_UNCONFIRMED"
        invalidate.assert_called_once()


def test_deleted_sensor_returns_safe_not_found(crud):
    _, engine = crud
    with Session(engine, expire_on_commit=False) as db:
        sensor = db.get(Sensor, 1)
        with engine.begin() as other:
            other.execute(Sensor.__table__.delete().where(Sensor.id == 1))
        with pytest.raises(SensorWriteError) as caught:
            SensorService(db).update(sensor, SensorUpdate(name="Changed"))
        assert caught.value.status == 404 and caught.value.code == "SENSOR_NOT_FOUND"
        assert db.is_active and not db.in_transaction()


def test_known_postgres_unique_is_classified_without_message_parsing():
    original = SimpleNamespace(sqlstate="23505", diag=SimpleNamespace(table_name="sensors", constraint_name="ix_sensors_code"))
    error = IntegrityError("PRIVATE", {}, original)
    assert integrity_failure(error, "create").code == "SENSOR_CODE_CONFLICT"


def test_existing_company_predicates_still_hide_foreign_sensor_and_parent(crud):
    _, engine = crud
    from app.models import Company, Site, Equipment
    from fastapi import HTTPException
    from app.core.caller_session import CallerForbidden
    with Session(engine) as db:
        db.add(Company(id=2, name="Other", code="C2")); db.flush()
        db.add(Site(id=2, company_id=2, name="Other", code="S2")); db.flush()
        db.add(Equipment(id=2, site_id=2, name="Other", code="E2", equipment_type="pump")); db.flush()
        db.add(Sensor(id=2, **(PAYLOAD | {"code": "OTHER", "equipment_id": 2}))); db.commit()
        assert read_business(db, "sensors", 1, {})["total"] == 1
        with pytest.raises(HTTPException) as hidden:
            read_business(db, "sensors", 1, {}, 2)
        assert hidden.value.status_code == 404
        with pytest.raises(CallerForbidden):
            read_business(db, "sensors", 1, {"equipment_id": "2"})
