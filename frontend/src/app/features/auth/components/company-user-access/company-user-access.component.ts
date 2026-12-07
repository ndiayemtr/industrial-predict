import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, effect, ElementRef, inject, input, output, signal } from '@angular/core';
import { CdkTrapFocus } from '@angular/cdk/a11y';
import { ProfessionalAuthService } from '../../professional-auth.service';
import { ACCESS_PERMISSION_LABELS, PERSISTED_ROLE_LABELS } from '../../professional-access.model';
import { CompanyUserAccess } from '../../company-user-access.model';
import { PermissionManagementRead } from '../../company-user-permissions.model';
import { CompanyUserPermissionsEditorComponent } from '../company-user-permissions-editor/company-user-permissions-editor.component';

type AccessState = { status: 'idle' | 'loading' } | { status: 'ready'; data: CompanyUserAccess } | { status: 'error'; message: string };
@Component({ selector: 'app-company-user-access', standalone: true, imports: [UserIdentityPipe,CdkTrapFocus, CompanyUserPermissionsEditorComponent],
  templateUrl: './company-user-access.component.html', styleUrl: './company-user-access.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush })
export class CompanyUserAccessComponent {
  readonly userId = input<number | null>(null);
  readonly closed = output<void>();
  readonly openModules = signal<ReadonlySet<string>>(new Set());
  private readonly auth = inject(ProfessionalAuthService);
  private readonly element = inject<ElementRef<HTMLElement>>(ElementRef);
  readonly managementState = signal<'idle' | 'loading' | 'ready' | 'disabled' | 'forbidden' | 'unavailable'>('idle');
  readonly management = signal<PermissionManagementRead | null>(null);
  readonly state = signal<AccessState>({ status: 'idle' });
  private readonly reload = signal(0);
  readonly moduleLabels: Record<string, string> = { dashboard: 'Dashboard', companies: 'Entreprises', sites: 'Sites',
    equipments: 'Équipements', sensors: 'Capteurs', assets: 'Cycle de vie du parc', measurements: 'Mesures', predictions: 'Prédictions',
    recommendations: 'Recommandations de maintenance', maintenance: 'Interventions de maintenance', users: 'Utilisateurs',
    invitations: 'Invitations', permissions: 'Gestion des permissions', notifications: 'Notifications', reports: 'Rapports et exports', settings: 'Paramètres' };
  readonly statusLabels: Record<string, string> = { AUTHORIZED: 'Autorisé', FORBIDDEN: 'Interdit',
    UNAVAILABLE: 'Non disponible', PRECONDITION_REQUIRED: 'Condition requise' };
  readonly availabilityLabels: Record<string, string> = { ACTIVE: 'Parcours activé', INACTIVE: 'Non activé dans AUTH-MVP', FUTURE: 'Fonctionnalité future' };
  readonly reasonLabels: Record<string, string> = {
    GENERAL_ACCESS_ALLOWED: 'Permission et accès général disponibles. Les ressources restent à vérifier.',
    MISSING_PERMISSION: 'Une permission requise n’est pas attribuée.', ROLE_INCOMPATIBLE: 'Le rôle technique ne permet pas cette permission.',
    ACCOUNT_INACTIVE: 'Le compte est suspendu.', MEMBERSHIP_INACTIVE: 'L’appartenance est inactive.',
    FEATURE_NOT_ACTIVE: 'Le parcours n’est pas activé dans AUTH-MVP.', FEATURE_FUTURE: 'Le parcours n’est pas encore développé.',
    P101_DATA_AND_PROVENANCE_REQUIRED: 'Des mesures recevables et une provenance vérifiée sont nécessaires. Aucun calcul n’est garanti.',
    INVITATION_POLICY_REQUIRED: 'La politique d’invitation, le destinataire et les préconditions serveur restent à vérifier.',
    RECIPIENT_IDENTITY_REQUIRED: 'Une invitation valide et une identification du destinataire sont nécessaires.',
    INCOHERENT_PERMISSION_SNAPSHOT: 'Les permissions enregistrées sont incompatibles ; aucun accès effectif n’est déduit.',
    PERMISSION_TARGET_AND_DELEGATION_REQUIRED: 'Une cible éligible et une délégation explicitement autorisée sont nécessaires.',
  };
  readonly groups = computed(() => {
    const state = this.state();
    if (state.status !== 'ready') return [];
    return [...new Set(state.data.capabilities.map(c => c.module))].map(module => {
      const actions = state.data.capabilities.filter(c => c.module === module);
      return { module, label: this.moduleLabels[module] ?? module, actions,
        counts: Object.keys(this.statusLabels).map(status => ({ status, count: actions.filter(c => c.status === status).length }))
          .filter(item => item.count > 0) };
    });
  });
  constructor() {
    effect(onCleanup => {
      const userId = this.userId(), company = this.auth.accessCompany()?.companyId;
      const allowed = this.auth.canViewCompanyUsers(); this.reload();
      this.openModules.set(new Set());
      if (!userId || !company || !allowed) { this.state.set({ status: 'idle' }); return; }
      this.state.set({ status: 'loading' });
      const request = this.auth.loadCompanyUserAccess(userId).subscribe({
        next: data => {
          this.openModules.set(new Set(data.capabilities.some(c => c.module === 'predictions') ? ['predictions'] : []));
          this.state.set({ status: 'ready', data });
        },
        error: error => this.state.set({ status: 'error', message: error instanceof HttpErrorResponse && error.status === 404
          ? 'Collaborateur indisponible dans cette entreprise.'
          : error instanceof HttpErrorResponse && error.status === 401 ? 'Session expirée. Reconnectez-vous.'
          : error instanceof HttpErrorResponse && error.status === 403 ? 'Consultation refusée pour cette entreprise.'
          : 'Le détail des accès est indisponible. Aucun droit n’est affiché.' }),
      });
      onCleanup(() => request.unsubscribe());
    });
    effect(onCleanup => {
      const result = this.state();
      this.management.set(null);
      this.managementState.set('idle');
      if (result.status !== 'ready') return;
      // Availability describes the installed feature; permissionStatus describes the
      // collaborator, not the current operator. Only the management GET admits editing.
      const capability = result.data.capabilities.find(item => item.module === 'permissions' && item.action === 'manage');
      if (capability && capability.availability !== 'ACTIVE') {
        this.managementState.set('disabled');
        return;
      }
      this.managementState.set('loading');
      const request = this.auth.loadCompanyUserPermissions(result.data.userId).subscribe({
        next: data => { this.management.set(data); this.managementState.set('ready'); },
        error: error => {
          this.management.set(null);
          this.managementState.set(error instanceof HttpErrorResponse && error.status === 403 ? 'forbidden' : 'unavailable');
        },
      });
      onCleanup(() => request.unsubscribe());
    });
  }
  toggleModule(module: string, event: Event): void {
    const open = (event.target as HTMLDetailsElement).open;
    if (this.openModules().has(module) === open) return;
    this.openModules.update(current => {
      const next = new Set(current);
      if (open) next.add(module); else next.delete(module);
      return next;
    });
  }
  refresh(): void {
    this.element.nativeElement.querySelector<HTMLElement>('.panel-header button')?.focus();
    this.reload.update(n => n + 1);
  }
  roleLabel(role: string): string { return PERSISTED_ROLE_LABELS[role as keyof typeof PERSISTED_ROLE_LABELS] ?? 'Rôle non référencé'; }
  permissionLabel(permission: string): string {
    if (permission === 'predictions:analyze') return 'Exécuter une analyse statistique P101';
    return ACCESS_PERMISSION_LABELS[permission as keyof typeof ACCESS_PERMISSION_LABELS] ?? 'Permission non référencée';
  }
}
