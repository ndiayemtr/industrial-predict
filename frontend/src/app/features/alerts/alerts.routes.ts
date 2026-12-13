import { Routes } from '@angular/router';
export const ALERT_ROUTES: Routes = [
  { path: '', title: 'Alertes | Industrial Predict AI', data: { pageTitle: 'Alertes' }, loadComponent: () => import('./alerts-list.component').then(m => m.AlertsListComponent) },
  { path: ':alertId', title: 'Détail de l’alerte | Industrial Predict AI', data: { pageTitle: 'Détail de l’alerte' }, loadComponent: () => import('./alert-detail.component').then(m => m.AlertDetailComponent) },
];
