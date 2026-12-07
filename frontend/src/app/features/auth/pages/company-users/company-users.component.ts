import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, effect, ElementRef, inject, signal, ViewChild } from '@angular/core';
import { PageHeaderComponent } from '../../../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../../../shared/components/error-state/error-state.component';
import { EmptyStateComponent } from '../../../../shared/components/empty-state/empty-state.component';
import { ProfessionalAuthService } from '../../professional-auth.service';
import { PERSISTED_ROLE_LABELS } from '../../professional-access.model';
import { CompanyUsersPage } from '../../company-users.model';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Subscription } from 'rxjs';
import { InvitationRow } from '../../company-invitations.model';
import { DatePipe } from '@angular/common';
import { CompanyUserAccessComponent } from '../../components/company-user-access/company-user-access.component';

type UsersState = { status: 'loading' } | { status: 'ready'; data: CompanyUsersPage }
  | { status: 'error'; message: string };

@Component({ standalone: true,
  imports: [UserIdentityPipe,PageHeaderComponent, LoadingStateComponent, ErrorStateComponent, EmptyStateComponent, ReactiveFormsModule, DatePipe, CompanyUserAccessComponent],
  templateUrl: './company-users.component.html', styleUrl: './company-users.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush })
export class CompanyUsersComponent {
  readonly selectedUserId = signal<number | null>(null);
  readonly auth = inject(ProfessionalAuthService);
  readonly state = signal<UsersState>({ status: 'loading' });
  readonly invitationsAvailable = signal(false);
  readonly invitations = signal<InvitationRow[]>([]);
  readonly invitationMessage = signal('Invitations indisponibles : stockage et identification du destinataire non activés.');
  readonly invitationBusy = signal(false);
  readonly invitationLoading = signal(true);
  readonly invitationFeedback = signal<'info' | 'success' | 'error'>('info');
  readonly showInviteForm = signal(false);
  readonly invitationPage = signal(1);
  readonly moreInvitations = signal(false);
  @ViewChild('inviteToggle') private inviteToggle?: ElementRef<HTMLButtonElement>;
  readonly inviteForm = new FormGroup({ email: new FormControl('', { nonNullable: true,
    validators: [Validators.required, Validators.email, Validators.maxLength(254), Validators.pattern(/^[\x21-\x7e]+$/)] }) });
  private readonly invitationReload = signal(0);
  private invitationRequests = new Subscription();
  private invitationCompany: number | null = null;
  private invitationNotice = '';
  private readonly reload = signal(0);
  private readonly paging = signal({ companyId: null as number | null, page: 1 });
  readonly page = computed(() => this.paging().companyId === this.auth.accessCompany()?.companyId ? this.paging().page : 1);
  constructor() {
    effect(onCleanup => {
      const company = this.auth.accessCompany()?.companyId ?? null;
      if (company !== this.invitationCompany) {
        this.invitationCompany = company; this.invitationPage.set(1); this.inviteForm.reset(); this.invitationNotice = '';
      }
      this.invitationReload(); const page = this.invitationPage();
      this.invitationsAvailable.set(false); this.invitations.set([]); this.showInviteForm.set(false);
      this.invitationBusy.set(false);
      this.invitationLoading.set(true); this.invitationFeedback.set('info');
      const requests = new Subscription(); this.invitationRequests = requests;
      requests.add(this.auth.invitation('readiness').subscribe({ next: capability => {
        if (capability['available'] !== true) {
          this.invitationLoading.set(false);
          this.invitationMessage.set('Invitations indisponibles : stockage et identification du destinataire non activés.');
          return;
        }
        this.invitationsAvailable.set(true);
        this.invitationFeedback.set(this.invitationNotice ? 'success' : 'info');
        this.invitationMessage.set(this.invitationNotice || 'Aucun accès accordé avant acceptation.');
        requests.add(this.auth.invitation('list', { page }).subscribe({ next: result => {
          this.invitations.set(result['items'] as InvitationRow[]); this.moreInvitations.set(result['hasMore'] as boolean);
          this.invitationLoading.set(false);
        }, error: error => this.invitationFailure(error) }));
      }, error: error => this.invitationFailure(error) }));
      onCleanup(() => requests.unsubscribe());
    });
    effect(onCleanup => {
      this.auth.accessCompany(); const page = this.page(); this.reload();
      this.selectedUserId.set(null);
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
  cancelInvitation(): void {
    if (this.invitationBusy()) return;
    this.inviteForm.reset(); this.showInviteForm.set(false);
    this.inviteToggle?.nativeElement.focus();
  }
  refreshInvitations(): void { this.invitationReload.update(n => n + 1); this.refresh(); }
  changeInvitationPage(delta: number): void { this.invitationPage.update(page => Math.max(1, page + delta)); }
  submitInvitation(): void {
    if (!this.invitationsAvailable() || this.invitationBusy() || this.inviteForm.invalid) return;
    this.invitationBusy.set(true);
    this.invitationRequests.add(this.auth.invitation('create', { email: this.inviteForm.controls.email.value.trim().toLowerCase() })
      .subscribe({ next: result => {
        this.invitationNotice = result['delivery'] === 'transport_accepted'
          ? 'Invitation créée. Message accepté par le transport ; adresse non encore vérifiée.'
          : 'Invitation créée ; transmission indisponible. Ne recréez pas le même envoi.';
        this.invitationMessage.set(this.invitationNotice);
        this.inviteForm.reset(); this.refreshInvitations();
      }, error: error => { this.invitationBusy.set(false); this.invitationFailure(error); } }));
  }
  revokeInvitation(row: InvitationRow): void {
    if (!this.invitationsAvailable() || this.invitationBusy() || row.state !== 'pending') return;
    this.invitationBusy.set(true);
    this.invitationRequests.add(this.auth.invitation('revoke', { id: row.id }).subscribe({ next: () => {
      this.invitationNotice = 'Invitation révoquée.'; this.invitationMessage.set(this.invitationNotice); this.refreshInvitations();
    }, error: error => { this.invitationBusy.set(false); this.invitationFailure(error); } }));
  }
  invitationLabel(state: string): string {
    return ({ pending: 'En attente', accepted: 'Acceptée', expired: 'Expirée', revoked: 'Révoquée' } as Record<string, string>)[state] ?? state;
  }
  deliveryLabel(state: string): string {
    return ({ created: 'Invitation créée', requested: 'Remise demandée', transport_accepted: 'Remise acceptée par le transport',
      failed: 'Remise non confirmée' } as Record<string, string>)[state] ?? state;
  }
  private invitationFailure(error: unknown): void {
    this.invitationLoading.set(false); this.invitationFeedback.set('error');
    this.invitationsAvailable.set(false);
    this.invitationMessage.set(error instanceof HttpErrorResponse && error.status === 401 ? 'Session expirée. Reconnectez-vous.'
      : error instanceof HttpErrorResponse && error.status === 403 ? 'Invitation refusée pour cette entreprise.'
      : 'Invitations indisponibles : stockage et identification du destinataire non activés.');
  }
  goPage(page: number): void { this.paging.set({ companyId: this.auth.accessCompany()?.companyId ?? null, page }); }
  roleLabel(role: string): string { return Object.hasOwn(PERSISTED_ROLE_LABELS, role)
    ? PERSISTED_ROLE_LABELS[role as keyof typeof PERSISTED_ROLE_LABELS] : 'Rôle non référencé'; }
}
