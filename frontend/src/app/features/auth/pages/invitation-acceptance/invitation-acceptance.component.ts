import { ChangeDetectionStrategy, Component, computed, inject, InjectionToken, OnDestroy, Signal, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { PageHeaderComponent } from '../../../../shared/components/page-header/page-header.component';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { defer, Observable, Subscription } from 'rxjs';
import { HttpErrorResponse } from '@angular/common/http';
import { INVITATION_ID } from '../../company-invitations.model';
import { AuthMvpInvitationFlow } from '../../auth-mvp-invitation-flow';
import { NbCardModule } from '@nebular/theme';

export interface InvitationIdentityFlow {
  readonly ready: Signal<boolean>;
  readonly registrationReady?: Signal<boolean>;
  register?(input: { email: string; password: string; invitationId: string; companyId: number; token: string }):
    Observable<{ registrationProcessed: true }>;
  // AUTH-MVP owns invited registration, password admission, restricted proof
  // and acceptance. No business session is created by this flow.
  accept(input: { email: string; password: string; invitationId: string; companyId: number; token: string }):
    Observable<{ companyId: number; accepted: true }>;
}
export const INVITATION_IDENTITY_FLOW = new InjectionToken<InvitationIdentityFlow | null>(
  'Qualified AUTH-MVP invitation flow', { providedIn: 'root', factory: () => inject(AuthMvpInvitationFlow) });

@Component({ standalone: true, imports: [PageHeaderComponent, RouterLink, ReactiveFormsModule, NbCardModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './invitation-acceptance.component.html',
  styleUrls: ['../professional-login/professional-login.component.scss', './invitation-acceptance.component.scss'] })
export class InvitationAcceptanceComponent implements OnDestroy {
  readonly flow = inject(INVITATION_IDENTITY_FLOW);
  readonly credentials = new FormGroup({
    email: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.email, Validators.maxLength(254)] }),
    password: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(128)] }),
    code: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.pattern(/^[A-Za-z0-9_-]{43}$/)] }),
  });
  private readonly outcome = signal<string | null>(null);
  readonly message = computed(() => this.outcome() ?? (!this.flow?.ready()
    ? 'Acceptation indisponible : l’authentification limitée aux invitations n’est pas encore activée.'
    : this.hasTarget ? this.registering() ? 'Créez votre identité avec l’adresse invitée et le code reçu. Aucun accès métier n’est créé à cette étape.'
      : 'Authentifiez-vous pour accepter cette invitation.' : 'Invitation absente ou invalide.'));
  readonly busy = signal(false);
  readonly feedback = signal<'info' | 'error' | 'success'>('info');
  readonly accepted = signal(false);
  readonly registering = signal(false);
  readonly registrationDone = signal(false);
  readonly confirmation = new FormControl('', { nonNullable: true });
  validRegistration(): boolean {
    return this.credentials.controls.password.value.length >= 15
      && this.credentials.controls.password.value === this.confirmation.value;
  }
  switchMode(): void {
    if (this.busy() || !this.flow?.registrationReady?.()) return;
    this.registering.update(value => !value); this.credentials.controls.password.reset(); this.confirmation.reset();
    this.outcome.set(null); this.feedback.set('info');
  }
  private target: { invitationId: string; companyId: number } | null = null;
  private request: Subscription | null = null;
  get hasTarget(): boolean { return this.target !== null; }
  constructor() {
    const route = inject(ActivatedRoute).snapshot;
    const router = inject(Router);
    // Only non-secret routing metadata may be in a URL. Confidential codes are
    // entered separately; legacy token-bearing URLs are rejected and scrubbed.
    const values = new URLSearchParams(route.fragment ?? '');
    const id = values.get('invitation'), company = values.get('company');
    if (!route.queryParamMap.keys.length && [...values.keys()].length === 2
      && ['invitation', 'company'].every(key => values.getAll(key).length === 1)
      && id && INVITATION_ID.test(id) && company && /^[1-9]\d*$/.test(company) && Number.isSafeInteger(Number(company))
      ) {
      this.target = { invitationId: id, companyId: Number(company) };
    }
    if (route.fragment || route.queryParamMap.keys.length) void router.navigate(['/invitation'], { replaceUrl: true });
  }
  submit(): void {
    if (!this.flow?.ready() || !this.target || this.credentials.invalid || this.busy() || this.accepted()) return;
    const target = this.target;
    this.busy.set(true);
    const flow = this.flow;
    if (this.registering()) {
      if (!flow.registrationReady?.() || !flow.register || !this.validRegistration()) { this.busy.set(false); return; }
      this.request = defer(() => flow.register!({ ...target, email: this.credentials.controls.email.value.trim().toLowerCase(),
        password: this.credentials.controls.password.value, token: this.credentials.controls.code.value })).subscribe({ next: () => {
        this.registrationDone.set(true); this.registering.set(false); this.busy.set(false); this.feedback.set('success');
        this.credentials.controls.password.reset(); this.confirmation.reset();
        this.outcome.set('Demande traitée. Identifiez-vous avec votre compte pour accepter. Aucun rattachement ni accès métier créé à cette étape.');
      }, error: () => {
        this.busy.set(false); this.feedback.set('error'); this.credentials.controls.password.reset(); this.confirmation.reset();
        this.outcome.set('Inscription refusée ou indisponible. Vérifiez l’adresse invitée et le code.');
      } });
      return;
    }
    this.request = defer(() => flow.accept({ ...target, email: this.credentials.controls.email.value.trim().toLowerCase(),
      password: this.credentials.controls.password.value, token: this.credentials.controls.code.value })).subscribe({ next: result => {
      this.credentials.reset(); this.busy.set(false);
      if (result?.companyId !== target.companyId || result.accepted !== true) {
        this.feedback.set('error');
        this.outcome.set('Acceptation non confirmée.'); return;
      }
      this.target = null; this.accepted.set(true); this.feedback.set('success');
      this.outcome.set('Invitation acceptée. Appartenance créée sans permission métier automatique.');
    }, error: error => {
      this.credentials.controls.password.reset(); this.busy.set(false); this.feedback.set('error');
      this.outcome.set(error instanceof HttpErrorResponse && error.status === 401 ? 'Identité non vérifiée. Réessayez la connexion.'
        : 'Invitation refusée ou indisponible. Aucun accès confirmé.');
    } });
  }
  ngOnDestroy(): void {
    this.request?.unsubscribe(); this.credentials.reset(); this.confirmation.reset(); this.target = null;
  }
}
