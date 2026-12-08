from datetime import datetime, timezone, timedelta
from typing import Literal
import re
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.schemas.r102_tracking import Status

Type = Literal['preventive','corrective','predictive']
Priority = Literal['low','medium','high','critical']


def creation_text(value, maximum, *, multiline=False):
    if value is None:
        return None
    if not isinstance(value,str):
        raise ValueError('Text required')
    value=value.replace('\r\n','\n').replace('\r','\n')
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]' if multiline else r'[\x00-\x1f\x7f]',value):
        raise ValueError('Invalid control character')
    value=re.sub(r'^[\s\uFEFF]+|[\s\uFEFF]+$','',value)
    if len(value)>maximum:raise ValueError('Text too long')
    return value or None


class InterventionCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    expected_tracking_version: int = Field(strict=True,ge=1,le=2)
    title: str = Field(min_length=1,max_length=255)
    maintenance_type: Type
    priority: Priority
    description: str | None = None
    planned_at: datetime | None = None

    @field_validator('title',mode='before')
    @classmethod
    def title_text(cls,value):
        result=creation_text(value,255)
        if not result:raise ValueError('Title required')
        return result

    @field_validator('description',mode='before')
    @classmethod
    def description_text(cls,value):return creation_text(value,2000,multiline=True)

    @field_validator('planned_at')
    @classmethod
    def aware(cls,value):
        if value is not None:
            if value.utcoffset() is None:raise ValueError('Timezone required')
            return value.astimezone(timezone.utc)
        return value


class LinkedIntervention(BaseModel):
    model_config=ConfigDict(extra='forbid')
    maintenance_id: int = Field(gt=0)
    title: str
    maintenance_type: Type
    priority: Priority
    status: Literal['planned','in_progress','completed','cancelled']
    planned_at: datetime | None
    created_by_user_id: int = Field(gt=0)
    creator_label: str | None
    created_at: datetime

    @field_validator('created_at','planned_at')
    @classmethod
    def utc(cls,value):
        if value is not None:
            if value.utcoffset() is None:raise ValueError('Timezone required')
            return value.astimezone(timezone.utc)
        return value


class InterventionView(BaseModel):
    model_config=ConfigDict(extra='forbid')
    recommendation_id: int = Field(gt=0)
    company_id: int = Field(gt=0)
    equipment_id: int = Field(gt=0)
    decision_status: Status
    tracking_version: int = Field(ge=0,le=2)
    source_synthetic: bool
    intervention: LinkedIntervention | None

    @model_validator(mode='after')
    def coherent(self):
        if (self.decision_status=='PENDING') != (self.tracking_version==0):raise ValueError('Incoherent decision')
        if self.decision_status=='UNDER_REVIEW' and self.tracking_version!=1:raise ValueError('Incoherent decision')
        if self.intervention is not None and self.decision_status!='ACTION_REQUIRED':raise ValueError('Incoherent link')
        return self
