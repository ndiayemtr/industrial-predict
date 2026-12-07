import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, effect, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { PageHeaderComponent } from '../../../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../../../shared/components/error-state/error-state.component';
import { EmptyStateComponent } from '../../../../shared/components/empty-state/empty-state.component';
import { ProfessionalAuthService } from '../../professional-auth.service';
import { ACCESS_PERMISSION_LABELS, PERSISTED_ROLE_LABELS, ProfessionalAccess } from '../../professional-access.model';

type AccessState = { status: 'loading' } | { status: 'ready'; data: ProfessionalAccess }
  | { status: 'error'; message: string };

@Component({
  standalone: true,
  imports: [UserIdentityPipe,PageHeaderComponent, LoadingStateComponent, ErrorStateComponent, EmptyStateComponent],
  templateUrl: './my-access.component.html', styleUrl: './my-access.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MyAccessComponent {
  readonly auth = inject(ProfessionalAuthService);
  private readonly router = inject(Router);
  readonly state = signal<AccessState>({ status: 'loading' });
  private readonly reload = signal(0);

  constructor() {
    effect(onCleanup => {
      this.auth.accessCompany(); this.reload(); this.state.set({ status: 'loading' });
      const request = this.auth.loadAccess().subscribe({
        next: data => this.state.set({ status: 'ready', data }),
        error: error => this.state.set({ status: 'error', message: error instanceof HttpErrorResponse
          && error.status === 401 ? 'Votre session a expiré. Reconnectez-vous.'
          : error instanceof HttpErrorResponse && error.status === 403
          ? 'Vous ne pouvez pas consulter les accès de cette entreprise.'
          : 'Les accès sont indisponibles. Réessayez plus tard.' }),
      });
      onCleanup(() => request.unsubscribe());
    });
  }
  refresh(): void { this.reload.update(value => value + 1); }
  roleLabel(role: string): string {
    return Object.hasOwn(PERSISTED_ROLE_LABELS, role)
      ? PERSISTED_ROLE_LABELS[role as keyof typeof PERSISTED_ROLE_LABELS] : 'Rôle non référencé';
  }
  permissionLabel(permission: string): string | null {
    return Object.hasOwn(ACCESS_PERMISSION_LABELS, permission)
      ? ACCESS_PERMISSION_LABELS[permission as keyof typeof ACCESS_PERMISSION_LABELS] : null;
  }
  selectCompany(event: Event): void {
    const value = Number((event.target as HTMLSelectElement).value);
    void this.router.navigate(['/mes-acces'], { queryParams: { company_id: value } });
  }
}
