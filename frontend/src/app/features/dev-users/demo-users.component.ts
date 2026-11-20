import { ChangeDetectionStrategy, Component, effect, inject, OnInit } from '@angular/core';
import { DemoUsersService } from './demo-users.service';
import { Router, RouterLink, RouterOutlet } from '@angular/router';
import { EQUIPMENT_CONSULTATION } from '../equipments/models/equipment-consultation';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';

@Component({
  selector: 'app-root', standalone: true,
  imports: [RouterLink, RouterOutlet, PageHeaderComponent],
  providers: [{ provide: EQUIPMENT_CONSULTATION, useExisting: DemoUsersService }],
  templateUrl: './demo-users.component.html', styleUrl: './demo-users.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DemoUsersComponent implements OnInit {
  readonly demo = inject(DemoUsersService);
  private readonly router = inject(Router);
  constructor() {
    effect(() => { if (!this.demo.profile()) void this.router.navigateByUrl('/demo'); });
  }
  refresh(): void {
    if (this.router.url.startsWith('/demo/equipments')) this.demo.refreshEquipments();
    else this.demo.refresh();
  }
  ngOnInit(): void { this.demo.initialize(); }
}
