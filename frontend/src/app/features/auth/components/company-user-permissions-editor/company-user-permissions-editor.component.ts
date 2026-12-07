import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { afterNextRender, ChangeDetectionStrategy, Component, computed, DestroyRef, effect, ElementRef, inject, Injector, input, output, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { HttpErrorResponse } from '@angular/common/http';
import { ProfessionalAuthService } from '../../professional-auth.service';
import { ACCESS_PERMISSION_LABELS } from '../../professional-access.model';
import { PermissionManagementRead, PermissionPatchRequest } from '../../company-user-permissions.model';

@Component({selector:'app-company-user-permissions-editor', standalone:true, imports:[UserIdentityPipe],
  templateUrl:'./company-user-permissions-editor.component.html', styleUrl:'./company-user-permissions-editor.component.scss',
  changeDetection:ChangeDetectionStrategy.OnPush})
export class CompanyUserPermissionsEditorComponent {
  readonly displayName = input<string | null>();
  readonly data = input.required<PermissionManagementRead>();
  readonly saved = output<void>(); readonly reloadRequested = output<void>();
  readonly auth = inject(ProfessionalAuthService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly element = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly injector = inject(Injector);
  readonly stage = signal<'view'|'edit'|'confirm'>('view');
  readonly selected = signal<ReadonlySet<string>>(new Set());
  readonly reason = signal(''); readonly waiting = signal(false);
  readonly error = signal<string|null>(null); readonly requiresReload = signal(false);
  readonly busy = computed(() => this.waiting() || this.auth.permissionsWritePending());
  readonly added = computed(() => this.data().delegablePermissions.filter(p => this.selected().has(p) && !this.data().assignedPermissions.includes(p)));
  readonly removed = computed(() => this.data().delegablePermissions.filter(p => !this.selected().has(p) && this.data().assignedPermissions.includes(p)));
  readonly canReview = computed(() => !this.busy() && !this.requiresReload() && this.added().length + this.removed().length > 0
    && this.reasonValid());
  // Presentation only: membership of delegablePermissions remains the sole editable list.
  readonly permissionGroups = computed(() => {
    const data = this.data();
    const permissions = [...data.delegablePermissions, ...data.lockedPermissions.map(item => item.permission)];
    const labels: Record<string, string> = { companies: 'Entreprise', assets: 'Parc industriel', sites: 'Sites',
      equipments: 'Équipements', sensors: 'Capteurs', measurements: 'Mesures', predictions: 'Prédictions et analyses',
      maintenance: 'Maintenance', memberships: 'Collaborateurs et administration', permissions: 'Collaborateurs et administration' };
    return [...new Set(permissions.map(permission => labels[permission.split(':')[0]] ?? 'Autres permissions'))].map(label => ({
      label,
      items: permissions.filter(permission => (labels[permission.split(':')[0]] ?? 'Autres permissions') === label).map(permission => ({
        permission, locked: data.lockedPermissions.find(item => item.permission === permission),
      })),
    }));
  });
  readonly hasChanges = computed(() => this.added().length + this.removed().length > 0);
  readonly reasonValid = computed(() => this.reason().length >= 8 && this.reason().length <= 500
    && this.reason() === this.reason().trim() && !/[\x00-\x1f\x7f]/.test(this.reason()));
  readonly lockedReasons: Record<string,string> = {PROTECTED_PERMISSION:'Droit administratif protégé',NOT_DELEGABLE:'Droit hors du périmètre de délégation',
    ROLE_INCOMPATIBLE:'Incompatible avec le rôle du collaborateur',ACTOR_PERMISSION_MISSING:'Ce droit ne fait pas partie de vos permissions effectives'};
  constructor() {
    effect(() => {
      const value = this.data();
      this.selected.set(new Set(value.delegablePermissions.filter(p => value.assignedPermissions.includes(p))));
      this.stage.set('view'); this.reason.set(''); this.error.set(null); this.requiresReload.set(false);
    });
  }
  private focus(selector:string): void {
    afterNextRender(() => this.element.nativeElement.querySelector<HTMLElement>(selector)?.focus(),{injector:this.injector});
  }
  edit():void { if (this.busy() || this.requiresReload()) return; this.stage.set('edit'); this.focus('textarea'); }
  cancel():void {
    if (this.busy()) return;
    this.selected.set(new Set(this.data().delegablePermissions.filter(p => this.data().assignedPermissions.includes(p))));
    this.reason.set(''); this.error.set(null); this.stage.set('view'); this.focus('[data-edit]');
  }
  toggle(permission:string,event:Event):void {
    if (this.stage() !== 'edit' || this.busy() || this.requiresReload() || !this.data().delegablePermissions.includes(permission)) return;
    const checked=(event.target as HTMLInputElement).checked;
    this.selected.update(old => {const next=new Set(old); if(checked) next.add(permission); else next.delete(permission); return next;});
  }
  setReason(event:Event):void { this.reason.set((event.target as HTMLTextAreaElement).value); }
  review():void { if(this.canReview()){this.stage.set('confirm');this.focus('[data-confirm]');} }
  back():void { if(!this.busy()){this.stage.set('edit');this.focus('textarea');} }
  submit():void {
    if(this.stage()!=='confirm' || !this.canReview()) return;
    const body:PermissionPatchRequest={add:this.added(),remove:this.removed(),reason:this.reason()};
    this.waiting.set(true);this.error.set(null);
    this.auth.patchCompanyUserPermissions(this.data(),body).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next:()=>{this.waiting.set(false);this.saved.emit();},
      error:error=>{
        this.waiting.set(false);
        const status=error instanceof HttpErrorResponse ? error.status : 503;
        const labels:Record<number,string>={401:'Session expirée. Reconnectez-vous.',403:'Vous ne pouvez plus administrer ces droits.',
          404:'Collaborateur indisponible dans cette entreprise.',409:'La situation du collaborateur a changé. Rechargez les permissions.',
          412:'Les droits ont été modifiés par une autre opération. Rechargez avant de recommencer.',422:'Le delta ou le motif est invalide.',
          428:'La version des droits est manquante. Rechargez les permissions.',
          503:'L’enregistrement n’a pas pu être confirmé. Rechargez les permissions avant toute nouvelle tentative.'};
        this.error.set(labels[status]??labels[503]);
        this.requiresReload.set(status!==422);
        this.focus('[role="alert"]');
      },
    });
  }
  permissionLabel(permission:string):string {
    if(permission==='permissions:manage') return 'Administrer les permissions';
    if(permission==='predictions:analyze') return 'Exécuter une analyse statistique P101';
    return ACCESS_PERMISSION_LABELS[permission as keyof typeof ACCESS_PERMISSION_LABELS]??permission;
  }
}
