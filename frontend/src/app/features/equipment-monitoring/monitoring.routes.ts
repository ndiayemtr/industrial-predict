import { Routes } from '@angular/router';
export const MONITORING_ROUTES: Routes = [
  { path: '', pathMatch: 'full', title: 'Surveillance des équipements | Industrial Predict AI',
    data: { pageTitle: 'Surveillance des équipements' },
    loadComponent: () => import('./monitoring-list.component').then(m => m.MonitoringListComponent) },
  { path: ':equipmentId', title: 'Surveillance de l’équipement | Industrial Predict AI',
    data: { pageTitle: 'Surveillance de l’équipement' },
    loadComponent: () => import('./monitoring-detail.component').then(m => m.MonitoringDetailComponent) },
];
