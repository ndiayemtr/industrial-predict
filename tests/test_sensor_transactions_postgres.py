"""B-SEN-03 real commits/concurrency on disposable schemas, never public DML."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import re
import sys
from threading import Barrier, Event
import time
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.models import Company, Site, Equipment, Sensor
from app.schemas.sensor import SensorCreate, SensorUpdate
from app.services.sensor_service import SensorService
from app.services.sensor_errors import SensorWriteError

BASE = dict(name="SYNTHETIC sensor", code="NEW", sensor_type="temperature", unit="°C", equipment_id=1)


@pytest.fixture(scope="module")
def owner():
    if os.environ.get("BSEN03_POSTGRES_QUALIFY") != "1":
        pytest.skip("Explicit isolated PostgreSQL qualification required")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"infra/development"))
    import manage, auth_mvp
    config = manage.load_config("D:/integration/industrial-predict/development/config.json")
    engine = auth_mvp.engine(config, "admin")
    try:
        with engine.connect() as c:
            auth_mvp.identity(c, config, "admin", revision="rbac_042_permissions")
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def isolated(owner):
    name = "bsen03_test_" + uuid4().hex
    assert re.fullmatch(r"bsen03_test_[0-9a-f]{32}", name)
    engine = owner.execution_options(schema_translate_map={None: name})
    created = False
    try:
        with owner.begin() as c:
            c.exec_driver_sql(f'CREATE SCHEMA "{name}"'); created = True
            Company.metadata.create_all(c.execution_options(schema_translate_map={None: name}),
                tables=[m.__table__ for m in (Company, Site, Equipment, Sensor)], checkfirst=False)
        with Session(engine) as db:
            for company in (1, 2):
                db.add(Company(id=company, name="SYNTHETIC", code=f"C{company}")); db.flush()
                db.add(Site(id=company, company_id=company, name="SYNTHETIC", code=f"S{company}")); db.flush()
                db.add(Equipment(id=company, site_id=company, name="SYNTHETIC", code=f"E{company}", equipment_type="pump")); db.flush()
                db.add(Sensor(id=company*10, **(BASE | {"code": f"ORIGINAL-{company}", "equipment_id": company})))
            db.commit()  # Native committed fixture; no outer rollback/savepoint.
        yield SimpleNamespace(engine=engine, owner=owner, name=name)
    finally:
        if created:
            assert re.fullmatch(r"bsen03_test_[0-9a-f]{32}", name)
            with owner.begin() as c:
                c.exec_driver_sql(f'DROP SCHEMA "{name}" CASCADE')
            assert name not in inspect(owner).get_schema_names()


def rows(x):
    with Session(x.engine) as db:
        return {s.id: {c.name: getattr(s, c.name) for c in Sensor.__table__.columns}
                for s in db.scalars(select(Sensor))}


def limits(db):
    # Bounded waits only for these disposable test transactions.
    db.execute(text("SET LOCAL lock_timeout = '8s'"))
    db.execute(text("SET LOCAL statement_timeout = '15s'"))


def test_committed_create_patch_and_nullable_omission_contract(isolated):
    x = isolated
    with Session(x.engine) as db:
        sensor = SensorService(db).create(SensorCreate(**BASE))
        identifier = sensor.id
        assert not db.in_transaction()
        result = SensorService(db).update(sensor, SensorUpdate(name=" Updated ", description=None))
        assert result.name == " Updated " and result.description is None
        assert not db.in_transaction()
    persisted = rows(x)
    assert len(persisted) == 3 and persisted[identifier]["code"] == "NEW"
    assert persisted[identifier]["name"] == " Updated " and persisted[identifier]["equipment_id"] == 1


@pytest.mark.parametrize("operation", ["create", "update"])
def test_unique_race_has_one_committed_winner_and_one_atomic_rollback(isolated, operation):
    x, barrier = isolated, Barrier(2)
    before = rows(x)
    def worker(index):
        with Session(x.engine) as db:
            limits(db)
            service = SensorService(db)
            sensor = db.get(Sensor, 10 * index) if operation == "update" else None
            lookup = service.repository.get_by_code
            def synchronized(code):
                result = lookup(code)
                assert result is None
                barrier.wait(timeout=10)
                return result
            service.repository.get_by_code = synchronized
            try:
                result = (service.create(SensorCreate(**(BASE | {"code": "RACE", "name": f"WIN-{index}", "equipment_id": index})))
                          if operation == "create" else service.update(sensor, SensorUpdate(code="RACE", name=f"WIN-{index}", description="Changed")))
                assert not db.in_transaction()
                return ("winner", index, result.id)
            except SensorWriteError as error:
                assert error.code == "SENSOR_CODE_CONFLICT" and error.status == 409
                assert db.is_active and not db.in_transaction()
                assert db.scalar(select(Sensor.id).where(Sensor.code == "RACE")) is not None
                return ("loser", index, None)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker, i) for i in (1, 2)]
        result = [f.result(timeout=25) for f in futures]
    assert sorted(item[0] for item in result) == ["loser", "winner"]
    after = rows(x)
    assert sum(row["code"] == "RACE" for row in after.values()) == 1
    if operation == "update":
        loser = next(item[1]*10 for item in result if item[0] == "loser")
        assert after[loser] == before[loser]
    else:
        assert len(after) == len(before) + 1
        assert all(after[identifier] == row for identifier, row in before.items())


def test_same_row_updates_are_serialized_with_real_postgres_blocking(isolated):
    x = isolated
    first_flushed, second_entered, release = Event(), Event(), Event()
    second_pid = []
    def first():
        with Session(x.engine) as db:
            limits(db); service = SensorService(db)
            original = service.repository.update
            def held(sensor):
                original(sensor); first_flushed.set()
                assert release.wait(12)
                return sensor
            service.repository.update = held
            return service.update(db.get(Sensor, 10), SensorUpdate(name="First committed")).name
    def second():
        assert first_flushed.wait(10)
        with Session(x.engine) as db:
            limits(db); service = SensorService(db)
            second_pid.append(db.scalar(text("SELECT pg_backend_pid()")))
            stale = db.get(Sensor, 10)
            assert stale.name == BASE["name"]
            original = service.repository.get_for_update
            def waiting(identifier):
                second_entered.set()
                return original(identifier)
            service.repository.get_for_update = waiting
            result = service.update(stale, SensorUpdate(description="Second committed"))
            return result.name, result.description
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(first); b = pool.submit(second)
        try:
            assert second_entered.wait(10)
            deadline, blocked = time.monotonic()+5, False
            while time.monotonic() < deadline:
                with x.owner.connect() as c:
                    blocked = bool(c.scalar(text("SELECT cardinality(pg_catalog.pg_blocking_pids(:pid)) > 0"), {"pid": second_pid[0]}))
                if blocked: break
                Event().wait(.05)
            assert blocked, "The second real PostgreSQL transaction must wait for the first row lock"
        finally:
            release.set()
        assert a.result(timeout=20) == "First committed"
        assert b.result(timeout=20) == ("First committed", "Second committed")
    assert rows(x)[10]["name"] == "First committed" and rows(x)[10]["description"] == "Second committed"


@pytest.mark.parametrize("operation", ["create", "update"])
def test_parent_deleted_after_precheck_is_a_safe_fk_conflict(isolated, operation):
    x, reached, release = isolated, Event(), Event()
    before = rows(x)[10]
    def writer():
        with Session(x.engine) as db:
            limits(db); service = SensorService(db)
            repository_method = getattr(service.repository, operation)
            def held(sensor):
                reached.set(); assert release.wait(10)
                return repository_method(sensor)
            setattr(service.repository, operation, held)
            with pytest.raises(SensorWriteError) as caught:
                if operation == "create": service.create(SensorCreate(**(BASE | {"code": "FK-RACE", "equipment_id": 2})))
                else: service.update(db.get(Sensor, 10), SensorUpdate(equipment_id=2, name="Must rollback"))
            assert caught.value.code == "SENSOR_EQUIPMENT_UNAVAILABLE"
            assert db.is_active and not db.in_transaction()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(writer)
        try:
            assert reached.wait(10)
            with x.engine.begin() as c:
                c.execute(Equipment.__table__.delete().where(Equipment.id == 2))
        finally:
            release.set()
        future.result(timeout=20)
    assert rows(x)[10] == before
    assert not any(row["code"] == "FK-RACE" for row in rows(x).values())


@pytest.mark.parametrize("stage", ["refresh", "commit"])
def test_post_flush_failure_has_no_committed_partial_patch(isolated, stage, monkeypatch):
    x = isolated
    before = rows(x)
    with Session(x.engine) as db:
        service = SensorService(db)
        def fail(*args, **kwargs): raise RuntimeError("Injected pre-commit failure")
        monkeypatch.setattr(db, stage, fail)
        with pytest.raises(RuntimeError):
            service.update(db.get(Sensor, 10), SensorUpdate(name="Must rollback", code="CHANGED", description=None))
        assert db.is_active and not db.in_transaction()
        assert db.scalar(select(Sensor.id).where(Sensor.id == 10)) == 10
    assert rows(x) == before


def test_lost_commit_acknowledgement_is_uncertain_and_never_automatically_retried(isolated, monkeypatch):
    x = isolated
    with Session(x.engine) as db:
        commit, calls = db.commit, []
        def lost_reply():
            calls.append(True)
            commit()  # The database really commits, then its acknowledgement is lost.
            driver = Exception("PRIVATE transport")
            driver.sqlstate = "08006"
            raise OperationalError("PRIVATE SQL", {}, driver)
        monkeypatch.setattr(db, "commit", lost_reply)
        with pytest.raises(SensorWriteError) as caught:
            SensorService(db).create(SensorCreate(**(BASE | {"code": "UNCERTAIN"})))
        assert caught.value.status == 503 and caught.value.code == "SENSOR_WRITE_UNCONFIRMED"
        assert calls == [True] and not db.in_transaction()
    committed = [row for row in rows(x).values() if row["code"] == "UNCERTAIN"]
    assert len(committed) == 1 and committed[0]["name"] == BASE["name"]
