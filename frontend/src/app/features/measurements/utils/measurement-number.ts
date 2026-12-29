export function isMeasurementNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

export class MeasurementNumericReadError extends TypeError {
  constructor() {
    super('Une valeur de mesure n’est pas un nombre fini. Aucun zéro ni autre résultat de remplacement n’est affiché.');
  }
}
