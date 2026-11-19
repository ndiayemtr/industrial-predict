import { ChangeDetectionStrategy, Component, effect, inject, signal, untracked } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router } from '@angular/router';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { DashboardRead } from '../models/dashboard.model';
import { DashboardKpiCardComponent } from '../components/dashboard-kpi-card/dashboard-kpi-card.component';
import { EquipmentSummaryComponent } from '../components/equipment-summary/equipment-summary.component';
import { SensorSummaryComponent } from '../components/sensor-summary/sensor-summary.component';
import { MeasurementSummaryComponent } from '../components/measurement-summary/measurement-summary.component';
import { MaintenanceSummaryComponent } from '../components/maintenance-summary/maintenance-summary.component';
import { PageHeaderComponent } from '../../../shared/components/page-header/page-header.component';
import { formatUtcDateTime } from '../../../shared/utils/datetime-display';

@Component({
  standalone: true,
  selector: 'app-professional-dashboard',
  imports: [PageHeaderComponent, DashboardKpiCardComponent, EquipmentSummaryComponent,
    SensorSummaryComponent, MeasurementSummaryComponent, MaintenanceSummaryComponent],
  templateUrl: './professional-dashboard.component.html',
  styleUrl: './dashboard/dashboard.component.scss',
  styles: ['.professional-page { max-width: 1280px; margin: auto; padding: 24px; } .session-actions { display: flex; gap: 16px; margin-bottom: 24px; }'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ProfessionalDashboardComponent {
  readonly auth = inject(ProfessionalAuthService);
  private readonly route = toSignal(inject(ActivatedRoute).paramMap);
  private readonly router = inject(Router);
  private readonly reload = signal(0);
  readonly data = signal<DashboardRead | null>(null);
  readonly loading = signal(false);
  readonly error = signal(false);
  readonly formatDateTime = formatUtcDateTime;

  constructor() {
    effect(onCleanup => {
      const id = Number(this.route()?.get('companyId'));
      const permitted = this.auth.backendReady() && this.auth.authenticated()
        && this.auth.dashboardCompanies().some(c => c.companyId === id);
      this.reload();
      this.data.set(null);
      this.error.set(false);
      this.loading.set(false);
      if (!permitted) { void this.router.navigate(['/connexion']); return; }
      const end = new Date();
      const start = new Date(end.getTime() - 30 * 86400_000);
      this.loading.set(true);
      const request = untracked(() => this.auth.loadDashboard(id, start.toISOString(), end.toISOString())).subscribe({
        next: value => { this.data.set(value); this.loading.set(false); },
        error: () => { this.data.set(null); this.error.set(true); this.loading.set(false); },
      });
      onCleanup(() => request.unsubscribe());
    });
  }
  refresh(): void { this.reload.update(value => value + 1); }
}
