import { Routes } from '@angular/router';
export const INGESTION_ROUTES: Routes = [
  {
    path: '',
    pathMatch: 'full',
    title: 'Acquisition de données | Industrial Predict AI',
    data: { pageTitle: 'Acquisition de données' },
    loadComponent: () => import('./ingestion.component').then((m) => m.IngestionComponent),
  },
];
