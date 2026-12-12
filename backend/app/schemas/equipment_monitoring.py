"""Read-only EM-01 contracts. Signals are evidence, never a health score."""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class MonitoringEquipment(BaseModel):
    id: int
    name: str
    code: str
    site_id: int
    site_name: str
    sensor_count: int
    analyzed_sensor_count: int
    anomaly_count: int
    action_required: bool
    analysis_state: Literal['ANOMALY', 'NO_ANOMALY', 'INSUFFICIENT_DATA']
    last_measurement_id: int | None
    last_sensor_name: str | None
    last_value: float | None
    last_unit: str | None
    last_measured_at: datetime | None
    last_analyzed_at: datetime | None


class MonitoringKpis(BaseModel):
    total: int
    anomaly: int
    action_required: int
    insufficient_data: int


class MonitoringSite(BaseModel):
    id: int
    name: str


class MonitoringPage(BaseModel):
    company_id: int
    items: list[MonitoringEquipment]
    kpis: MonitoringKpis
    sites: list[MonitoringSite]
    total: int
    page: int
    page_size: int
    pages: int


class MonitoringReading(BaseModel):
    id: int
    timestamp: datetime
    value: float
    quality: str


class MonitoringSensor(BaseModel):
    id: int
    name: str
    code: str
    unit: str
    status: str
    readings: list[MonitoringReading]


class MonitoringAnalysis(BaseModel):
    source: Literal['P101', 'R102']
    id: int
    sensor_id: int
    measurement_id: int
    measured_at: datetime
    analyzed_at: datetime
    is_alert: bool
    synthetic: bool | None
    explanation: str | None
    statistics: dict = Field(default_factory=dict)


class MonitoringRecommendation(BaseModel):
    id: int
    sensor_id: int
    target_measurement_id: int
    recorded_at: datetime
    title: str
    explanation: str
    status: str
    synthetic: bool
    maintenance_id: int | None


class MonitoringIntervention(BaseModel):
    id: int
    title: str
    status: str
    priority: str


class MonitoringDetail(BaseModel):
    company_id: int
    equipment: MonitoringEquipment
    sensors: list[MonitoringSensor]
    analyses: list[MonitoringAnalysis]
    recommendations: list[MonitoringRecommendation]
    interventions: list[MonitoringIntervention]
    analysis_total: int
    recommendation_total: int
    intervention_total: int
    readings_per_sensor_limit: int = 100
