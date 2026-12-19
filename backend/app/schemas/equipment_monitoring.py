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


class ObservationCoverage(BaseModel):
    numerator: int
    denominator: int
    ratio: float | None


class ObservableDataCoverage(BaseModel):
    supported_sensors: ObservationCoverage
    sensors_with_measurement: ObservationCoverage
    sensors_with_analysis: ObservationCoverage
    latest_measurements_analyzed: ObservationCoverage
    latest_measurement_quality_counts: dict[str, int]
    operational_freshness: Literal['NOT_QUALIFIED'] = 'NOT_QUALIFIED'


class ObservableMeasurement(BaseModel):
    id: int
    measured_at: datetime
    age_seconds: float
    quality: str
    finite_value: bool


class ObservableWitness(BaseModel):
    source: Literal['P101', 'R102']
    id: int
    protocol_version: str | None
    predicted_at: datetime | None
    recorded_at: datetime
    recording_age_seconds: float
    is_alert: bool
    provenance: Literal['SYNTHETIC', 'DECLARED_NON_SYNTHETIC', 'UNDETERMINED']
    operational_exclusions: list[str]


class ObservableEvidence(BaseModel):
    availability: Literal['NO_MEASUREMENT', 'NO_ADMISSIBLE_WITNESS', 'HISTORICAL_ONLY', 'LATEST_MEASUREMENT_ANALYZED']
    witness_total: int
    alert_witness_total: int
    older_witness_total: int
    contradictory: bool
    witnesses: list[ObservableWitness]
    operational_eligible: Literal[False] = False


class ObservableSensorCondition(BaseModel):
    sensor_id: int
    unit: str
    supported: bool
    latest_measurement: ObservableMeasurement | None
    latest_analyzed_measurement: ObservableMeasurement | None
    condition: Literal['STATISTICAL_DEVIATION', 'NO_DEVIATION_OBSERVED', 'INDETERMINATE']
    reasons: list[str]
    evidence: ObservableEvidence


class ObservableMaintenanceContext(BaseModel):
    action_required: bool
    recommendation_total: int
    intervention_total: int


class ObservableConditionAssessment(BaseModel):
    rules_version: Literal['pi-ml-07-a-v1'] = 'pi-ml-07-a-v1'
    evaluated_at: datetime
    witnesses_per_sensor_limit: int
    data_coverage: ObservableDataCoverage
    sensors: list[ObservableSensorCondition]
    maintenance_context: ObservableMaintenanceContext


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
    observable_condition: ObservableConditionAssessment
    readings_per_sensor_limit: int = 100
