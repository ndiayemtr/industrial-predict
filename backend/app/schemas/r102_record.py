from datetime import datetime, timedelta
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.schemas.p101_analysis import AnalysisRequest, ComputedAnalysis


class RecordRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    analysis: AnalysisRequest
    expected_business_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')


class RecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra='forbid')
    id: int
    company_id: int
    equipment_id: int
    sensor_id: int
    target_measurement_id: int
    rule_id: str
    rule_version: str
    synthetic: bool
    author_label: str | None = Field(default=None,max_length=254,exclude_if=lambda v:v is None)
    author_user_id: int
    recorded_at: datetime
    snapshot: ComputedAnalysis

    @field_validator('recorded_at')
    @classmethod
    def utc(cls, value):
        if value.utcoffset() != timedelta(0):
            raise ValueError('UTC required')
        return value


class RecordResult(BaseModel):
    created: bool
    record: RecordRead
