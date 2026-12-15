"""AN-01 descriptive read model. Unknown is never encoded as a false zero."""
from pydantic import BaseModel
from app.schemas.dashboard import (DashboardScope, DashboardPeriod, RatioKPI, CategoryCount,
    EquipmentStatusSummary, OpenMaintenanceSummary, OverdueMaintenanceSummary,
    CompletedMaintenanceSummary, CorrectiveMaintenanceSummary, CoverageSummary,
    DowntimeSummary, SensorCoverageSummary, MeasurementActivitySummary, MeasurementQualitySummary,
    DailyMeasurementCount)
from app.schemas.equipment_monitoring import MonitoringKpis, MonitoringSite

class MeanKPI(BaseModel):
    value: float | None
    valid_values: int
    eligible_records: int
    coverage: RatioKPI
    unit: str = 'seconds'

class AlertAnalytics(BaseModel):
    total: int
    new: int
    acknowledged: int
    acknowledgement_ratio: RatioKPI
    acknowledgement_delay: MeanKPI
    severity: list[CategoryCount]
    daily: list[DailyMeasurementCount]

class MaintenanceAnalytics(BaseModel):
    open: OpenMaintenanceSummary
    overdue: OverdueMaintenanceSummary
    completed: CompletedMaintenanceSummary
    corrective: CorrectiveMaintenanceSummary
    duration: MeanKPI
    r102_conversion: RatioKPI
    daily: list[DailyMeasurementCount]

class EffectivenessAnalytics(BaseModel):
    completed_total: int
    eligible: int
    evaluated: int
    not_evaluated: int
    coverage: RatioKPI
    outcomes: list[CategoryCount]
    global_effectiveness_rate: None = None
    interpretation: str

class DocumentationAnalytics(BaseModel):
    downtime: DowntimeSummary
    cost_coverage: CoverageSummary
    currency: None = None

class DataAnalytics(BaseModel):
    sensor_coverage: SensorCoverageSummary
    activity: MeasurementActivitySummary
    quality: MeasurementQualitySummary
    analysis_coverage: RatioKPI
    provenance: list[CategoryCount]

class RankedEquipment(BaseModel):
    id: int
    name: str
    code: str
    site_id: int
    alerts: int

class AnalyticsEquipment(BaseModel):
    id: int
    name: str
    site_id: int

class AnalyticsRead(BaseModel):
    scope: DashboardScope
    period: DashboardPeriod
    equipment: EquipmentStatusSummary
    signals: MonitoringKpis
    alerts: AlertAnalytics
    maintenance: MaintenanceAnalytics
    effectiveness: EffectivenessAnalytics
    documentation: DocumentationAnalytics
    data: DataAnalytics
    ranking: list[RankedEquipment]
    ranked_equipment_total: int
    ranking_limit: int = 20
    sites: list[MonitoringSite]
    equipments: list[AnalyticsEquipment]
    limitations: list[str]
