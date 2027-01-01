// Display-only vocabulary and bounded error projection. Never reflect server input values.
export const ingestionMessages: Readonly<Record<string, string>> = {
  INGESTION_CONTRACT_INVALID: 'Le lot API ne respecte pas le contrat : vérifiez les champs requis, leurs types et le format de chaque mesure.',
  INGESTION_JSON_REQUIRED: 'Le canal API exige un document JSON sans encodage de transport supplémentaire.',
  INGESTION_BODY_LIMIT: 'La demande API dépasse la taille maximale autorisée.',
  INGESTION_BODY_TIMEOUT: 'La transmission du lot API a dépassé le délai autorisé.',
  INGESTION_CONFLICT: 'Une admission concurrente a provoqué un conflit. Consultez les reçus avant de réessayer.',
  INGESTION_STORAGE_UNAVAILABLE: 'Le stockage est indisponible. Le résultat d’admission reste à vérifier dans les reçus.',
  INGESTION_UNAVAILABLE: 'Le service d’acquisition est indisponible. Consultez les reçus avant toute nouvelle tentative.',
  INGESTION_RUNTIME_UNAVAILABLE: 'Le service d’acquisition n’est pas actif dans ce contexte.',
  INGESTION_MACHINE_CHANNEL_REQUIRED: 'Le canal API exige une identité technique et un transport HTTPS dédié.',
  INGESTION_POSTGRES_REQUIRED: 'Le stockage d’acquisition requis est indisponible.',
  INGESTION_UNSAFE_SQL_LOGGING: 'Le traitement est bloqué par un contrôle de protection des données.',
  CSV_FILENAME_OR_FORMAT: 'Le nom doit désigner un fichier CSV, sans chemin ni archive.',
  CSV_ENCODING_INVALID: 'Le fichier n’a pas pu être transmis correctement. Sélectionnez-le à nouveau.',
  CSV_UTF8_REQUIRED: 'Enregistrez le fichier au format texte UTF-8.',
  CSV_TEXT_REQUIRED: 'Le fichier doit contenir du texte CSV, sans contenu binaire.',
  CSV_HEADERS_INVALID: 'Les colonnes sont absentes, répétées ou incompatibles avec le profil choisi. Les colonnes sensor_ref, observed_at, value, unit et quality sont obligatoires.',
  CSV_STRUCTURE_INVALID: 'La structure CSV est invalide. Vérifiez les séparateurs et les guillemets.',
  CSV_STRUCTURE_OR_FIELD_LIMIT: 'Le nombre de colonnes est incorrect ou un champ est trop long.',
  CSV_NUMBER_FORMAT: 'Une valeur numérique est obligatoire : une cellule vide ou null ne signifie pas zéro. Utilisez le séparateur décimal du profil choisi. NaN, Infinity, -Infinity et les booléens sont interdits.',
  CSV_CANONICAL_INVALID: 'La donnée ne respecte pas le format attendu pour ce champ. Vérifiez la date avec fuseau, le nombre, l’unité ou la qualité.',
  CSV_RESERVED_EVENT_NAMESPACE: 'Cet identifiant utilise un préfixe réservé. Choisissez un autre identifiant ou laissez la cellule vide.',
  CSV_EMPTY: 'Le fichier ne contient aucune ligne de mesure.',
  CSV_SOURCE_BYTE_LIMIT: 'La taille du fichier dépasse la limite de la source.',
  CSV_SOURCE_ROW_LIMIT: 'Le nombre de lignes dépasse la limite de la source.',
  CSV_ENVELOPE_LIMIT: 'Le fichier transmis dépasse la taille maximale autorisée.',
  CSV_PARSE_TIMEOUT: 'L’analyse a dépassé le délai autorisé. Réduisez la taille du fichier.',
  CSV_UPLOAD_TIMEOUT: 'La transmission du fichier a dépassé le délai autorisé. Réessayez.',
  CSV_JSON_ENVELOPE_REQUIRED: 'Le format de transmission est refusé. Sélectionnez de nouveau un fichier CSV.',
  CSV_ENVELOPE_INVALID: 'La demande d’import est invalide. Vérifiez la source, le profil et le fichier.',
  CSV_PREVIEW_REQUIRED: 'Analysez le fichier et confirmez explicitement l’aperçu avant l’importation.',
  CSV_PREVIEW_EXPIRED_OR_CHANGED: 'L’aperçu a expiré ou son contexte a changé. Analysez de nouveau le fichier.',
  CSV_VALIDATION_FAILED: 'Des données sont non conformes. Corrigez le fichier et relancez l’analyse.',
  CSV_STORAGE_REJECTED: 'L’admission n’a pas pu être confirmée. Consultez l’historique puis réanalysez.',
  INGESTION_EVENT_CONFLICT: 'Un identifiant d’événement correspond à des données différentes. Aucun remplacement n’est autorisé.',
  INGESTION_SENSOR_INSTANT_CONFLICT: 'Une mesure différente existe déjà pour ce capteur et cet instant. L’historique ne peut pas être écrasé.',
  INGESTION_BATCH_KEY_CONFLICT: 'La référence de lot correspond à un contenu différent. Conservez le fichier initial pour un rejeu.',
  INGESTION_TIMESTAMP_WINDOW: 'La date d’observation est hors de la période autorisée par la source.',
  INGESTION_UNIT_MISMATCH: 'L’unité ne correspond pas au mapping autorisé. Aucune conversion automatique n’est réalisée.',
  INGESTION_SENSOR_NOT_AUTHORIZED: 'La référence de capteur n’est pas autorisée dans le contexte sélectionné.',
  INGESTION_SENSOR_SCOPE_OR_UNIT: 'Le mapping n’est pas disponible pour cette opération. Vérifiez vos droits et la configuration autorisée.',
  INGESTION_SOURCE_REVOKED: 'Cette source est révoquée. Sélectionnez une source active ou créez-en une.',
  INGESTION_SOURCE_UNAVAILABLE: 'La source n’est pas disponible dans votre contexte autorisé.',
  INGESTION_BATCH_UNAVAILABLE: 'Le reçu n’est pas disponible dans votre contexte autorisé.',
  INGESTION_RESOURCE_UNAVAILABLE: 'La ressource n’est pas disponible dans votre contexte autorisé.',
  INGESTION_AUTHORIZATION_CHANGED: 'Les autorisations ou la source ont changé. Actualisez et réanalysez le fichier.',
  INGESTION_PERMISSION_REQUIRED: 'Vos autorisations ne permettent pas cette opération.',
  INGESTION_UNAUTHENTICATED: 'Votre session a expiré. Reconnectez-vous.',
  INGESTION_RATE_LIMIT: 'La fréquence maximale d’admission est atteinte. Réessayez plus tard.',
  INGESTION_SOURCE_LIMIT: 'Le lot dépasse les limites configurées pour la source.',
  INGESTION_DEADLINE: 'Le traitement a dépassé le délai autorisé. Consultez l’historique avant de réessayer.',
  INGESTION_SOURCE_INTEGRITY: 'La configuration de la source n’a pas pu être validée. Contactez votre administrateur.',
  INGESTION_SOURCE_VERSION_CONFLICT: 'La source a changé. Actualisez avant de recommencer.',
  INGESTION_CSV_SOURCE_NO_CREDENTIAL: 'Cette source est réservée au CSV : aucun jeton API ne peut être généré.',
};
export const ingestionFields: Readonly<Record<string, string>> = {
  row: 'Ligne', batch: 'Lot', sensor_ref: 'Référence du capteur', sensor_id: 'Capteur',
  event_id: 'Identifiant de l’événement', observed_at: 'Date d’observation',
  value: 'Valeur', unit: 'Unité', quality: 'Qualité', filename: 'Fichier',
  profile: 'Profil CSV', source_id: 'Source d’ingestion', batch_key: 'Référence du lot',
  content_base64: 'Contenu du fichier', confirmation: 'Confirmation', confirmed: 'Accord d’importation',
  schema_version: 'Version du format', events: 'Mesures',
};
export const knownIngestionCode = (value: unknown): value is string =>
  typeof value === 'string' && Object.hasOwn(ingestionMessages, value);
const requiredCsvColumns = ['sensor_ref', 'observed_at', 'value', 'unit', 'quality'] as const;
function missingCsvColumns(value: unknown): string[] | undefined {
  if (!Array.isArray(value) || !value.length || value.length > requiredCsvColumns.length
    || new Set(value).size !== value.length
    || !value.every(v => typeof v === 'string' && requiredCsvColumns.some(name => name === v))) return undefined;
  return requiredCsvColumns.filter(name => value.includes(name));
}
export const diagnosticMessage = (code: string, field?: string, missingColumns?: unknown): string => {
  const missing = code === 'CSV_HEADERS_INVALID' ? missingCsvColumns(missingColumns) : undefined;
  if (missing) return missing.length === 1
    ? `La colonne obligatoire “${missing[0]}” est manquante dans le fichier CSV.`
    : `Les colonnes obligatoires ${missing.map(name => `“${name}”`).join(', ')} sont manquantes dans le fichier CSV.`;
  return field === 'quality' && code === 'CSV_CANONICAL_INVALID'
    ? 'La qualité est obligatoire : good, suspect, bad, missing ou estimated. La qualité missing ne permet pas d’omettre la valeur numérique ; zéro reste une valeur valide.'
    : field === 'value' && code === 'CSV_CANONICAL_INVALID'
    ? 'Valeur numérique invalide : utilisez un nombre fini représentable en double précision, sans booléen ni perte de précision entière.'
    : ingestionMessages[code] ?? 'La donnée ou l’opération est non conforme. Vérifiez le fichier et le contexte autorisé.';
};
export const diagnosticField = (field: string) => ingestionFields[field] ?? 'Donnée';
export const conflictCode = (code: string) =>
  ['INGESTION_EVENT_CONFLICT', 'INGESTION_SENSOR_INSTANT_CONFLICT', 'INGESTION_BATCH_KEY_CONFLICT'].includes(code);

export function safeIngestionDetail(status: number, body: unknown): Record<string, unknown> | undefined {
  // Refusals never echo tenant/sensor existence, names, submitted values or arbitrary messages.
  if (!body || typeof body !== 'object') return undefined;
  const detail = (body as any).detail;
  if (!detail || typeof detail !== 'object') return undefined;
  const safe: Record<string, unknown> = {};
  if (knownIngestionCode(detail.code)) safe['code'] = detail.code;
  if (status === 422 && detail.code === 'CSV_HEADERS_INVALID') {
    const missing = missingCsvColumns(detail.missing_columns);
    if (missing) safe['missing_columns'] = missing;
  }
  if (typeof detail.correlation_id === 'string' &&
      /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(detail.correlation_id))
    safe['correlation_id'] = detail.correlation_id;
  if (![401, 403, 404].includes(status) && Array.isArray(detail.errors)) {
    safe['errors'] = detail.errors.slice(0, 20).filter((e: any) =>
      e && (e.row === null || Number.isSafeInteger(e.row) && e.row >= 2 && e.row <= 1001) &&
      Object.hasOwn(ingestionFields, e.field) && knownIngestionCode(e.code))
      .map((e: any) => ({ row: e.row, field: e.field, code: e.code }));
  }
  return Object.keys(safe).length ? safe : undefined;
}


const refusalReasons: Readonly<Record<string,string>> = {
  CSV_HEADERS_INVALID: 'Colonnes CSV non conformes', CSV_FILENAME_OR_FORMAT: 'Nom ou format de fichier invalide',
  CSV_ENCODING_INVALID: 'Transmission du fichier invalide', CSV_UTF8_REQUIRED: 'Encodage UTF-8 requis',
  CSV_TEXT_REQUIRED: 'Fichier texte requis', CSV_STRUCTURE_INVALID: 'Structure CSV invalide',
  CSV_STRUCTURE_OR_FIELD_LIMIT: 'Structure ou taille de champ invalide', CSV_NUMBER_FORMAT: 'Format numérique invalide',
  CSV_CANONICAL_INVALID: 'Donnée CSV non conforme', CSV_RESERVED_EVENT_NAMESPACE: 'Identifiant réservé',
  CSV_EMPTY: 'Fichier sans mesure', CSV_SOURCE_BYTE_LIMIT: 'Fichier trop volumineux',
  CSV_SOURCE_ROW_LIMIT: 'Trop de lignes', CSV_ENVELOPE_LIMIT: 'Transmission trop volumineuse',
  CSV_PARSE_TIMEOUT: 'Délai d’analyse dépassé', CSV_UPLOAD_TIMEOUT: 'Délai de transmission dépassé',
  CSV_JSON_ENVELOPE_REQUIRED: 'Format de transmission refusé', CSV_ENVELOPE_INVALID: 'Demande CSV invalide',
  CSV_PREVIEW_REQUIRED: 'Aperçu préalable requis', CSV_PREVIEW_EXPIRED_OR_CHANGED: 'Aperçu expiré ou modifié',
  CSV_VALIDATION_FAILED: 'Données non conformes', CSV_STORAGE_REJECTED: 'Admission non confirmée',
  INGESTION_CONTRACT_INVALID: 'Contrat API non conforme', INGESTION_JSON_REQUIRED: 'Format JSON requis',
  INGESTION_BODY_LIMIT: 'Lot trop volumineux', INGESTION_BODY_TIMEOUT: 'Délai de transmission dépassé',
  INGESTION_CONFLICT: 'Conflit d’admission', INGESTION_STORAGE_UNAVAILABLE: 'Stockage indisponible',
  INGESTION_UNAVAILABLE: 'Service indisponible', INGESTION_RUNTIME_UNAVAILABLE: 'Acquisition indisponible',
  INGESTION_MACHINE_CHANNEL_REQUIRED: 'Canal API technique requis', INGESTION_POSTGRES_REQUIRED: 'Stockage indisponible',
  INGESTION_UNSAFE_SQL_LOGGING: 'Contrôle de protection des données', INGESTION_EVENT_CONFLICT: 'Conflit d’événement',
  INGESTION_SENSOR_INSTANT_CONFLICT: 'Conflit de mesure existante', INGESTION_BATCH_KEY_CONFLICT: 'Conflit de référence de lot',
  INGESTION_TIMESTAMP_WINDOW: 'Date hors période autorisée', INGESTION_UNIT_MISMATCH: 'Unité incompatible',
  INGESTION_SENSOR_NOT_AUTHORIZED: 'Capteur non autorisé', INGESTION_SENSOR_SCOPE_OR_UNIT: 'Mapping indisponible',
  INGESTION_SOURCE_REVOKED: 'Source révoquée', INGESTION_SOURCE_UNAVAILABLE: 'Source indisponible',
  INGESTION_BATCH_UNAVAILABLE: 'Reçu indisponible', INGESTION_RESOURCE_UNAVAILABLE: 'Ressource indisponible',
  INGESTION_AUTHORIZATION_CHANGED: 'Autorisations modifiées', INGESTION_PERMISSION_REQUIRED: 'Autorisation requise',
  INGESTION_UNAUTHENTICATED: 'Identité non authentifiée', INGESTION_RATE_LIMIT: 'Fréquence maximale atteinte',
  INGESTION_SOURCE_LIMIT: 'Limite de source dépassée', INGESTION_DEADLINE: 'Délai de traitement dépassé',
  INGESTION_SOURCE_INTEGRITY: 'Configuration de source invalide', INGESTION_SOURCE_VERSION_CONFLICT: 'Version de source modifiée',
  INGESTION_CSV_SOURCE_NO_CREDENTIAL: 'Source réservée au CSV',
};
export function refusalReason(code:string, columns?:unknown):string {
  if (code === 'CSV_HEADERS_INVALID' && missingCsvColumns(columns)) return 'Colonnes obligatoires manquantes';
  return refusalReasons[code] ?? 'Acquisition refusée';
}
export function refusalDiagnosticMessage(code:string, field?:string, columns?:unknown):string {
  const missing = code === 'CSV_HEADERS_INVALID' ? missingCsvColumns(columns) : undefined;
  if (missing) {
    const names = missing.map(name => `${diagnosticField(name)} (${name})`).join(', ');
    return missing.length === 1 ? `La colonne obligatoire ${names} est manquante dans le fichier CSV.`
      : `Les colonnes obligatoires ${names} sont manquantes dans le fichier CSV.`;
  }
  return diagnosticMessage(code,field,columns);
}
