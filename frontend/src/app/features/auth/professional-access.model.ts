import { authExactKeys, authJsonRecord } from './professional-auth.model';

export const PERSISTED_ROLE_LABELS = {
  reader: 'Lecteur', technician: 'Technicien', company_admin: 'Administrateur d’entreprise',
} as const;

export const ACCESS_PERMISSION_LABELS = {
  'assets:read': 'Consulter le parc industriel',
  'companies:read': 'Consulter les entreprises',
  'companies:update': 'Modifier les informations de l’entreprise',
  'companies:create': 'Créer des entreprises',
  'measurements:read': 'Consulter les mesures',
  'predictions:read': 'Consulter les prédictions',
  'predictions:analyze': 'Lancer une analyse prédictive',
  'maintenance:write': 'Gérer les interventions de maintenance',
  'maintenance:assign': 'Affecter le responsable des interventions',
  'memberships:manage': 'Gérer les appartenances à l’entreprise',
  'permissions:manage': 'Administrer les permissions professionnelles',
} as const;

export interface ProfessionalAccess {
  readonly userId: number;
  readonly companyId: number;
  readonly role: string;
  readonly permissions: readonly string[];
  readonly scope: { readonly companyId: number; readonly siteIds: null };
}

function accessIdentifier(value: unknown): value is string {
  return typeof value === 'string' && value.length > 0 && value.length <= 200
    && value.trim() === value && !/[\u0000-\u001f\u007f]/.test(value);
}

export function parseProfessionalAccess(value: unknown, userId: number, companyId: number): ProfessionalAccess {
  if (!authJsonRecord(value) || !authExactKeys(value, ['userId', 'companyId', 'role', 'permissions', 'scope'])
    || value['userId'] !== userId || value['companyId'] !== companyId
    || !accessIdentifier(value['role'])
    || !Array.isArray(value['permissions']) || new Set(value['permissions']).size !== value['permissions'].length
    || value['permissions'].some(p => !accessIdentifier(p))
    || !authJsonRecord(value['scope']) || !authExactKeys(value['scope'], ['companyId', 'siteIds'])
    || value['scope']['companyId'] !== companyId || value['scope']['siteIds'] !== null) {
    throw new TypeError('Invalid professional access response');
  }
  return Object.freeze({ userId, companyId, role: value['role'] as ProfessionalAccess['role'],
    permissions: Object.freeze([...value['permissions']] as string[]),
    scope: Object.freeze({ companyId, siteIds: null }) });
}
