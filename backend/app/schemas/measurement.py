from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator

from app.core.enums import MeasurementQuality


class MeasurementBase(BaseModel):
    timestamp: datetime
    value: float
    quality: MeasurementQuality = MeasurementQuality.GOOD

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp_timezone(
        cls,
        value: datetime,
    ) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include timezone information")

        return value


class MeasurementCreate(MeasurementBase):
    sensor_id: int


class MeasurementUpdate(BaseModel):
    timestamp: datetime | None = None
    value: float | None = None
    quality: MeasurementQuality | None = None

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp_timezone(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is None:
            return value

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include timezone information")

        return value


class MeasurementRead(MeasurementBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: int

    @field_validator('timestamp')
    @classmethod
    def read_timestamp_utc(cls, value: datetime) -> datetime:
        # Read projection only: do not change Create/Update or stored instants.
        return value.astimezone(timezone.utc)
