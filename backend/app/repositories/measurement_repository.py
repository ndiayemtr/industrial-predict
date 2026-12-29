from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.measurement import Measurement
from app.models.sensor import Sensor
from app.models.equipment import Equipment
from app.models.site import Site


class MeasurementRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_paginated(
        self,
        *,
        offset: int,
        limit: int,
        sensor_id: int | None = None,
        quality: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> list[Measurement]:
        statement = select(Measurement)

        if sensor_id is not None:
            statement = statement.where(
                Measurement.sensor_id == sensor_id
            )

        if quality is not None:
            statement = statement.where(
                Measurement.quality == quality
            )

        if start_time is not None:
            statement = statement.where(
                Measurement.timestamp >= start_time
            )

        if end_time is not None:
            statement = statement.where(
                Measurement.timestamp < end_time
            )

        statement = (
            statement
            .order_by(
                Measurement.timestamp.desc(),
                Measurement.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )

        return list(
            self.db.execute(statement)
            .scalars()
            .all()
        )

    def count_all(
        self,
        *,
        sensor_id: int | None = None,
        quality: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> int:
        statement = select(
            func.count(Measurement.id)
        )

        if sensor_id is not None:
            statement = statement.where(
                Measurement.sensor_id == sensor_id
            )

        if quality is not None:
            statement = statement.where(
                Measurement.quality == quality
            )

        if start_time is not None:
            statement = statement.where(
                Measurement.timestamp >= start_time
            )

        if end_time is not None:
            statement = statement.where(
                Measurement.timestamp < end_time
            )

        return self.db.execute(
            statement
        ).scalar_one()

    def get_all(self) -> list[Measurement]:
        statement = (
            select(Measurement)
            .order_by(Measurement.timestamp.desc(), Measurement.id.desc())
        )

        return list(self.db.scalars(statement).all())

    def get_by_id(
        self,
        measurement_id: int,
    ) -> Measurement | None:
        statement = select(Measurement).where(
            Measurement.id == measurement_id
        )

        return self.db.scalar(statement)

    def get_by_sensor_id(
        self,
        sensor_id: int,
    ) -> list[Measurement]:
        statement = (
            select(Measurement)
            .where(Measurement.sensor_id == sensor_id)
            .order_by(Measurement.timestamp.desc(), Measurement.id.desc())
        )

        return list(self.db.scalars(statement).all())

    def get_by_sensor_and_period(
        self,
        sensor_id: int,
        start_time: datetime,
        end_time: datetime,
    ) -> list[Measurement]:
        statement = (
            select(Measurement)
            .where(
                Measurement.sensor_id == sensor_id,
                Measurement.timestamp >= start_time,
                Measurement.timestamp < end_time,
            )
            .order_by(Measurement.timestamp.desc(), Measurement.id.desc())
        )

        return list(self.db.scalars(statement).all())

    def create(
        self,
        measurement: Measurement,
    ) -> Measurement:
        self.db.add(measurement)
        self.db.flush()
        self.db.refresh(measurement)

        return measurement

    def get_for_update(self, measurement_id):
        return self.db.execute(select(Measurement).where(Measurement.id == measurement_id)
            .with_for_update().execution_options(populate_existing=True)).scalar_one_or_none()

    def lock_sensor_chain(self, sensor_id):
        # Same shared industrial-chain lock pattern as the acquisition engine.
        # This is integrity locking, not authorization; legacy writes stay closed.
        return self.db.execute(select(Sensor).join(Equipment, Sensor.equipment_id == Equipment.id)
            .join(Site, Equipment.site_id == Site.id).where(Sensor.id == sensor_id)
            .with_for_update(read=True, of=(Sensor, Equipment, Site))
            .execution_options(populate_existing=True)).scalar_one_or_none()

    def update(
        self,
        measurement: Measurement,
    ) -> Measurement:
        self.db.flush()
        self.db.refresh(measurement)

        return measurement

    def delete(
        self,
        measurement: Measurement,
    ) -> None:
        self.db.delete(measurement)
        self.db.flush()
