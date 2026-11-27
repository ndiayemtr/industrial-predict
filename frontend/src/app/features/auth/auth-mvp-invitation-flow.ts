import { HttpErrorResponse, HttpHeaders, HttpResponse } from '@angular/common/http';
import { computed, DestroyRef, effect, inject, Injectable, signal } from '@angular/core';
import { catchError, defer, finalize, map, Observable, Subscription, switchMap, throwError, timeout } from 'rxjs';
import { FastApiProfessionalAuthBackend, PROFESSIONAL_AUTH_CONFIGURATION, PROFESSIONAL_AUTH_HTTP } from './fastapi-professional-auth.service';
import { authExactKeys, authJsonRecord, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';
import type { InvitationIdentityFlow } from './pages/invitation-acceptance/invitation-acceptance.component';

@Injectable({ providedIn: 'root' })
export class AuthMvpInvitationFlow implements InvitationIdentityFlow {
  private readonly backend = inject(FastApiProfessionalAuthBackend);
  private readonly http = inject(PROFESSIONAL_AUTH_HTTP);
  private readonly config = inject(PROFESSIONAL_AUTH_CONFIGURATION);
  private readonly browser = inject(PROFESSIONAL_AUTH_WINDOW);
  private readonly available = signal(false);
  readonly ready = computed(() => this.backend.localReady() && this.available());
  private readonly registration = signal(false);
  readonly registrationReady = computed(() => this.ready() && this.registration());
  private checked = false;
  private probe: Subscription | null = null;
  constructor() {
    effect(() => {
      if (!this.backend.localReady() || this.checked || !this.origin()) return;
      this.checked = true;
      const url = this.origin() + '/api/v1/auth/invitations/readiness';
      this.probe = this.http.get<unknown>(url, this.options()).pipe(timeout(8000), map(response => {
        const value = this.body(response, url);
        if (!authJsonRecord(value) || !(authExactKeys(value, ['identityAvailable'])
          || authExactKeys(value, ['identityAvailable', 'registrationAvailable']))) return false;
        this.registration.set(value['registrationAvailable'] === true);
        return value['identityAvailable'] === true;
      })).subscribe({ next: available => this.available.set(available), error: () => this.available.set(false) });
    });
    inject(DestroyRef).onDestroy(() => this.probe?.unsubscribe());
  }
  private origin(): string | null {
    const origin = this.config?.origin;
    return origin && origin === this.browser?.location.origin && origin.startsWith('https://') ? origin : null;
  }
  private options(authorization?: string) {
    let headers = new HttpHeaders({ Accept: 'application/json' });
    if (authorization) headers = headers.set('Authorization', authorization);
    return { headers, observe: 'response' as const, credentials: 'omit' as const, mode: 'same-origin' as const,
      redirect: 'error' as const, cache: 'no-store' as const, referrer: (this.origin() ?? '') + '/',
      referrerPolicy: 'same-origin' as const, transferCache: false };
  }
  private body(response: HttpResponse<unknown>, url: string): unknown {
    if (response.status !== 200 || response.redirected || (response.url !== null && response.url !== url)
      || !response.headers.get('Cache-Control')?.split(',').some(v => v.trim().toLowerCase() === 'no-store')
      || response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') throw new TypeError();
    return response.body;
  }
  register(input: { email: string; password: string; invitationId: string; companyId: number; token: string }):
      Observable<{ registrationProcessed: true }> {
    return defer(() => {
      if (!this.registrationReady() || !this.origin()) return throwError(() => new HttpErrorResponse({ status: 503 }));
      const url = this.origin() + '/api/v1/auth/invitations/register';
      return this.http.post<unknown>(url, input, this.options()).pipe(timeout(8000), map(response => {
        const value = this.body(response, url);
        if (!authJsonRecord(value) || !authExactKeys(value, ['registrationProcessed']) || value['registrationProcessed'] !== true) throw new TypeError();
        return { registrationProcessed: true as const };
      }), catchError(error => throwError(() => new HttpErrorResponse({ status:
        error instanceof HttpErrorResponse && [401, 403, 429].includes(error.status) ? error.status : 503 }))));
    });
  }
  accept(input: { email: string; password: string; invitationId: string; companyId: number; token: string }):
      Observable<{ companyId: number; accepted: true }> {
    return defer(() => {
      if (!this.ready() || !this.origin()) return throwError(() => new HttpErrorResponse({ status: 503 }));
      let proof: string | null = null;
      let confirmed = false;
      const identity = this.origin() + '/api/v1/auth/invitations/identity';
      const accepting = this.origin() + '/api/v1/auth/invitations/accept';
      return this.http.post<unknown>(identity, input, this.options()).pipe(timeout(8000), map(response => {
        const value = this.body(response, identity);
        if (!authJsonRecord(value) || !authExactKeys(value, ['proof', 'expiresAt'])
          || typeof value['proof'] !== 'string' || !/^ia1\.[A-Za-z0-9_-]{43}$/.test(value['proof'])
          || typeof value['expiresAt'] !== 'string' || !(Date.parse(value['expiresAt']) > Date.now())
          || Date.parse(value['expiresAt']) > Date.now() + 330000) throw new TypeError();
        proof = value['proof']; return proof;
      }), switchMap(secret => this.http.post<unknown>(accepting, {
        invitationId: input.invitationId, companyId: input.companyId, token: input.token,
      }, this.options('Invitation ' + secret)).pipe(timeout(8000))), map(response => {
        const value = this.body(response, accepting);
        if (!authJsonRecord(value) || !authExactKeys(value, ['companyId', 'accepted'])
          || value['companyId'] !== input.companyId || value['accepted'] !== true) throw new TypeError();
        confirmed = true; return { companyId: input.companyId, accepted: true as const };
      }), catchError(error => {
        const status = error instanceof HttpErrorResponse && [401, 403, 429].includes(error.status) ? error.status : 503;
        return throwError(() => new HttpErrorResponse({ status, statusText: 'INVITATION_IDENTITY_REFUSED' }));
      }), finalize(() => {
        if (proof && !confirmed) this.http.delete(identity, this.options('Invitation ' + proof)).pipe(timeout(8000))
          .subscribe({ error: () => undefined });
        proof = null;
      }));
    });
  }
}
