import { Routes } from '@angular/router';
export const ANALYTICS_ROUTES:Routes=[{path:'',title:'Analyses métier | Industrial Predict AI',data:{pageTitle:'Analyses métier'},
  loadComponent:()=>import('./analytics.component').then(m=>m.AnalyticsComponent)}];
