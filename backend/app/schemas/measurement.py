from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from app.core.enums import MeasurementQuality
from app.services.measurement_numeric import finite_measurement_number

MeasurementNumber = Annotated[float, BeforeValidator(finite_measurement_number)]
MeasurementId = Annotated[int, Field(strict=True, gt=0)]


def non_null(value):
    if value is None:
        raise PydanticCustomError('measurement_null_not_allowed',
            'Ce champ ne peut pas être nul ; en modification, omettez-le pour conserver sa valeur.')
    return value


class MeasurementBase(BaseModel):
    timestamp: datetime
    value: MeasurementNumber
    quality: MeasurementQuality = MeasurementQuality.GOOD

    @field_validator('timestamp', 'value', 'quality', mode='before')
    @classmethod
    def reject_null(cls, value):
        return non_null(value)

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
    sensor_id: MeasurementId

    @field_validator('sensor_id', mode='before')
    @classmethod
    def reject_null_sensor(cls, value):
        return non_null(value)


class MeasurementUpdate(BaseModel):
    # Internal defaults represent omission only; supplied null is never valid.
    # Match SensorUpdate and exclude_unset in the existing service.
    timestamp: datetime = Field(default=None)
    value: MeasurementNumber = Field(default=None)
    quality: MeasurementQuality = Field(default=None)

    @field_validator('timestamp', 'value', 'quality', mode='before')
    @classmethod
    def reject_null(cls, value):
        return non_null(value)

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp_timezone(
        cls,
        value: datetime,
    ) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include timezone information")

        return value


class MeasurementRead(MeasurementBase):
    model_config = ConfigDict(from_attributes=True)

    id: MeasurementId
    sensor_id: MeasurementId
    # A read must reflect the stored quality, never synthesize the create default.
    quality: MeasurementQuality

    @field_validator('timestamp')
    @classmethod
    def read_timestamp_utc(cls, value: datetime) -> datetime:
        # Read projection only: do not change Create/Update or stored instants.
        return value.astimezone(timezone.utc)
