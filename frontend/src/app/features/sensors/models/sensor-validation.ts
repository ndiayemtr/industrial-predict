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

export function sensorWriteConflict(code: unknown): { message: string; field?: 'code' | 'equipment_id' } | null {
  switch (code) {
    case 'SENSOR_STALE_VERSION': return { message: 'Ce capteur a été modifié depuis son chargement. Vos saisies sont conservées. Rechargez sa fiche avant de reprendre la modification.' };
    case 'SENSOR_CODE_CONFLICT': return { field: 'code', message: 'Ce code de capteur est déjà utilisé. Choisissez un autre code.' };
    case 'SENSOR_EQUIPMENT_UNAVAILABLE': return { field: 'equipment_id', message: 'L’équipement demandé est indisponible. Vérifiez le rattachement.' };
    case 'SENSOR_CONCURRENT_WRITE': return { message: 'Un conflit de modification est survenu. Actualisez la fiche avant de réessayer.' };
    case 'SENSOR_CONSTRAINT_CONFLICT': return { message: 'Les données du capteur ne respectent pas une contrainte. Vérifiez la saisie et le rattachement.' };
    default: return null;
  }
}
