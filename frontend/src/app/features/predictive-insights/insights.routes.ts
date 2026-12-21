import { Routes } from '@angular/router';

export const INSIGHTS_ROUTES: Routes = [
  { path: '', pathMatch: 'full', title: 'Predictive Insights | Industrial Predict AI',
    loadComponent: () => import('./insights.component').then(m => m.InsightsComponent) },
  { path: ':equipmentId', title: 'Predictive Insights • Équipement | Industrial Predict AI',
    loadComponent: () => import('./insights.component').then(m => m.InsightsComponent) },
];
