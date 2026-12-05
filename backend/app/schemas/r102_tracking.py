from datetime import datetime, timedelta
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator


class TakeOwnership(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    action: Literal['TAKE_OWNERSHIP']
    expected_version: int = Field(ge=0, le=2147483647)


class TrackingEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra='forbid')
    id: int = Field(gt=0)
    recommendation_id: int = Field(gt=0)
    action: Literal['TAKE_OWNERSHIP']
    from_status: Literal['PENDING']
    to_status: Literal['UNDER_REVIEW']
    version: Literal[1]
    actor_user_id: int = Field(gt=0)
    occurred_at: datetime

    @field_validator('occurred_at')
    @classmethod
    def utc(cls, value):
        if value.utcoffset() != timedelta(0):
            raise ValueError('UTC required')
        return value


class TrackingRead(BaseModel):
    model_config = ConfigDict(extra='forbid')
    recommendation_id: int = Field(gt=0)
    company_id: int = Field(gt=0)
    equipment_id: int = Field(gt=0)
    status: Literal['PENDING', 'UNDER_REVIEW']
    version: int
    owner_user_id: int | None
    taken_at: datetime | None
    events: list[TrackingEvent]

    @model_validator(mode='after')
    def coherent(self):
        if self.status == 'PENDING':
            valid = self.version == 0 and self.owner_user_id is None and self.taken_at is None and not self.events
        else:
            event = self.events[0] if len(self.events) == 1 else None
            valid = (self.version == 1 and self.owner_user_id is not None and self.owner_user_id > 0
                and self.taken_at is not None and self.taken_at.utcoffset() == timedelta(0)
                and event is not None and event.recommendation_id == self.recommendation_id
                and event.actor_user_id == self.owner_user_id and event.occurred_at == self.taken_at)
        if not valid:
            raise ValueError('Incoherent tracking')
        return self
