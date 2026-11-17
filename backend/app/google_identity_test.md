# Google identity MVP — integration only

This is an identity verification test, never a professional login. It uses the
existing `GoogleOidcClient`, transaction manager, PKCE S256 and popup HTML bridge.
It does not mount B2B routes, create local users, grant permissions or issue any
Google/application bearer. `/api/v1/auth/me` remains unchanged in the professional
application and is absent (404) in this integration application.

## Scope and prerequisites

- The default Angular build and backend entrypoints cannot enable this mode.
  Only the `google-identity-test` Angular build and the explicit backend command
  below enable it. No URL parameter, browser storage or global JS flag enables it.
- HTTPS public origin is exactly `https://localhost:4443`. The existing registered
  callback is `https://localhost:4443/auth/oidc/google/callback`.
- The existing client's email eligibility policy is preserved: explicitly approved
  non-personal domains only. Gmail/googlemail and other personal providers remain
  rejected. Workspace `hd` is not an authorization grant. This test may verify a
  signed Google identity without granting professional assurance or B2B admission.
- Use the dedicated Google Web client and consent/test-user eligibility approved
  by the operator. Client ID is public; client secret is server-only.
- PostgreSQL, Docker, B2B provisioning, schema migrations and the professional
  `auth-only` launcher are not needed and must not run for this test.

## Server-side persistence

Only `D:\IndustrialPredict-OIDC-Isolated\google-identity-test.sqlite3` is used by
the command. It must be on a local disk in the existing protected private folder.
The command verifies the owner/operator, three allowed SIDs, protected root DACL,
parent destructive rights and absence of path redirection; it changes no ACL.
Windows PowerShell 5.1 uses its own module path in the child process only.

SQLite persists transactions before redirect and commits their atomic consumption
before contacting Google. FULL synchronous DELETE journals and BEGIN IMMEDIATE
serialize consumers. State/binding are hashed; nonce/verifier/context are Fernet
encrypted, including in journals. No transaction context is stored in Angular.
The authenticated encryption key lives only in the one backend process. Restart
invalidates pending attempts: start again; never restore a consumed attempt or
retry a Google exchange automatically. Expired records are removed on new starts;
expiry is independently enforced on consumption. No session/identity is persisted.
The table is isolated by SQLite application_id; unrelated databases are rejected.

This is for one operator/process on loopback, not a production authentication
service. The Python factory accepts an explicitly supplied temporary path and mock
transport for unit tests; it is not an alternate professional runtime.

## Future operator-authorized test (not executed by this change)

1. Review and authorize execution separately. Verify branch, local changes, the
   private-folder ACL and free loopback port 8002. Preserve DEV and ACT-5.
2. Place only the dedicated Google client secret in
   `D:\IndustrialPredict-OIDC-Isolated\google-identity-test-client-secret.txt`,
   accessible only to operator, SYSTEM and Administrators. No secret in CLI,
   environment, source, browser storage or logs. The command never creates this
   secret. Do not reuse another environment's secret/profile.
3. From the repository root, future backend command:

   ```powershell
   $env:PYTHONPATH = "$PWD\backend"
   & '.\backend\.venv\Scripts\python.exe' -B -m app.google_identity_test --integration-test --client-id '<APPROVED_PUBLIC_WEB_CLIENT_ID>' --approved-domain '<APPROVED_NON_PERSONAL_DOMAIN>'
   ```

   This command creates the dedicated SQLite file and starts FastAPI on
   `127.0.0.1:8002`, one worker, no reload, no access log. It does not contact
   Google until an explicitly authorized callback. Do not run the professional
   backend at that port simultaneously.
4. Build only this Angular profile:

   ```powershell
   Set-Location frontend
   node ./node_modules/@angular/cli/bin/ng.js build --configuration google-identity-test
   ```

5. Use a future private copy of the existing HTTPS auth-only Nginx template and
   its `auth-only-upstream.inc`. Set its static root to
   `D:/projets/industrial-predict/frontend/dist/industrial-predict-ui-google-identity-test/browser`.
   Replace its five auth locations with exactly these three:

   ```nginx
   location = /auth/integration/google/readiness { include auth-only-upstream.inc; }
   location = /auth/integration/google/start { include auth-only-upstream.inc; }
   location = /auth/oidc/google/callback { include auth-only-upstream.inc; }
   ```

   Keep `/api`, other `/auth`, diagnostics and docs refused. Preserve TLS, exact
   Host `localhost:4443`, no access logs, no upstream retry, fixed forwarded proto
   and client-header allowlist. Never use `$proxy_add_x_forwarded_for`. Uvicorn
   trusts forwarded headers only from `127.0.0.1`. Use the approved HTTPS
   certificate; this change does not create it or configure/start a proxy.
   Preserve `same-origin-allow-popups` on Angular and no COOP header on the callback
   so `window.opener` survives. Do not start the old general development proxy.
6. Open `https://localhost:4443/connexion`. Expect the explicit integration label.
   Only `/auth/integration/google/readiness` is requested, never professional
   readiness, `/auth/me`, logout or a business API. Until the operator separately
   authorizes Google interaction, **stop before “Continuer avec Google”**.
7. After that authorization, click Google and complete consent. The popup returns
   only `{kind, verified: true, professionalAccess: false}`. Expect exactly:
   **Identité Google vérifiée — accès professionnel non encore autorisé**.
   No email, subject, token or session is exposed. The local message is presentation
   only; no API treats it as an authentication or authorization credential.
8. Try navigating to `/companies`, `/predictions` or another business URL. The
   existing preparation guard must return to `/connexion`. No business API call.
   Cancel/retry, foreign-origin messages, replay and expiry must never authorize.
   Stop the explicitly started processes after the test; no automated cleanup or
   deletion is supplied. A restart requires a fresh Google attempt.

## Targeted verification only

```powershell
& '.\backend\.venv\Scripts\python.exe' -B -m pytest -q -p no:cacheprovider tests/core/test_google_identity_test.py
Set-Location frontend
node ./node_modules/@angular/cli/bin/ng.js test --watch=false --include=src/app/features/auth/google-identity-test.service.spec.ts --include=src/app/features/auth/professional-connection.spec.ts
```

The backend tests use actual temporary SQLite commits and synthetic RSA-signed
JWTs, with a mock Google transport and forbidden external HTTP transport. They
exercise concurrency, restart, commit uncertainty, state/binding, replay, nonce,
signature, issuer/audience/expiry, origin and absent B2B endpoints. Angular tests
exercise the exact message/origin/source contract, mode separation, storage-free
display, timeout/cancellation and the closed navigation guard. These are not a
real Google-client or HTTPS deployment qualification.
