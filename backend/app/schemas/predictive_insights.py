from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.equipment_monitoring import (
    MonitoringIntervention, MonitoringRecommendation, MonitoringSite, ObservableConditionAssessment,
)

Condition = Literal['STATISTICAL_DEVIATION', 'NO_DEVIATION_OBSERVED', 'INDETERMINATE']


class Capability(BaseModel):
    status: Literal['NOT_QUALIFIED', 'DESCRIPTIVE_ONLY']
    reason: str


class Capabilities(BaseModel):
    failure_risk: Capability
    health_score: Capability
    rul: Capability


class InsightEquipment(BaseModel):
    id: int
    name: str
    code: str
    site_id: int
    site_name: str
    action_required: bool
    condition: Condition
    sensors_total: int
    sensors_with_measurement: int
    sensors_currently_analyzed: int
    coverage_gap: bool


class InsightIndicators(BaseModel):
    total: int
    action_required: int
    statistical_deviation: int
    coverage_gap: int


class InsightPage(BaseModel):
    company_id: int
    evaluated_at: datetime
    capabilities: Capabilities
    indicators: InsightIndicators
    items: list[InsightEquipment]
    sites: list[MonitoringSite]
    page: int
    page_size: int
    pages: int


class ObservationReference(BaseModel):
    measurement_id: int
    sensor_id: int
    alert_id: int | None


class ActionReferences(BaseModel):
    maintenance_ids: list[int]
    recommendation_ids: list[int]
    truncated: bool


class InsightDetail(BaseModel):
    company_id: int
    equipment: InsightEquipment
    capabilities: Capabilities
    observable_condition: ObservableConditionAssessment
    observations: list[ObservationReference]
    actions: ActionReferences
    recommendations: list[MonitoringRecommendation]
    interventions: list[MonitoringIntervention]
