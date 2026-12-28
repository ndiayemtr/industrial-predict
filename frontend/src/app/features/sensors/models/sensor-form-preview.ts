import type { ProfessionalAuthService } from '../../auth/professional-auth.service';

// Reading the real references requires both permissions. This grants no write.
export function canPreviewSensorForm(auth: ProfessionalAuthService): boolean {
  const company = auth.activeCompany();
  return auth.localEnabled() && auth.backendReady() && auth.authenticated()
    && !!company && (['companies:read', 'assets:read'] as const).every(permission => company.permissions.includes(permission));
}
