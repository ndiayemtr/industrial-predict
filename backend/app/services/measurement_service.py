from datetime import datetime
from contextlib import contextmanager

from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from app.core.pagination import build_page

from app.models.measurement import Measurement
from app.repositories.measurement_repository import MeasurementRepository
from app.repositories.sensor_repository import SensorRepository
from app.schemas.measurement import MeasurementCreate, MeasurementUpdate, MeasurementRead
from app.services.measurement_period import measurement_period
from app.services.measurement_errors import (MeasurementWriteError, sensor_unavailable,
    concurrent_write, storage_failure, integrity_failure)


class MeasurementService:

    def __init__(self, db: Session):
        self.repository = MeasurementRepository(db)
        self.sensor_repository = SensorRepository(db)
        self.db = db

    def get_paginated(
        self,
        *,
        page: int,
        page_size: int,
        sensor_id: int | None = None,
        quality: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ):
        start_time, end_time = measurement_period(start_time, end_time)

        offset = (page - 1) * page_size

        items = self.repository.get_paginated(
            offset=offset,
            limit=page_size,
            sensor_id=sensor_id,
            quality=quality,
            start_time=start_time,
            end_time=end_time,
        )

        total = self.repository.count_all(
            sensor_id=sensor_id,
            quality=quality,
            start_time=start_time,
            end_time=end_time,
        )

        return build_page(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
    )

    def get_all(self) -> list[Measurement]:
        return self.repository.get_all()

    def get_by_id(self, measurement_id: int) -> Measurement | None:
        return self.repository.get_by_id(measurement_id)

    def get_by_sensor_id(self, sensor_id: int) -> list[Measurement]:
        sensor = self.sensor_repository.get_by_id(sensor_id)

        if not sensor:
            raise ValueError("Sensor not found")

        return self.repository.get_by_sensor_id(sensor_id)

    def get_by_sensor_and_period(
        self,
        sensor_id: int,
        start_time: datetime,
        end_time: datetime,
    ) -> list[Measurement]:
        start_time, end_time = measurement_period(start_time, end_time, required=True)
        sensor = self.sensor_repository.get_by_id(sensor_id)

        if not sensor:
            raise ValueError("Sensor not found")

        return self.repository.get_by_sensor_and_period(
            sensor_id,
            start_time,
            end_time,
        )

    def create(
        self,
        data: MeasurementCreate,
    ) -> Measurement:

        with self._write_transaction():
            if self.repository.lock_sensor_chain(data.sensor_id) is None:
                raise sensor_unavailable()
            measurement = Measurement(**data.model_dump())
            self.repository.create(measurement)
            MeasurementRead.model_validate(measurement)
        return measurement

    def update(
        self,
        measurement: Measurement,
        data: MeasurementUpdate,
    ) -> Measurement:

        with self._write_transaction():
            measurement = self._locked(measurement)
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(measurement, field, value)
            self.repository.update(measurement)
            MeasurementRead.model_validate(measurement)
        return measurement

    def delete(
        self,
        measurement: Measurement,
    ) -> None:

        with self._write_transaction():
            self.repository.delete(self._locked(measurement))

    def _locked(self, measurement):
        sensor_id, identifier = measurement.sensor_id, measurement.id
        if self.repository.lock_sensor_chain(sensor_id) is None:
            raise sensor_unavailable()
        current = self.repository.get_for_update(identifier)
        if current is None:
            raise MeasurementWriteError('MEASUREMENT_NOT_FOUND', 'La mesure est indisponible.', status=404)
        if current.sensor_id != sensor_id:
            raise concurrent_write()
        return current

    def _rollback(self):
        try:
            self.db.rollback()
        except Exception:
            try:
                self.db.invalidate()
            except Exception:
                pass
            raise storage_failure(uncertain=True) from None

    @contextmanager
    def _write_transaction(self):
        # Request-scoped legacy service owns the single commit, like B-SEN-03.
        # No nested unit of work, automatic retry or read after commit.
        committing = False
        try:
            with self.db.no_autoflush:
                yield
            previous = self.db.expire_on_commit
            try:
                self.db.expire_on_commit = False
                committing = True
                self.db.commit()
            finally:
                self.db.expire_on_commit = previous
        except IntegrityError as error:
            self._rollback()
            raise integrity_failure(error) from None
        except DBAPIError as error:
            self._rollback()
            state = getattr(error.orig, 'sqlstate', None) or getattr(error.orig, 'pgcode', None)
            raise (concurrent_write() if state in ('40001','40P01','55P03')
                else integrity_failure(error) if state in ('22001','22003','23502','23514')
                else storage_failure(uncertain=committing)) from None
        except StaleDataError:
            self._rollback()
            raise concurrent_write() from None
        except MeasurementWriteError:
            self._rollback()
            raise
        except Exception:
            self._rollback()
            raise storage_failure(uncertain=committing) from None
