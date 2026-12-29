"""B-MES-04 constraints/locks/commit acknowledgement, disposable same-server schema."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import re
import time
from unittest.mock import Mock
import pytest
from sqlalchemy import select, func, text
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.orm import Session
from test_sensor_write_postgres import engines, scope
from test_measurement_temporal_postgres import readings
from app.models import Measurement
from app.schemas.measurement import MeasurementCreate, MeasurementUpdate
from app.services.measurement_service import MeasurementService
from app.services.measurement_errors import MeasurementWriteError

BASE=dict(sensor_id=1,timestamp='2026-12-29T12:00:00.123456Z',value=0)


def sequence(x):
    with x.owner.begin() as c:
        c.exec_driver_sql(f"SELECT setval(pg_get_serial_sequence('{x.schema}.measurements','id'),250)")


@pytest.mark.parametrize('field,value,code',[
    ('sensor_id',999999,'MEASUREMENT_SENSOR_UNAVAILABLE'),
    ('id',9,'MEASUREMENT_UNIQUENESS_CONFLICT'),
    ('value',None,'MEASUREMENT_CONSTRAINT_CONFLICT'),
    ('quality','X'*31,'MEASUREMENT_CONSTRAINT_CONFLICT'),
])
def test_real_sql_failure_has_no_partial_row_and_session_can_be_reused(readings,field,value,code):
    x=readings;sequence(x)
    with Session(x.owner_test) as db:
        service=MeasurementService(db);original=service.repository.create
        before=db.scalar(select(func.count()).select_from(Measurement))
        def invalid(row):setattr(row,field,value);return original(row)
        service.repository.create=invalid
        with pytest.raises(MeasurementWriteError) as caught:service.create(MeasurementCreate(**BASE))
        assert caught.value.code==code and caught.value.status==409
        assert x.schema not in str(caught.value.detail()) and 'INSERT' not in str(caught.value.detail())
        assert db.is_active and db.scalar(select(func.count()).select_from(Measurement))==before
        service.repository.create=original
        row=service.create(MeasurementCreate(**BASE));assert row.value==0 and row.quality=='good'
        assert db.scalar(select(func.count()).select_from(Measurement))==before+1


def test_deferred_fk_failure_at_commit_rolls_back_every_row(readings):
    x=readings;sequence(x)
    with x.owner.begin() as c:
        name=c.execute(text("SELECT conname FROM pg_constraint WHERE conrelid=CAST(:table AS regclass) AND contype='f'"),{'table':f'{x.schema}.measurements'}).scalar_one()
        assert re.fullmatch(r'[A-Za-z0-9_]+',name)
        c.exec_driver_sql(f'ALTER TABLE {x.schema}.measurements ALTER CONSTRAINT "{name}" DEFERRABLE INITIALLY DEFERRED')
    with Session(x.owner_test) as db:
        service=MeasurementService(db);original=service.repository.create
        before=db.scalar(select(func.count()).select_from(Measurement))
        def rows(row):
            original(row)
            db.add(Measurement(sensor_id=999999,timestamp=row.timestamp,value=1,quality='good'));db.flush()
            return row
        service.repository.create=rows
        with pytest.raises(MeasurementWriteError) as caught:service.create(MeasurementCreate(**BASE))
        assert caught.value.code=='MEASUREMENT_SENSOR_UNAVAILABLE'
        assert db.is_active and db.scalar(select(func.count()).select_from(Measurement))==before


def test_no_invented_instant_uniqueness_and_failed_patch_restores_all_columns(readings):
    x=readings;sequence(x)
    with Session(x.owner_test) as db:
        service=MeasurementService(db)
        a=service.create(MeasurementCreate(**BASE))
        b=service.create(MeasurementCreate(**(BASE|{'value':1})))
        assert a.id!=b.id and a.timestamp==b.timestamp
        update=service.repository.update
        def invalid(row):row.quality='X'*31;return update(row)
        service.repository.update=invalid
        with pytest.raises(MeasurementWriteError) as caught:
            service.update(a,MeasurementUpdate(value=222,quality='suspect'))
        assert caught.value.code=='MEASUREMENT_CONSTRAINT_CONFLICT'
        assert a.value==0 and a.quality=='good' and db.is_active
        service.repository.update=update
        identifier=b.id;service.delete(b)
        assert db.get(Measurement,identifier) is None


def test_lost_commit_acknowledgement_never_retries_a_committed_insert(readings):
    x=readings;sequence(x)
    with Session(x.owner_test) as db:
        service=MeasurementService(db);commit=db.commit
        before=db.scalar(select(func.count()).select_from(Measurement))
        original=Exception('PRIVATE acknowledgement');original.sqlstate='08006'
        def lost():commit();raise OperationalError('PRIVATE',{},original,connection_invalidated=True)
        db.commit=Mock(side_effect=lost)
        with pytest.raises(MeasurementWriteError) as caught:service.create(MeasurementCreate(**BASE))
        assert caught.value.code=='MEASUREMENT_WRITE_UNCONFIRMED' and caught.value.status==503
        db.commit.assert_called_once()
    with Session(x.owner_test) as db:
        assert db.scalar(select(func.count()).select_from(Measurement))==before+1


def test_concurrent_disjoint_patches_refresh_the_locked_row(readings):
    x=readings;stale=Event();held=Event();release=Event();second=Event();pids=[]
    def first():
        assert stale.wait(5)
        with Session(x.owner_test) as db:
            service=MeasurementService(db);row=db.get(Measurement,9);lock=service.repository.get_for_update
            def pause(identifier):
                result=lock(identifier);held.set();assert release.wait(8);return result
            service.repository.get_for_update=pause
            service.update(row,MeasurementUpdate(value=111))
    def next_patch():
        with Session(x.owner_test) as db:
            row=db.get(Measurement,9);assert row.value==9;stale.set();assert held.wait(5)
            pids.append(db.execute(text('SELECT pg_backend_pid()')).scalar_one());second.set()
            MeasurementService(db).update(row,MeasurementUpdate(quality='suspect'))
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(first);b=pool.submit(next_patch)
        try:
            assert held.wait(5) and second.wait(5)
            deadline=time.monotonic()+3;waiting=False
            while time.monotonic()<deadline:
                with x.owner.connect() as c:
                    waiting=c.execute(text("SELECT wait_event_type='Lock' FROM pg_stat_activity WHERE pid=:pid"),{'pid':pids[0]}).scalar_one_or_none()
                if waiting:break
                time.sleep(.02)
            assert waiting,'Second patch must actually wait on the row lock'
        finally:release.set()
        a.result(timeout=10);b.result(timeout=10)
    with Session(x.owner_test) as db:
        row=db.get(Measurement,9);assert row.value==111 and row.quality=='suspect' and row.sensor_id==1


def test_industrial_chain_cannot_move_while_creation_is_pending(readings):
    x=readings;sequence(x);held=Event();release=Event()
    def create():
        with Session(x.owner_test) as db:
            service=MeasurementService(db);original=service.repository.create
            def pause(row):held.set();assert release.wait(8);return original(row)
            service.repository.create=pause;service.create(MeasurementCreate(**BASE))
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(create)
        try:
            assert held.wait(5)
            for table,field in [('sensors','equipment_id'),('equipments','site_id'),('sites','company_id')]:
                with pytest.raises(DBAPIError) as caught:
                    with x.owner.begin() as c:
                        c.exec_driver_sql("SET LOCAL lock_timeout='100ms'")
                        c.exec_driver_sql(f'UPDATE {x.schema}.{table} SET {field}=2 WHERE id=1')
                assert caught.value.orig.sqlstate=='55P03'
        finally:release.set()
        future.result(timeout=10)
