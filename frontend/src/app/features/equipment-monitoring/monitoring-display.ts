import { formatMeasurementValue, measurementQualityLabels } from '../measurements/utils/measurement-display';
import { MonitoringAnalysis, MonitoringDetail, MonitoringReading, MonitoringSensor } from './monitoring.model';

const qualityLabels: Readonly<Partial<Record<string, string>>> = measurementQualityLabels();
// Same business vocabulary as Sensor detail and Maintenance list/detail.
const sensorStatuses: Readonly<Record<string, string>> = { active: 'Actif', inactive: 'Inactif' };
const workStatuses: Readonly<Record<string, string>> = {
  planned: 'Planifiée', in_progress: 'En cours', completed: 'Terminée', cancelled: 'Annulée',
};
const workPriorities: Readonly<Record<string, string>> = { low: 'Basse', medium: 'Moyenne', high: 'Haute', critical: 'Critique' };
const trackingStatuses: Readonly<Record<string, string>> = {
  PENDING: 'À traiter', UNDER_REVIEW: 'En cours d’analyse', ACTION_REQUIRED: 'Action requise', REJECTED: 'Rejetée',
};
export const sensorStatus = (value: string) => sensorStatuses[value] ?? 'Statut non reconnu';
export const measurementQuality = (value: string) => qualityLabels[value] ?? 'Qualité non renseignée';
export const maintenanceStatus = (value: string) => workStatuses[value] ?? 'Statut non reconnu';
export const maintenancePriority = (value: string) => workPriorities[value] ?? 'Non déterminée';
export const recommendationStatus = (value: string) => trackingStatuses[value] ?? 'Statut non reconnu';
export const displayValue = (value: number | null | undefined) => value == null || !Number.isFinite(value) ? 'Non disponible' : formatMeasurementValue(value);

export function observedReading(data: MonitoringDetail, sensorId: number, measurementId: number): MonitoringReading | undefined {
  return data.sensors.find(s => s.id === sensorId)?.readings.find(r => r.id === measurementId);
}
export function sensorName(data: MonitoringDetail, id: number): string {
  return data.sensors.find(s => s.id === id)?.name || `Capteur nº${id}`;
}
export function readingRange(sensor: MonitoringSensor) {
  const values = sensor.readings.map(r => r.value).filter(Number.isFinite);
  return values.length ? { min: Math.min(...values), max: Math.max(...values) } : null;
}
export interface AnalysisObservation {
  key: string; sensor_id: number; measurement_id: number; measured_at: string;
  witnesses: MonitoringAnalysis[];
}
export function groupAnalysisObservations(analyses: readonly MonitoringAnalysis[]): AnalysisObservation[] {
  const groups = new Map<string, AnalysisObservation>();
  for (const analysis of analyses) {
    // A global measurement id plus sensor and original timestamp identifies the
    // stored observation. Keep disagreeing timestamps separate, never merge facts.
    const key = `${analysis.sensor_id}/${analysis.measurement_id}/${analysis.measured_at}`;
    let group = groups.get(key);
    if (!group) {
      group = { key, sensor_id: analysis.sensor_id, measurement_id: analysis.measurement_id,
        measured_at: analysis.measured_at, witnesses: [] };
      groups.set(key, group);
    }
    group.witnesses.push(analysis);
  }
  return [...groups.values()];
}
export const statisticalFacts = [
  { key: 'mean', label: 'Moyenne de référence' }, { key: 'sample_std', label: 'Écart-type' },
  { key: 'absolute_deviation', label: 'Écart absolu' }, { key: 'z_score', label: 'Z-score' },
  { key: 'threshold', label: 'Seuil statistique utilisé' },
] as const;
