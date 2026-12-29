export function isMeasurementNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

export class MeasurementNumericReadError extends TypeError {
  constructor(state: 'null' | 'missing' | 'invalid' = 'invalid') {
    super((state === 'null' ? 'La valeur de mesure est nulle : un nombre fini est requis.'
      : state === 'missing' ? 'La valeur de mesure est absente : un nombre fini est requis.'
      : 'Une valeur de mesure n’est pas un nombre fini.')
      + ' Aucun zéro ni autre résultat de remplacement n’est affiché.');
  }
}

export function requireMeasurementNumber(value: unknown): asserts value is number {
  if (!isMeasurementNumber(value)) {
    throw new MeasurementNumericReadError(value === null ? 'null' : value === undefined ? 'missing' : 'invalid');
  }
}
