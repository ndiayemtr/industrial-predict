from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from app.core.enums import SensorStatus


class SensorBase(BaseModel):
    name: str
    code: str
    sensor_type: str
    unit: str = Field(
        min_length=1,
    )
    description: str | None = None
    status: SensorStatus = SensorStatus.ACTIVE


# Match the existing Angular trim/blank check without normalizing stored text.
_FORM_WHITESPACE = "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"


def _nonblank(value: str) -> str:
    if not value.strip(_FORM_WHITESPACE):
        raise PydanticCustomError("sensor_blank", "Ce champ ne doit pas être blanc.")
    return value


SensorName = Annotated[str, Field(min_length=1, max_length=150), AfterValidator(_nonblank)]
SensorCode = Annotated[str, Field(min_length=1, max_length=100), AfterValidator(_nonblank)]
SensorType = Annotated[str, Field(min_length=1, max_length=100), AfterValidator(_nonblank)]
SensorUnit = Annotated[str, Field(min_length=1, max_length=30), AfterValidator(_nonblank)]


class SensorCreate(SensorBase):
    name: SensorName
    code: SensorCode
    sensor_type: SensorType
    unit: SensorUnit
    equipment_id: int


class SensorUpdate(BaseModel):
    # Omitted fields have an internal default but never enter exclude_unset.
    # Supplied values must be non-null, including in the generated API schema.
    name: SensorName = Field(default=None)
    code: SensorCode = Field(default=None)
    sensor_type: SensorType = Field(default=None)
    unit: SensorUnit = Field(default=None)
    description: str | None = None
    status: SensorStatus = Field(default=None)
    equipment_id: int = Field(default=None)

    @field_validator("name", "code", "sensor_type", "unit", "status", "equipment_id", mode="before")
    @classmethod
    def reject_explicit_null(cls, value):
        if value is None:
            raise PydanticCustomError(
                "sensor_null_not_allowed",
                "Ce champ ne peut pas être nul ; omettez-le pour conserver sa valeur.",
            )
        return value


class SensorRead(SensorBase):
    id: int
    equipment_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
