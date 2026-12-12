export type AnalysisState = 'ANOMALY' | 'NO_ANOMALY' | 'INSUFFICIENT_DATA';
export const analysisLabels: Record<AnalysisState, string> = {
  ANOMALY: 'Anomalie détectée', NO_ANOMALY: 'Aucune anomalie sur les données analysées',
  INSUFFICIENT_DATA: 'Données insuffisantes ou indisponibles',
};
export interface MonitoringEquipment {
  id: number; name: string; code: string; site_id: number; site_name: string;
  sensor_count: number; analyzed_sensor_count: number; anomaly_count: number;
  action_required: boolean; analysis_state: AnalysisState;
  last_measurement_id: number | null; last_sensor_name: string | null;
  last_value: number | null; last_unit: string | null;
  last_measured_at: string | null; last_analyzed_at: string | null;
}
export interface MonitoringQuery {
  company_id: number; page: number; page_size: number;
  search?: string; site_id?: number; signal?: string;
}
export interface MonitoringPage {
  company_id: number; items: MonitoringEquipment[];
  kpis: { total: number; anomaly: number; action_required: number; insufficient_data: number };
  sites: { id: number; name: string }[];
  total: number; page: number; page_size: number; pages: number;
}
export interface MonitoringReading { id: number; timestamp: string; value: number; quality: string }
export interface MonitoringSensor {
  id: number; name: string; code: string; unit: string; status: string; readings: MonitoringReading[];
}
export interface MonitoringDetail {
  company_id: number; equipment: MonitoringEquipment; sensors: MonitoringSensor[];
  analyses: { source: 'P101' | 'R102'; id: number; sensor_id: number; measurement_id: number;
    measured_at: string; analyzed_at: string; is_alert: boolean; synthetic: boolean | null;
    explanation: string | null; statistics: Record<string, number> }[];
  recommendations: { id: number; sensor_id: number; target_measurement_id: number; recorded_at: string;
    title: string; explanation: string; status: string; synthetic: boolean; maintenance_id: number | null }[];
  interventions: { id: number; title: string; status: string; priority: string }[];
  analysis_total: number; recommendation_total: number; intervention_total: number;
  readings_per_sensor_limit: number;
}

// Optional presentation context from existing Sensors/Maintenance GETs.
// The EM-01 backend contract and its signals remain unchanged.
export interface MonitoringDetailView extends MonitoringDetail {
  sensor_types: Readonly<Record<number, string>>;
  maintenance_dates: Readonly<Record<number, string>>;
  metadata_warnings: string[];
}
export type MonitoringTab = 'overview' | 'sensors' | 'analyses' | 'recommendations' | 'interventions';
export type MonitoringAnalysis = MonitoringDetail['analyses'][number];
