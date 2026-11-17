import { HttpClient } from '@angular/common/http';
import { computed, inject, Injectable, signal } from '@angular/core';
import { take, timeout } from 'rxjs';
import { ISOLATED_AUTH_DEPLOYMENT } from './isolated-auth-configuration';
import { authExactKeys, authJsonRecord, PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';

export const IDENTITY_TEST_BRIDGE = 'industrial-predict:google-identity-test:v1';
export const IDENTITY_TEST_ORIGIN = 'https://localhost:4443';
export const IDENTITY_TEST_START = '/auth/integration/google/start';
export const IDENTITY_TEST_READINESS = '/auth/integration/google/readiness';
type State = 'disabled' | 'checking' | 'ready' | 'connecting' | 'verified' | 'denied' | 'unavailable' | 'cancelled';

@Injectable({ providedIn: 'root' })
export class GoogleIdentityTestService {
  private readonly deployment = inject(ISOLATED_AUTH_DEPLOYMENT);
  private readonly browser = inject(PROFESSIONAL_AUTH_WINDOW);
  private readonly http = inject(HttpClient);
  private readonly current = signal<State>('disabled');
  private popup: Window | null = null;
  private listener: ((event: MessageEvent<unknown>) => void) | null = null;
  private deadline: number | null = null;
  private poll: number | null = null;
  readonly enabled = computed(() => authJsonRecord(this.deployment)
    && authExactKeys(this.deployment, ['profile', 'origin', 'callbackUrl'])
    && this.deployment['profile'] === 'google-identity-integration'
    && this.deployment['origin'] === IDENTITY_TEST_ORIGIN
    && this.deployment['callbackUrl'] === IDENTITY_TEST_ORIGIN + '/auth/oidc/google/callback'
    && this.browser?.location.origin === IDENTITY_TEST_ORIGIN);
  readonly state = this.current.asReadonly();
  readonly canStart = computed(() => this.enabled() && ['ready', 'denied', 'cancelled', 'verified'].includes(this.state()));
  readonly message = computed(() => {
    switch (this.state()) {
      case 'verified': return 'Identité Google vérifiée — accès professionnel non encore autorisé';
      case 'connecting': return 'Terminez la vérification Google dans la fenêtre ouverte.';
      case 'ready': return 'Vérifiez votre identité Google. Aucun accès professionnel ne sera accordé.';
      case 'denied': return 'La vérification Google a été refusée. Aucun accès professionnel accordé.';
      case 'cancelled': return 'Vérification annulée.';
      default: return 'Le test de vérification Google est indisponible.';
    }
  });

  initialize(): void {
    if (!this.enabled() || this.state() !== 'disabled') return;
    this.current.set('checking');
    this.http.get<unknown>(IDENTITY_TEST_ORIGIN + IDENTITY_TEST_READINESS, { observe: 'response' })
      .pipe(take(1), timeout(10_000)).subscribe({
        next: response => {
          const data = response.body;
          this.current.set(response.headers.get('Cache-Control') === 'no-store'
            && authJsonRecord(data) && authExactKeys(data, ['profile', 'bridgeVersion'])
            && data['profile'] === 'google-identity-integration' && data['bridgeVersion'] === IDENTITY_TEST_BRIDGE
            ? 'ready' : 'unavailable');
        },
        error: () => this.current.set('unavailable'),
      });
  }

  login(): void {
    if (!this.canStart() || !this.browser) return;
    this.close();
    this.current.set('connecting');
    this.listener = event => this.receive(event);
    this.browser.addEventListener('message', this.listener);
    try {
      // A fresh browsing context per attempt prevents a late previous popup
      // from being accepted as the current sender. No transaction is in JS.
      this.popup = this.browser.open(IDENTITY_TEST_ORIGIN + IDENTITY_TEST_START, '_blank', 'popup,width=520,height=680');
      if (!this.popup) { this.finish('unavailable'); return; }
      this.deadline = this.browser.setTimeout(() => this.finish('cancelled'), 300_000);
      this.poll = this.browser.setInterval(() => {
        // postMessage can arrive just after the callback closes its window.
        if (this.popup?.closed) this.finish('cancelled');
      }, 1000);
    } catch { this.finish('unavailable'); }
  }

  private receive(event: MessageEvent<unknown>): void {
    if (this.state() !== 'connecting' || !this.popup || !this.browser || !this.enabled()
      || event.origin !== IDENTITY_TEST_ORIGIN || event.source !== this.popup || event.ports.length) return;
    const data = event.data;
    if (!authJsonRecord(data) || data['kind'] !== IDENTITY_TEST_BRIDGE) return;
    if (authExactKeys(data, ['kind', 'verified', 'professionalAccess'])
      && data['verified'] === true && data['professionalAccess'] === false) this.finish('verified');
    else if (authExactKeys(data, ['kind', 'error']) && ['denied', 'unavailable'].includes(String(data['error']))) {
      this.finish(data['error'] === 'denied' ? 'denied' : 'unavailable');
    }
  }

  cancel(): void { this.close(); if (this.state() === 'connecting') this.current.set('cancelled'); }
  private finish(state: State): void { this.close(); this.current.set(state); }
  private close(): void {
    if (this.listener) this.browser?.removeEventListener('message', this.listener);
    if (this.deadline !== null) this.browser?.clearTimeout(this.deadline);
    if (this.poll !== null) this.browser?.clearInterval(this.poll);
    try { this.popup?.close(); } catch { /* No session to revoke. */ }
    this.popup = this.listener = null;
    this.deadline = this.poll = null;
  }
}
