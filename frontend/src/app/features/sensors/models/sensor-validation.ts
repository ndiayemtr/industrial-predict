const SENSOR_TEXT_FIELDS = [
  { key: 'name', label: 'Nom', limit: 150 },
  { key: 'code', label: 'Code métier', limit: 100 },
  { key: 'sensor_type', label: 'Type de capteur', limit: 100 },
  { key: 'unit', label: 'Unité', limit: 30 }
] as const;

// Translate known validation codes only; never display raw server messages/input.
export function sensorValidationMessage(field: string, type: unknown): string {
  const text = SENSOR_TEXT_FIELDS.find(item => item.key === field);
  if (type === 'sensor_null_not_allowed') return 'Ce champ ne peut pas être nul. Renseignez une valeur ou conservez la valeur initiale.';
  if (type === 'missing' || type === 'sensor_blank' || type === 'string_too_short')
    return 'Ce champ est obligatoire et ne doit pas être blanc.';
  if (type === 'string_too_long' && text) return `${text.limit} caractères Unicode maximum.`;
  if (type === 'string_type') return 'Saisissez une valeur textuelle non nulle.';
  if (type === 'enum' && field === 'status') return 'Sélectionnez un statut proposé : Actif ou Inactif.';
  if (type === 'int_type' && field === 'equipment_id') return 'Sélectionnez un équipement disponible et vérifié.';
  return 'Cette valeur n’est pas acceptée par le serveur.';
}
