/** Current authorized display data, never an historical identity snapshot. */
export function validIdentityLabel(value: unknown): value is string {
  return typeof value === 'string' && !!value.trim() && value === value.trim()
    && Array.from(value).length <= 254 && !/[\x00-\x1f\x7f]/.test(value);
}
export function displayUserIdentity(id: number | null | undefined, label?: string | null): string {
  return typeof label === 'string' && label.trim() ? label.trim()
    : id == null ? 'Identité indisponible' : `Utilisateur nº${id}`;
}
/** Accept exactly the legacy keys or the same keys plus one validated display field. */
export function identityKeys(value: Record<string, unknown>, fields: string[], field = 'displayName'): boolean {
  const expected = Object.hasOwn(value, field) ? [...fields, field] : fields;
  return Object.keys(value).length === expected.length && expected.every(key => Object.hasOwn(value, key))
    && (!Object.hasOwn(value, field) || value[field] === null || validIdentityLabel(value[field]));
}
