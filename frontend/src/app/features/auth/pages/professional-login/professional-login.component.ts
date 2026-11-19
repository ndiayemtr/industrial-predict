import { ChangeDetectionStrategy, Component, computed, effect, inject, OnDestroy, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { NbCardModule } from '@nebular/theme';
import { IconComponent } from '../../../../shared/ui/icon/icon.component';
import { ProfessionalAuthService } from '../../professional-auth.service';
import { GoogleIdentityTestService } from '../../google-identity-test.service';

@Component({
  selector: 'app-professional-login',
  standalone: true,
  imports: [NbCardModule, IconComponent],
  templateUrl: './professional-login.component.html',
  styleUrl: './professional-login.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ProfessionalLoginComponent implements OnInit, OnDestroy {
  readonly auth = inject(ProfessionalAuthService);
  readonly identityTest = inject(GoogleIdentityTestService);
  private readonly router = inject(Router);
  constructor() {
    effect(() => {
      const companies = this.auth.dashboardCompanies();
      if (!this.identityTest.enabled() && companies.length === 1) {
        void this.router.navigate(['/entreprises', companies[0].companyId, 'dashboard']);
      }
    });
  }
  openDashboard(companyId: number): void {
    if (this.auth.dashboardCompanies().some(company => company.companyId === companyId)) {
      void this.router.navigate(['/entreprises', companyId, 'dashboard']);
    }
  }
  readonly availabilityLabel = computed(() => {
    const state = this.auth.state();
    if (state.status === 'unavailable' && state.reason === 'service') return 'Service indisponible';
    if (!this.auth.backendReady() && state.status === 'error'
      && (state.reason === 'network' || state.reason === 'logout-unconfirmed')) return 'Service indisponible';
    return this.auth.authenticated() ? 'Session professionnelle'
      : this.auth.busy() ? 'Connexion sécurisée' : this.auth.backendReady() ? 'Connexion disponible' : 'Bientôt disponible';
  });

  ngOnInit(): void {
    if (this.identityTest.enabled()) this.identityTest.initialize();
    else this.auth.initialize();
  }
  ngOnDestroy(): void { this.identityTest.cancel(); this.auth.cancelLogin(); }
}
