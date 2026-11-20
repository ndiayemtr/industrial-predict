import { ChangeDetectionStrategy, Component, inject, OnInit } from '@angular/core';
import { DemoUsersService } from './demo-users.service';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';

@Component({
  selector: 'app-root', standalone: true,
  imports: [DashboardKpiCardComponent, PageHeaderComponent],
  templateUrl: './demo-users.component.html', styleUrl: './demo-users.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DemoUsersComponent implements OnInit {
  readonly demo = inject(DemoUsersService);
  ngOnInit(): void { this.demo.initialize(); }
}
