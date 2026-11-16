import { AUTH_DEPLOYMENT } from './auth-deployment';
import { AUTH_DEPLOYMENT as ISOLATED_BUILD } from './auth-deployment.oidc-isolated';
import { isolatedAuthConfiguration } from './isolated-auth-configuration';
import { B2B_BROWSER_BRIDGE } from './professional-auth.model';

const ORIGIN = 'https://localhost:4443';
const VALID = { profile: 'oidc-isolated', origin: ORIGIN, callbackUrl: ORIGIN + '/auth/oidc/google/callback' };

describe('Explicit isolated OIDC deployment configuration', () => {
  it('has no default activation, even at the isolated origin', () => {
    expect(AUTH_DEPLOYMENT).toBeNull();
    expect(isolatedAuthConfiguration(AUTH_DEPLOYMENT, ORIGIN)).toBeNull();
  });
  it('accepts only the explicit isolated build coordinates', () => {
    const config = isolatedAuthConfiguration(ISOLATED_BUILD, ORIGIN);
    expect(config).toEqual({ origin: ORIGIN, bridgeVersion: B2B_BROWSER_BRIDGE });
    expect(Object.isFrozen(config)).toBe(true);
  });
  it.each([
    null, true, {}, { ...VALID, profile: 'auth-only' },
    { ...VALID, origin: 'http://localhost:4443' },
    { ...VALID, origin: ORIGIN + '/' },
    { ...VALID, origin: 'https://localhost:4444' },
    { ...VALID, origin: 'https://another.test' },
    { ...VALID, callbackUrl: ORIGIN + '/connexion' },
    { ...VALID, callbackUrl: ORIGIN + '/auth/oidc/google/callback?extra=1' },
    { ...VALID, callbackUrl: 'https://another.test/auth/oidc/google/callback' },
    { ...VALID, endpoint: 'http://127.0.0.1:8000' },
    { ...VALID, readinessUrl: ORIGIN + '/health' },
  ])('refuses absent, incoherent or extended configuration %#', value => {
    expect(isolatedAuthConfiguration(value, ORIGIN)).toBeNull();
  });
  it.each([null, 'http://localhost:4443', 'https://127.0.0.1:4443', 'https://localhost:4201'])('refuses another browser origin %s', origin => {
    expect(isolatedAuthConfiguration(VALID, origin)).toBeNull();
  });
});
