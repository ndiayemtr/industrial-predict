import { inject } from '@angular/core';
import { Router, Routes } from '@angular/router';
import { DemoDashboardComponent } from './demo-dashboard.component';
import { DemoUsersService } from './demo-users.service';
import { EquipmentsListComponent } from '../equipments/pages/equipments-list/equipments-list.component';

export const demoUsersRoutes: Routes = [
  { path: 'demo/equipments', component: EquipmentsListComponent,
    canActivate: [() => inject(DemoUsersService).profile() ? true : inject(Router).parseUrl('/demo')] },
  { path: 'demo', component: DemoDashboardComponent },
  { path: '**', redirectTo: 'demo' },
];
