import { UserIdentityPipe } from '../../../../shared/identity/user-identity.pipe';
import { ChangeDetectionStrategy, Component, computed, effect, inject, OnDestroy, OnInit, signal, untracked } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { NbCardModule } from '@nebular/theme';
import { IconComponent } from '../../../../shared/ui/icon/icon.component';
import { ProfessionalAuthService } from '../../professional-auth.service';
import { GoogleIdentityTestService } from '../../google-identity-test.service';

@Component({
  selector: 'app-professional-login',
  standalone: true,
  imports: [UserIdentityPipe,NbCardModule, IconComponent, ReactiveFormsModule],
  templateUrl: './professional-login.component.html',
  styleUrl: './professional-login.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ProfessionalLoginComponent implements OnInit, OnDestroy {
  readonly email = new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.email, Validators.maxLength(254)] });
  readonly password = new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(128)] });
  submitLocal(event: Event): void {
    event.preventDefault();
    this.email.markAsTouched(); this.password.markAsTouched();
    if (!this.auth.canStartLocal() || this.email.invalid || this.password.invalid) return;
    const password = this.password.value;
    this.password.reset('');
    this.auth.loginLocal(this.email.value, password);
  }
  readonly auth = inject(ProfessionalAuthService);
  readonly identityTest = inject(GoogleIdentityTestService);
  private readonly router = inject(Router);
  private readonly manageExistingSession = signal(this.auth.authenticated());
  private readonly navigationPending = signal(false);
  readonly navigationFailed = signal(false);
  private navigationAttempted = false;
  private destroyed = false;
  private readonly destination = computed(() => {
    if (this.identityTest.enabled() || !this.auth.authenticated()) return null;
    const companies = this.auth.dashboardCompanies();
    if (companies.length === 1) return ['/entreprises', companies[0].companyId, 'dashboard'];
    // Mes accès belongs to the local professional workspace; its guard stays authoritative.
    return !companies.length && this.auth.localEnabled() && this.auth.accessCompany() ? ['/mes-acces'] : null;
  });
  // Computed from authentication as well as navigation: hide the session before the effect runs.
  readonly redirecting = computed(() => this.auth.authenticated() && !this.navigationFailed()
    && (this.navigationPending() || (!this.manageExistingSession() && this.destination() !== null)));
  readonly loginBusy = computed(() => this.auth.busy() || this.redirecting());
  constructor() {
    effect(() => {
      if (this.auth.state().status === 'connecting') {
        this.manageExistingSession.set(false);
        this.navigationFailed.set(false);
        this.navigationAttempted = false;
      }
      const destination = this.destination();
      if (this.redirecting() && destination && !this.navigationPending() && !this.navigationAttempted) {
        untracked(() => this.navigateTo(destination));
      }
    });
  }
  private navigateTo(destination: (string | number)[]): void {
    if (this.navigationPending() || this.destroyed) return;
    this.navigationAttempted = true;
    this.navigationFailed.set(false);
    this.navigationPending.set(true);
    // Replace Connexion so Back does not replay the completed login transition.
    void this.router.navigate(destination, { replaceUrl: true }).then(success => {
      if (!success || this.router.url.split(/[?#]/)[0] === '/connexion') this.navigationRefused();
      // On success keep the loading state until the router destroys this component.
    }).catch(() => this.navigationRefused());
  }
  private navigationRefused(): void {
    if (this.destroyed) return;
    this.navigationFailed.set(true);
    this.navigationPending.set(false);
  }
  openDashboard(companyId: number): void {
    if (this.auth.dashboardCompanies().some(company => company.companyId === companyId)) {
      this.navigateTo(['/entreprises', companyId, 'dashboard']);
    }
  }
  readonly availabilityLabel = computed(() => {
    const state = this.auth.state();
    if (state.status === 'unavailable' && state.reason === 'service') return 'Service indisponible';
    if (!this.auth.backendReady() && state.status === 'error'
      && (state.reason === 'network' || state.reason === 'logout-unconfirmed')) return 'Service indisponible';
    return this.redirecting() ? 'Connexion sécurisée' : this.auth.authenticated() ? 'Session professionnelle'
      : this.auth.busy() ? 'Connexion sécurisée' : this.auth.backendReady() ? 'Connexion disponible' : 'Bientôt disponible';
  });

  ngOnInit(): void {
    if (this.identityTest.enabled()) this.identityTest.initialize();
    else this.auth.initialize();
  }
  ngOnDestroy(): void { this.destroyed = true; this.password.reset(''); this.identityTest.cancel(); this.auth.cancelLogin(); }
}
