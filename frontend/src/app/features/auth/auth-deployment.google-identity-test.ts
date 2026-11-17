/** Integration build only: this profile never enables the professional backend. */
export const AUTH_DEPLOYMENT: unknown = Object.freeze({
  profile: 'google-identity-integration',
  origin: 'https://localhost:4443',
  callbackUrl: 'https://localhost:4443/auth/oidc/google/callback',
});
