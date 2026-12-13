from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict


class AcknowledgeCommand(BaseModel):
    model_config = ConfigDict(extra='forbid')


class AlertRead(BaseModel):
    id: int  # Stable existing measurement id, scoped by its authorized company.
    company_id: int
    site_id: int
    site_name: str
    equipment_id: int
    equipment_name: str
    equipment_code: str
    sensor_id: int
    sensor_name: str
    unit: str
    measured_at: datetime
    observed_value: float
    detected_at: datetime
    severity: str | None
    source_kind: Literal['P101', 'R102']
    source_id: int
    witness_count: int
    status: Literal['NEW', 'ACKNOWLEDGED']
    acknowledged_at: datetime | None
    acknowledged_by: int | None
    acknowledged_by_label: str | None = None


class AlertIndicators(BaseModel):
    total: int
    new: int
    acknowledged: int
    critical_new: int | None


class AlertPage(BaseModel):
    items: list[AlertRead]
    indicators: AlertIndicators
    total: int
    page: int
    page_size: int
    pages: int
    sites: list[dict[str, Any]]
    equipments: list[dict[str, Any]]
    severities: list[str]


class AlertDetail(AlertRead):
    witnesses: list[dict[str, Any]]
    witness_limit: int = 100
    acknowledgement_source: dict[str, Any] | None = None
