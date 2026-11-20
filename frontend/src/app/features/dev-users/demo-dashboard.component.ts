import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { DemoUsersService } from './demo-users.service';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';

@Component({
  standalone: true,
  imports: [DashboardKpiCardComponent],
  templateUrl: './demo-dashboard.component.html',
  styleUrl: './demo-users.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DemoDashboardComponent {
  readonly demo = inject(DemoUsersService);
}
