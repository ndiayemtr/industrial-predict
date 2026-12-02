import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { of, throwError } from 'rxjs';
import { CompanyUserAccessComponent } from '../components/company-user-access/company-user-access.component';
import { CompanyUserAccess } from '../company-user-access.model';
import { parsePermissionManagement } from '../company-user-permissions.model';
import { ProfessionalAuthService } from '../professional-auth.service';

// This provider has no HTTP client, backend, token, storage or production session.
export class PreviewPermissionTransport {
  readonly permissionsWritePending = signal(false).asReadonly();
  readonly blocked = signal(false);
  readonly fixture = signal(previewPermissions());
  readonly accessCompany = signal({companyId: 900001});
  canViewCompanyUsers() { return true; }
  loadCompanyUserPermissions() {
    this.blocked.set(false);
    return of({...this.fixture()});
  }
  loadCompanyUserAccess() {
    const data = this.fixture();
    const access: CompanyUserAccess = {
      catalogVersion: 'auth-mvp-capabilities-v1', companyId: data.companyId, userId: data.userId,
      membershipId: data.membershipId, role: data.role, accountState: data.accountState, membershipState: data.membershipState,
      assignedPermissions: data.assignedPermissions, effectivePermissions: data.effectivePermissions,
      scope: data.scope, incompatibilities: [], resourceAuthorization: 'NOT_EVALUATED',
      capabilities: [{module: 'predictions', action: 'read', label: 'Consulter les prédictions',
        requiredPermissions: ['predictions:read'], roleCompatible: true, permissionStatus: 'DENY',
        availability: 'ACTIVE', status: 'FORBIDDEN', reason: 'MISSING_PERMISSION'}],
    };
    return of(access);
  }
  patchCompanyUserPermissions() {
    this.blocked.set(true);
    return throwError(() => new HttpErrorResponse({status: 503}));
  }
}

export function previewPermissions(admin = false) {
  return parsePermissionManagement({
    canManagePermissions: true, companyId: 900001, userId: 900002, membershipId: 900003,
    role: admin ? 'company_admin' : 'technician', accountState: 'active', membershipState: 'active',
    assignedPermissions: ['companies:read', 'assets:read'], effectivePermissions: ['companies:read', 'assets:read'],
    delegablePermissions: ['companies:read', 'assets:read', 'measurements:read', 'predictions:read',
      ...(admin ? ['predictions:analyze'] : []), 'maintenance:write'],
    lockedPermissions: [
      {permission: 'memberships:manage', reason: 'PROTECTED_PERMISSION'},
      {permission: 'permissions:manage', reason: 'PROTECTED_PERMISSION'},
      {permission: 'companies:update', reason: 'ACTOR_PERMISSION_MISSING'},
      ...(!admin ? [{permission: 'predictions:analyze', reason: 'ROLE_INCOMPATIBLE'}] : []),
    ],
    scope: {companyId: 900001, level: 'COMPANY', siteIds: null, equipmentIds: null},
    resourceAuthorization: 'NOT_EVALUATED', policyVersion: 'professional-permission-delegation-v1',
    version: 0, etag: '"permissions-v1-900003-0"',
  }, 900002, 900001);
}

@Component({selector: 'app-rbac042-preview', standalone: true,
  imports: [CompanyUserAccessComponent],
  providers: [{provide: ProfessionalAuthService, useClass: PreviewPermissionTransport}],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [`:host{display:block;max-width:760px;margin:auto;padding:24px}
    .notice{padding:16px;border:1px solid #ad6c00;background:#fff6de;color:#563600}
    .profiles{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}
    button{padding:10px;border:1px solid #56657b;border-radius:8px;background:white;color:#17253b;font:inherit;min-height:44px}
    button:focus-visible{outline:2px solid #2563eb;outline-offset:3px}
    @media(max-width:480px){:host{padding:12px}}`],
  template: `<header><h1>Recette locale de l’éditeur RBAC-04.2</h1>
    <p>Utilisateurs → Collaborateur → Détail des accès → Modifier les permissions</p>
    <button type="button" (click)="opened.set(true)">Détail des accès du collaborateur synthétique</button>
    </header>
    <app-company-user-access [userId]="opened() ? 900002 : null" (closed)="opened.set(false)">
      <p class="notice">Données synthétiques uniquement. Aucun enregistrement possible. Aucune session DEV. Backend RBAC-04.2 non qualifié et non activé.</p>
      <div class="profiles" aria-label="Profils de recette">
        <button type="button" (click)="select(false)">Profil technicien synthétique</button>
        <button type="button" (click)="select(true)">Profil administrateur synthétique</button>
      </div>
      @if(transport.blocked()) {<p class="notice" role="alert">Recette uniquement : tentative bloquée localement.
        Aucun PATCH envoyé et aucun changement enregistré. Choisissez un profil pour réinitialiser.</p>}
    </app-company-user-access>`,
})
export class Rbac042PreviewComponent {
  readonly transport: PreviewPermissionTransport;
  readonly opened = signal(true);
  readonly admin = signal(false);
  constructor(auth: ProfessionalAuthService) { this.transport = auth as unknown as PreviewPermissionTransport; }
  select(admin: boolean) {
    this.admin.set(admin); this.transport.blocked.set(false); this.transport.fixture.set(previewPermissions(admin));
  }
}
