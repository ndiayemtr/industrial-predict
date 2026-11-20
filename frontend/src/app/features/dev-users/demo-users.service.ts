import { DOCUMENT } from '@angular/common';
import { FetchBackend, HttpClient, HttpErrorResponse, HttpHeaders } from '@angular/common/http';
import { DestroyRef, inject, Injectable, InjectionToken, computed, signal } from '@angular/core';
import { Subscription, timeout } from 'rxjs';

import { EquipmentRead } from '../../core/models/reference-data.model';
import { EquipmentsState } from '../equipments/models/equipments-state.model';
import { EquipmentConsultation } from '../equipments/models/equipment-consultation';

export const DEV_ORIGIN = 'http://127.0.0.1:4450';
export const DEV_WINDOW = new InjectionToken<Window | null>('Local demo browser', {
  providedIn: 'root', factory: () => inject(DOCUMENT).defaultView,
});
export const DEV_HTTP = new InjectionToken<HttpClient>('Isolated demo HTTP', {
  providedIn: 'root', factory: () => new HttpClient(new FetchBackend()),
});
export interface DemoProfile { user: 'A' | 'B'; label: string; company: { id: number; name: string; code: string } }
export interface DemoDashboard {
  company: DemoProfile['company'];
  kpis: { sites: number; equipments: number; sensors: number; activeSensors: number; measurements: number };
  sites: { code: string; name: string }[];
  equipments: { code: string; name: string; site_code: string; status: string }[];
  sensors: { code: string; name: string; equipment_code: string; unit: string }[];
  measurements: { sensor_code: string; timestamp: string; value: number; quality: string }[];
}

@Injectable({ providedIn: 'root' })
export class DemoUsersService implements EquipmentConsultation {
  private readonly http = inject(DEV_HTTP);
  private readonly browser = inject(DEV_WINDOW);
  readonly equipmentState = signal<EquipmentsState>({ status: 'idle' });
  readonly companyLabel = computed(() => this.profile()?.company.name ?? '');
  private equipmentRequest: Subscription | null = null;
  private equipmentGeneration = 0;
  private equipmentSites = new Map<number, string>();
  siteLabel(id: number): string { return this.equipmentSites.get(id) ?? ''; }
  private token: string | null = null;
  private pending: Subscription | null = null;
  private expiry: ReturnType<typeof setTimeout> | null = null;
  private generation = 0;
  readonly users = signal<DemoProfile[]>([]);
  readonly profile = signal<DemoProfile | null>(null);
  readonly data = signal<DemoDashboard | null>(null);
  readonly busy = signal(false);
  readonly message = signal('Chargement des utilisateurs fictifs…');
  private readonly options = { observe: 'response' as const, credentials: 'omit' as const,
    mode: 'same-origin' as const, redirect: 'error' as const, cache: 'no-store' as const,
    transferCache: false, referrerPolicy: 'no-referrer' as const };

  constructor() { inject(DestroyRef).onDestroy(() => this.clear()); }

  initialize(): void {
    if (this.browser?.location.origin !== DEV_ORIGIN) {
      this.message.set('Utilisez uniquement http://127.0.0.1:4450/demo.'); return;
    }
    this.busy.set(true);
    this.pending = this.http.get<{ mode: string; identityVerified: boolean; users: DemoProfile[] }>(
      DEV_ORIGIN + '/api/dev-users/users', this.options).pipe(timeout(8000)).subscribe({
      next: response => {
        if (!this.validResponse(response) || response.body?.mode !== 'dev-users' || response.body.identityVerified !== false
          || response.body.users.length !== 2 || response.body.users.some(p => !this.validProfile(p))) {
          this.fail('Réponse de démonstration invalide.'); return;
        }
        this.users.set(response.body.users); this.busy.set(false);
        this.message.set('Choisissez un utilisateur fictif. Aucune identité n’est vérifiée.');
      },
      error: () => this.fail('Démonstration indisponible.'),
    });
  }

  select(user: 'A' | 'B'): void {
    if (this.busy() || this.profile() || this.browser?.location.origin !== DEV_ORIGIN) return;
    this.clear(); this.busy.set(true); this.message.set('Ouverture d’une session DEV temporaire…');
    const generation = this.generation;
    this.pending = new Subscription();
    this.pending.add(this.http.post<{ mode: string; identityVerified: boolean; token: string; expiresIn: number; profile: DemoProfile }>(
      DEV_ORIGIN + '/api/dev-users/session', { user }, this.options).pipe(timeout(8000)).subscribe({
      next: response => {
        if (generation !== this.generation) return;
        const body = response.body;
        if (!this.validResponse(response) || body?.mode !== 'dev-users' || body.identityVerified !== false
          || !/^dev-users-v1\.[A-Za-z0-9_-]{43}$/.test(body.token) || !this.validProfile(body.profile)
          || body.profile.user !== user || !Number.isInteger(body.expiresIn) || body.expiresIn < 1 || body.expiresIn > 1800) {
          this.fail('Session DEV invalide.'); return;
        }
        this.token = body.token; this.profile.set(body.profile);
        this.expiry = setTimeout(() => this.fail('Session DEV expirée. Choisissez à nouveau un utilisateur.'), body.expiresIn * 1000);
        this.load();
      },
      error: () => this.fail('Impossible d’ouvrir la session DEV.'),
    }));
  }

  refresh(): void { if (!this.busy() && this.profile()) this.load(); }

  logout(): void {
    const token = this.token;
    if (!token) return;
    this.clear(); this.busy.set(true); this.message.set('Fermeture de la session DEV…');
    const generation = this.generation;
    this.pending = this.http.post(DEV_ORIGIN + '/api/dev-users/logout', null,
      { ...this.options, headers: new HttpHeaders({ Authorization: 'Bearer ' + token }) }).pipe(timeout(8000)).subscribe({
      next: response => {
        if (generation !== this.generation) return;
        this.busy.set(false);
        this.message.set(response.status === 204 ? 'Session DEV fermée. Choisissez un autre utilisateur.' : 'Déconnexion serveur non confirmée.');
      },
      error: () => { this.busy.set(false); this.message.set('État local effacé ; déconnexion serveur non confirmée.'); },
    });
  }

  refreshEquipments(): void {
    const profile = this.profile();
    if (!profile || !this.token) return;
    this.equipmentRequest?.unsubscribe();
    const generation = ++this.equipmentGeneration;
    this.equipmentSites.clear();
    this.equipmentState.set({ status: 'loading' });
    this.equipmentRequest = this.http.get<{ company: DemoProfile['company']; items: (EquipmentRead & { site_name: string })[] }>(
      DEV_ORIGIN + '/api/dev-users/companies/' + profile.company.id + '/equipments',
      { ...this.options, headers: new HttpHeaders({ Authorization: 'Bearer ' + this.token }) }).pipe(timeout(8000)).subscribe({
      next: response => {
        if (generation !== this.equipmentGeneration) return;
        if (!this.validResponse(response) || response.body?.company.id !== profile.company.id) {
          this.fail('Périmètre de démonstration incohérent.'); return;
        }
        const items = response.body.items;
        this.equipmentSites = new Map(items.map(item => [item.site_id, item.site_name]));
        this.equipmentState.set({ status: items.length ? 'success' : 'empty',
          data: { items, total: items.length, page: 1, page_size: Math.max(1, items.length), pages: items.length ? 1 : 0 } });
      },
      error: error => {
        if (generation !== this.equipmentGeneration) return;
        if (error instanceof HttpErrorResponse && [401, 403].includes(error.status)) {
          this.fail('Accès DEV refusé ou session expirée.'); return;
        }
        this.equipmentState.set({ status: 'error', message: 'Les équipements ne peuvent pas être chargés.', retryable: true });
      },
    });
  }

  private load(): void {
    const profile = this.profile();
    if (!profile || !this.token) return;
    this.busy.set(true); this.data.set(null);
    const generation = this.generation;
    // A separate local transport; never an interceptor or a professional token.
    const request = this.http.get<DemoDashboard>(DEV_ORIGIN + '/api/dev-users/companies/' + profile.company.id + '/dashboard',
      { ...this.options, headers: new HttpHeaders({ Authorization: 'Bearer ' + this.token }) }).pipe(timeout(8000)).subscribe({
      next: response => {
        if (generation !== this.generation) return;
        if (!this.validResponse(response) || response.body?.company.id !== profile.company.id) {
          this.fail('Périmètre de démonstration incohérent.'); return;
        }
        this.data.set(response.body); this.busy.set(false);
        this.message.set('Session DEV uniquement — aucune authentification professionnelle.');
      },
      error: error => {
        if (generation !== this.generation) return;
        this.fail(error instanceof HttpErrorResponse && [401, 403].includes(error.status)
          ? 'Accès DEV refusé ou session expirée.' : 'Dashboard de démonstration indisponible.');
      },
    });
    // Aggregate rather than replacing: also handle synchronous HTTP test responses.
    this.pending?.add(request);
  }

  private validProfile(profile: DemoProfile): boolean {
    return !!profile && ['A', 'B'].includes(profile.user) && typeof profile.label === 'string'
      && Number.isSafeInteger(profile.company?.id) && profile.company.id > 0;
  }
  private validResponse(response: { status: number; redirected?: boolean; headers: HttpHeaders }): boolean {
    return response.status === 200 && !response.redirected && response.headers.get('Cache-Control')?.includes('no-store') === true;
  }
  private fail(message: string): void { this.clear(); this.message.set(message); }
  private clear(): void {
    this.equipmentGeneration++; this.equipmentRequest?.unsubscribe(); this.equipmentRequest = null;
    this.equipmentSites.clear(); this.equipmentState.set({ status: 'idle' });
    this.generation++; this.pending?.unsubscribe(); this.pending = null;
    if (this.expiry !== null) clearTimeout(this.expiry);
    this.expiry = null; this.token = null; this.profile.set(null); this.data.set(null); this.busy.set(false);
  }
}
