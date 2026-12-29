from contextlib import contextmanager

from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.core.pagination import build_page

from app.models.sensor import Sensor
from app.repositories.equipment_repository import EquipmentRepository
from app.repositories.sensor_repository import SensorRepository
from app.schemas.sensor import SensorCreate, SensorUpdate
from app.services.sensor_errors import (
    SensorWriteError, code_conflict, equipment_unavailable, concurrent_write,
    unconfirmed_write, integrity_failure,
)


class SensorService:

    def __init__(self, db: Session, *, prepare_write=None):
        self.db = db
        self.prepare_write = prepare_write
        self.repository = SensorRepository(db)
        self.equipment_repository = EquipmentRepository(db)

    def get_paginated(
        self,
        *,
        page: int,
        page_size: int,
        equipment_id: int | None = None,
        status: str | None = None,
        search: str | None = None,
    ):
        offset = (page - 1) * page_size
        
        if search is not None:
            search = search.strip()

            if not search:
                search = None

        items = self.repository.get_paginated(
            offset=offset,
            limit=page_size,
            equipment_id=equipment_id,
            status=status,
            search=search,
        )

        total = self.repository.count_all(
            equipment_id=equipment_id,
            status=status,
            search=search,
        )

        return build_page(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_all(self) -> list[Sensor]:
        return self.repository.get_all()

    def get_by_id(self, sensor_id: int) -> Sensor | None:
        return self.repository.get_by_id(sensor_id)

    def get_by_equipment_id(
        self,
        equipment_id: int,
    ) -> list[Sensor]:
        return self.repository.get_by_equipment_id(equipment_id)

    def create(self, data: SensorCreate) -> Sensor:
        with self._write_transaction("create"):
            if self.equipment_repository.get_by_id(data.equipment_id) is None:
                raise equipment_unavailable()
            if self.repository.get_by_code(data.code) is not None:
                raise code_conflict()
            sensor = Sensor(**data.model_dump())
            self.repository.create(sensor)
            self.db.refresh(sensor)  # All required reads precede the single commit.
            if self.prepare_write is not None:
                self.prepare_write(sensor)
        return sensor

    def update(
        self,
        sensor: Sensor,
        data: SensorUpdate,
    ) -> Sensor:

        with self._write_transaction("update"):
            sensor = self._locked(sensor.id)
            update_data = data.model_dump(exclude_unset=True)
            if "equipment_id" in update_data and self.equipment_repository.get_by_id(update_data["equipment_id"]) is None:
                raise equipment_unavailable()
            if "code" in update_data:
                existing_sensor = self.repository.get_by_code(update_data["code"])
                if existing_sensor is not None and existing_sensor.id != sensor.id:
                    raise code_conflict()
            for field, value in update_data.items():
                setattr(sensor, field, value)
            self.repository.update(sensor)
            self.db.refresh(sensor)
            if self.prepare_write is not None:
                self.prepare_write(sensor)
        return sensor

    def delete(self, sensor: Sensor) -> None:
        with self._write_transaction("delete"):
            self.repository.delete(self._locked(sensor.id))

    def _locked(self, sensor_id: int) -> Sensor:
        sensor = self.repository.get_for_update(sensor_id)
        if sensor is None:
            raise SensorWriteError("SENSOR_NOT_FOUND", "Le capteur demandé est indisponible.", status=404)
        return sensor

    def _rollback(self):
        try:
            self.db.rollback()
        except SQLAlchemyError:
            self.db.invalidate()
            raise unconfirmed_write() from None

    @contextmanager
    def _write_transaction(self, operation):
        # This legacy service owns a request-scoped session, not a nested UoW.
        try:
            with self.db.no_autoflush:
                yield
            # Keep refreshed response fields loaded: no post-commit refresh/read.
            previous = self.db.expire_on_commit
            try:
                self.db.expire_on_commit = False
                self.db.commit()
            finally:
                self.db.expire_on_commit = previous
        except IntegrityError as error:
            self._rollback()
            raise integrity_failure(error, operation) from None
        except DBAPIError as error:
            self._rollback()
            state = getattr(error.orig, "sqlstate", None) or getattr(error.orig, "pgcode", None)
            raise (concurrent_write() if state in ("40001", "40P01", "55P03") else unconfirmed_write()) from None
        except StaleDataError:
            self._rollback()
            raise concurrent_write() from None
        except Exception:
            self._rollback()
            raise
