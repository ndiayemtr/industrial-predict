import { ProfessionalAuthService } from '../../../features/auth/professional-auth.service';
import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { NbCardModule } from '@nebular/theme';

@Component({
  selector: 'app-not-found',
  standalone: true,
  imports: [RouterLink, NbCardModule],
  templateUrl: './not-found.component.html',
  styleUrl: './not-found.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class NotFoundComponent {
  private readonly auth = inject(ProfessionalAuthService, {optional:true});
  readonly dashboardAllowed = computed(() => !this.auth?.localEnabled() || !!(this.auth.authenticated() && this.auth.backendReady() && this.auth.activeCompany() && this.auth.activeCompany()?.companyId === this.auth.contextCompany()?.companyId));
  readonly returnPath = computed(() => this.dashboardAllowed() ? '/dashboard' : '/mes-acces');
  readonly accessDenied = inject(ActivatedRoute).snapshot.data['accessDenied'] === true;
}
