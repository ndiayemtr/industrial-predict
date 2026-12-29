import { MeasurementQuality } from '../models/measurement.model';
import { isMeasurementNumber } from './measurement-number';

export function measurementQualityLabels(): Readonly<Record<MeasurementQuality, string>> {
  return { good: 'Bonne', suspect: 'Suspecte', bad: 'Mauvaise', missing: 'Manquante', estimated: 'Estimée' };
}

export function formatMeasurementValue(value: number): string {
  if (!isMeasurementNumber(value)) return 'Valeur numérique invalide';
  return (Object.is(value, -0) ? '-0' : String(value)).replace('.', ',');
}
