import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, effect, inject, signal } from '@angular/core';
import { PageHeaderComponent } from '../../../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../../../shared/components/error-state/error-state.component';
import { EmptyStateComponent } from '../../../../shared/components/empty-state/empty-state.component';
import { ProfessionalAuthService } from '../../professional-auth.service';
import { PERSISTED_ROLE_LABELS } from '../../professional-access.model';
import { CompanyUsersPage } from '../../company-users.model';

type UsersState = { status: 'loading' } | { status: 'ready'; data: CompanyUsersPage }
  | { status: 'error'; message: string };

@Component({ standalone: true,
  imports: [PageHeaderComponent, LoadingStateComponent, ErrorStateComponent, EmptyStateComponent],
  templateUrl: './company-users.component.html', styleUrl: './company-users.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush })
export class CompanyUsersComponent {
  readonly auth = inject(ProfessionalAuthService);
  readonly state = signal<UsersState>({ status: 'loading' });
  private readonly reload = signal(0);
  private readonly paging = signal({ companyId: null as number | null, page: 1 });
  readonly page = computed(() => this.paging().companyId === this.auth.accessCompany()?.companyId ? this.paging().page : 1);
  constructor() {
    effect(onCleanup => {
      this.auth.accessCompany(); const page = this.page(); this.reload();
      this.state.set({ status: 'loading' });
      const request = this.auth.loadCompanyUsers(page).subscribe({
        next: data => this.state.set({ status: 'ready', data }),
        error: error => this.state.set({ status: 'error', message: error instanceof HttpErrorResponse && error.status === 403
          ? 'Vous ne disposez pas de la permission memberships:manage pour cette entreprise.'
          : error instanceof HttpErrorResponse && error.status === 401 ? 'Votre session a expiré. Reconnectez-vous.'
          : 'La liste des utilisateurs est indisponible. Réessayez plus tard.' }),
      });
      onCleanup(() => request.unsubscribe());
    });
  }
  refresh(): void { this.reload.update(n => n + 1); }
  goPage(page: number): void { this.paging.set({ companyId: this.auth.accessCompany()?.companyId ?? null, page }); }
  roleLabel(role: string): string { return Object.hasOwn(PERSISTED_ROLE_LABELS, role)
    ? PERSISTED_ROLE_LABELS[role as keyof typeof PERSISTED_ROLE_LABELS] : 'Rôle non référencé'; }
}
