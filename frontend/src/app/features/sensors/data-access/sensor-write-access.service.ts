import { HttpClient } from '@angular/common/http';
import { computed, effect, inject, Injectable, signal } from '@angular/core';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';

/** Display capability only. Every command is authorized again on the server. */
@Injectable({ providedIn: 'root' })
export class SensorWriteAccessService {
  private readonly auth = inject(ProfessionalAuthService);
  private readonly http = inject(HttpClient);
  private readonly capability = signal<{company: number; create: boolean; update: boolean} | null>(null);
  readonly canCreate = computed(() => this.allowed('create'));
  readonly canUpdate = computed(() => this.allowed('update'));
  private allowed(action: 'create' | 'update'): boolean {
    const value = this.capability();
    return this.auth.authenticated() && this.auth.backendReady() && value !== null
      && value.company === this.auth.activeCompany()?.companyId && value[action];
  }
  constructor() {
    effect(onCleanup => {
      const company = this.auth.localEnabled() && this.auth.authenticated() && this.auth.backendReady() ? this.auth.activeCompany()?.companyId : null;
      this.capability.set(null);
      if (!company) return;
      const subscription = this.http.get<unknown>('/api/v1/sensors/write-capabilities').subscribe({ next: raw => {
        const value = raw as {company_id?: unknown; can_create?: unknown; can_update?: unknown};
        if (value?.company_id === company && typeof value.can_create === 'boolean' && typeof value.can_update === 'boolean') {
          this.capability.set({company, create: value.can_create, update: value.can_update});
        }
      }, error: () => this.capability.set(null) });
      onCleanup(() => subscription.unsubscribe());
    });
  }
}
