import { InjectionToken } from '@angular/core';
import { AUTH_DEPLOYMENT } from './auth-deployment';
import type { ProfessionalAuthConfiguration } from './fastapi-professional-auth.service';
import { authExactKeys, authJsonRecord, B2B_BROWSER_BRIDGE, GOOGLE_OIDC_CALLBACK_PATH } from './professional-auth.model';

export const ISOLATED_AUTH_DEPLOYMENT = new InjectionToken<unknown>('Explicit isolated OIDC build', {
  providedIn: 'root', factory: () => AUTH_DEPLOYMENT,
});

/** Closed on any mismatch; endpoint overrides and arbitrary origins are forbidden. */
export function isolatedAuthConfiguration(value: unknown, browserOrigin: string | null): Readonly<ProfessionalAuthConfiguration> | null {
  if (!authJsonRecord(value) || !authExactKeys(value, ['profile', 'origin', 'callbackUrl'])
    || !['oidc-isolated', 'b2b-dashboard', 'local-auth'].includes(value['profile'] as string) || typeof value['origin'] !== 'string'
    || value['origin'] !== (value['profile'] === 'local-auth' ? 'https://127.0.0.1:4443' : 'https://localhost:4443')
    || browserOrigin !== value['origin'] || value['callbackUrl'] !== value['origin'] + GOOGLE_OIDC_CALLBACK_PATH) return null;
  return Object.freeze({ origin: value['origin'], bridgeVersion: B2B_BROWSER_BRIDGE });
}

export function dashboardDeployment(value: unknown, origin: string | null): boolean {
  return authJsonRecord(value) && ['b2b-dashboard', 'local-auth'].includes(value['profile'] as string)
    && isolatedAuthConfiguration(value, origin) !== null;
}

export function localAuthDeployment(value: unknown, origin: string | null): boolean {
  return authJsonRecord(value) && value['profile'] === 'local-auth'
    && isolatedAuthConfiguration(value, origin) !== null;
}
