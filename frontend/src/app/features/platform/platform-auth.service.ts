import { HttpHeaders, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal, computed } from '@angular/core';
import { Observable, defer, throwError, map, switchMap, catchError, timeout } from 'rxjs';
import {
  PROFESSIONAL_AUTH_HTTP,
  PROFESSIONAL_AUTH_CONFIGURATION,
} from '../auth/fastapi-professional-auth.service';
import {
  PROFESSIONAL_AUTH_WINDOW,
  authJsonRecord,
  authExactKeys,
  isApplicationSessionToken,
} from '../auth/professional-auth.model';
import { ISOLATED_AUTH_DEPLOYMENT, localAuthDeployment } from '../auth/isolated-auth-configuration';
import {
  PlatformProfile,
  PlatformAccess,
  PlatformDelta,
  positive,
  profile,
  access,
  delta,
  receipt,
  companies,
  admins,
} from './platform.model';
@Injectable({ providedIn: 'root' })
export class PlatformAuthService {
  private readonly http = inject(PROFESSIONAL_AUTH_HTTP);
  private readonly configuration = inject(PROFESSIONAL_AUTH_CONFIGURATION);
  private readonly browser = inject(PROFESSIONAL_AUTH_WINDOW);
  private readonly deployment = inject(ISOLATED_AUTH_DEPLOYMENT);
  private token: string | null = null;
  private expires = 0;
  private generation = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  readonly profile = signal<PlatformProfile | null>(null);
  readonly ready = signal(false);
  readonly busy = signal(false);
  readonly message = signal('');
  readonly authenticated = computed(() => this.profile() !== null);
  private origin(): string {
    const origin = this.configuration?.origin;
    if (
      !origin ||
      origin !== this.browser?.location.origin ||
      !origin.startsWith('https://') ||
      !localAuthDeployment(this.deployment, origin)
    )
      throw new HttpErrorResponse({ status: 503 });
    return origin;
  }
  private send(
    path: string,
    method = 'GET',
    body?: unknown,
    etag?: string,
    authenticated = true,
  ): Observable<unknown> {
    const generation = this.generation;
    return defer(() => {
      const origin = this.origin();
      let headers = new HttpHeaders({ Accept: 'application/json' });
      if (authenticated) {
        if (!this.token || Date.now() >= this.expires) throw new HttpErrorResponse({ status: 401 });
        headers = headers.set('Authorization', 'Bearer ' + this.token);
      }
      if (etag) headers = headers.set('If-Match', etag);
      const url = origin + '/api/v1/platform/' + path;
      return this.http
        .request<unknown>(method, url, {
          body,
          headers,
          observe: 'response',
          credentials: 'omit',
          mode: 'same-origin',
          redirect: 'error',
          cache: 'no-store',
          referrer: origin + '/',
          referrerPolicy: 'same-origin',
          transferCache: false,
        })
        .pipe(
          timeout(8000),
          map((response) => {
            if (
              response.status !== (path === 'auth/logout' ? 204 : 200) ||
              (response.url && response.url !== url) ||
              response.headers.get('Cache-Control') !== 'no-store'
            )
              throw new TypeError('Réponse administrative invalide.');
            if (
              response.status !== 204 &&
              response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !==
                'application/json'
            )
              throw new TypeError('Réponse administrative invalide.');
            return response.body;
          }),
        );
    }).pipe(
      catchError((error) => {
        if (
          generation === this.generation &&
          error instanceof HttpErrorResponse &&
          (error.status === 401 ||
            (error.status === 428 &&
              authJsonRecord(error.error) &&
              typeof error.error['detail'] === 'string' &&
              ['PLATFORM_REAUTHENTICATION_REQUIRED', 'ADMIN01_REAUTHENTICATION_REQUIRED'].includes(
                error.error['detail'],
              )))
        ) {
          this.clear();
          this.message.set('Une connexion administrative récente est requise.');
        }
        return throwError(() => error);
      }),
    );
  }
  initialize(): void {
    if (this.busy()) return;
    this.busy.set(true);
    this.send('readiness', 'GET', undefined, undefined, false).subscribe({
      next: (value) => {
        this.busy.set(false);
        this.ready.set(
          authJsonRecord(value) &&
            authExactKeys(value, ['profile', 'status']) &&
            value['profile'] === 'platform-admin' &&
            value['status'] === 'ready',
        );
      },
      error: () => {
        this.busy.set(false);
        this.ready.set(false);
        this.message.set('Administration de plateforme indisponible.');
      },
    });
  }
  login(email: string, password: string): Observable<PlatformProfile> {
    return defer(() => {
      if (this.busy() || !this.ready())
        return throwError(() => new HttpErrorResponse({ status: 503 }));
      this.clear();
      this.busy.set(true);
      this.message.set('');
      const generation = this.generation;
      return this.send('auth/login', 'POST', { email, password }, undefined, false).pipe(
        switchMap((value) => {
          if (
            generation !== this.generation ||
            !authJsonRecord(value) ||
            !authExactKeys(value, ['token_type', 'session_token', 'absolute_expires_at']) ||
            value['token_type'] !== 'Bearer' ||
            !isApplicationSessionToken(value['session_token']) ||
            typeof value['absolute_expires_at'] !== 'string' ||
            !/(?:Z|\+00:00)$/.test(value['absolute_expires_at']) ||
            !Number.isFinite(Date.parse(value['absolute_expires_at']))
          )
            throw new TypeError('Session administrative invalide.');
          this.token = value['session_token'];
          this.expires = Date.parse(value['absolute_expires_at']);
          return this.refresh();
        }),
        map((result) => {
          this.busy.set(false);
          return result;
        }),
        catchError((error) => {
          this.clear();
          this.busy.set(false);
          this.message.set('Connexion administrative refusée ou indisponible.');
          return throwError(() => error);
        }),
      );
    });
  }
  refresh(): Observable<PlatformProfile> {
    const generation = this.generation;
    return this.send('profile').pipe(
      map((value) => {
        const result = profile(value);
        if (generation !== this.generation) throw new TypeError('Réponse de session obsolète.');
        if (Date.parse(result.reauthenticateAt) <= Date.now()) {
          this.clear();
          throw new HttpErrorResponse({ status: 401 });
        }
        this.expires = Math.min(this.expires, Date.parse(result.reauthenticateAt));
        this.profile.set(result);
        if (this.timer) clearTimeout(this.timer);
        this.timer = setTimeout(
          () => {
            this.clear();
            this.message.set('Reconnectez-vous pour poursuivre l’administration.');
          },
          Math.max(0, this.expires - Date.now()),
        );
        return result;
      }),
      catchError((error) => {
        // send() alone invalidates confirmed session failures; technical/permission errors
        // reject this refresh without reclassifying a still-live session as expired.
        return throwError(() => error);
      }),
    );
  }
  private scoped(company: number): void {
    if (!positive(company) || !this.profile()?.companyIds.includes(company))
      throw new HttpErrorResponse({ status: 403 });
  }
  listCompanies(page = 1) {
    return defer(() => {
      if (!positive(page)) throw new TypeError();
      const generation = this.generation;
      return this.send('companies?page=' + page).pipe(
        map((v) => {
          if (generation !== this.generation) throw new TypeError();
          return companies(v, page, this.profile()?.companyIds ?? []);
        }),
      );
    });
  }
  listAdmins(company: number, page = 1) {
    return defer(() => {
      this.scoped(company);
      if (!positive(page)) throw new TypeError();
      const generation = this.generation;
      return this.send(`companies/${company}/administrators?page=${page}`).pipe(
        map((v) => {
          if (generation !== this.generation) throw new TypeError();
          return admins(v, company, page);
        }),
      );
    });
  }
  permissions(company: number, user: number) {
    return defer(() => {
      this.scoped(company);
      if (!positive(user)) throw new TypeError();
      const generation = this.generation;
      return this.send(`companies/${company}/administrators/${user}/permissions`).pipe(
        map((v) => {
          if (generation !== this.generation) throw new TypeError();
          return access(v, company, user);
        }),
      );
    });
  }
  patch(previous: PlatformAccess, change: PlatformDelta) {
    return defer(() => {
      this.scoped(previous.companyId);
      if (previous.userId === this.profile()?.userId) throw new HttpErrorResponse({ status: 403 });
      delta(change, previous);
      const generation = this.generation;
      return this.send(
        `companies/${previous.companyId}/administrators/${previous.userId}/permissions`,
        'PATCH',
        change,
        previous.etag,
      ).pipe(
        map((v) => {
          if (generation !== this.generation) throw new TypeError();
          return receipt(v, previous, change);
        }),
      );
    });
  }
  logout(): void {
    // Subscription starts the request with the current bearer; discard local authority immediately.
    const generation = this.generation + 1;
    this.send('auth/logout', 'POST').subscribe({
      next: () => {
        if (generation === this.generation) this.message.set('Session administrative fermée.');
      },
      error: () => {
        if (generation === this.generation) this.message.set('Déconnexion serveur non confirmée.');
      },
    });
    this.clear();
  }
  clear(): void {
    this.generation++;
    this.token = null;
    this.expires = 0;
    this.profile.set(null);
    this.busy.set(false);
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
  }
}
