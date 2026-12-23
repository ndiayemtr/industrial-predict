import { WORKSPACE_SESSION_CONTEXT } from './features/auth/workspace-session-context';
import { platformGuard } from './features/platform/platform.guard';
import { Routes } from '@angular/router';
import { NAVIGATION_ITEMS } from './layout/navigation/navigation.config';
import { NavigableNavigationItem } from './layout/navigation/navigation-item.model';
import { professionalWorkspaceGuard, professionalHomeGuard } from './features/auth/professional-workspace.guard';
import { professionalDashboardGuard } from './features/auth/professional-dashboard.guard';

const availableItems = NAVIGATION_ITEMS.filter(
  (item): item is NavigableNavigationItem => item.status === 'available'
);
const dashboardItem = availableItems.find((item) => item.id === 'dashboard')!;
const loadFeaturePlaceholder = () =>
  import('./shared/pages/feature-placeholder/feature-placeholder.component').then(
    (m) => m.FeaturePlaceholderComponent
  );

export const routes: Routes = [
  {
    path: '',
    loadComponent: () => import('./layout/shell/shell.component').then((m) => m.ShellComponent),
    children: [
      { path: '', redirectTo: dashboardItem.path.slice(1), pathMatch: 'full' },
      ...availableItems.map((item) => ({
        path: item.path.slice(1),
        title: `${item.label} | Industrial Predict AI`,
        data: { pageTitle: item.label },
        ...(item.id === 'companies'
          ? { loadChildren: () => import('./features/companies/companies.routes').then(m => m.COMPANY_ROUTES) }
          : item.id === 'sites'
          ? { loadChildren: () => import('./features/sites/sites.routes').then(m => m.SITE_ROUTES) }
          : item.id === 'equipments'
          ? { loadChildren: () => import('./features/equipments/equipments.routes').then(m => m.EQUIPMENT_ROUTES) }
          : item.id === 'equipment-monitoring'
          ? { loadChildren: () => import('./features/equipment-monitoring/monitoring.routes').then(m => m.MONITORING_ROUTES) }
          : item.id === 'predictive-insights'
          ? { loadChildren: () => import('./features/predictive-insights/insights.routes').then(m => m.INSIGHTS_ROUTES) }
          : item.id === 'analytics'
          ? { loadChildren: () => import('./features/analytics/analytics.routes').then(m => m.ANALYTICS_ROUTES) }
          : item.id === 'alerts'
          ? { loadChildren: () => import('./features/alerts/alerts.routes').then(m => m.ALERT_ROUTES) }
          : item.id === 'sensors'
          ? { loadChildren: () => import('./features/sensors/sensors.routes').then(m => m.SENSOR_ROUTES) }
          : item.id === 'measurements'
          ? { loadChildren: () => import('./features/measurements/measurements.routes').then(m => m.MEASUREMENT_ROUTES) }
          : item.id === 'data-acquisition'
          ? { loadChildren: () => import('./features/ingestion/ingestion.routes').then(m => m.INGESTION_ROUTES) }
          : item.id === 'maintenance'
          ? { loadChildren: () => import('./features/maintenance/maintenance.routes').then(m => m.MAINTENANCE_ROUTES) }
          : item.id === 'predictions'
          ? { loadChildren: () => import('./features/predictions/predictions.routes').then(m => m.PREDICTION_ROUTES) }
          : { loadComponent: item.id === 'dashboard'
          ? () => import('./features/dashboard/pages/dashboard/dashboard.component').then(
              (m) => m.DashboardComponent
            )
          : loadFeaturePlaceholder })
      })),
      {
        path: '**',
        title: 'Page introuvable | Industrial Predict AI',
        data: { pageTitle: 'Page introuvable', isNotFound: true },
        loadComponent: () => import('./shared/pages/not-found/not-found.component').then(
          (m) => m.NotFoundComponent
        )
      }
    ]
  }
];

// The professional session uses the original shell and existing feature routes.
export const PREPARATION_ROUTES: Routes = [
  {
    path: 'administration/connexion',
    title: 'Connexion administrative | Industrial Predict AI',
    loadComponent: () =>
      import('./features/platform/platform-login.component').then((m) => m.PlatformLoginComponent),
  },
  {
    path: 'administration',
    providers: [{ provide: WORKSPACE_SESSION_CONTEXT, useValue: 'platform' }],
    loadComponent: routes[0].loadComponent,
    canActivateChild: [platformGuard],
    children: [
      {
        path: '',
        pathMatch: 'full',
        title: 'Administration | Industrial Predict AI',
        data: { pageTitle: 'Administration' },
        loadComponent: () =>
          import('./features/platform/platform-admin.component').then(
            (m) => m.PlatformAdminComponent,
          ),
      },
    ],
  },
  { path: 'invitation', pathMatch: 'full', title: 'Accepter une invitation | Industrial Predict AI',
    loadComponent: () => import('./features/auth/pages/invitation-acceptance/invitation-acceptance.component')
      .then(m => m.InvitationAcceptanceComponent) },
  {
    path: 'connexion', pathMatch: 'full',
    title: 'Connexion professionnelle | Industrial Predict AI',
    loadComponent: () => import('./features/auth/pages/professional-login/professional-login.component')
      .then(m => m.ProfessionalLoginComponent),
  },
  {
    path: '',
    loadComponent: routes[0].loadComponent,
    canActivateChild: [professionalWorkspaceGuard],
    children: [
      {
        path: 'entreprises/:companyId/dashboard', pathMatch: 'full',
        title: 'Dashboard | Industrial Predict AI', data: { pageTitle: 'Dashboard' },
        canActivate: [professionalDashboardGuard],
        loadComponent: () => import('./features/dashboard/pages/dashboard/dashboard.component')
          .then(m => m.DashboardComponent),
      },
      { path: 'mes-acces', title: 'Mes accès | Industrial Predict AI',
        runGuardsAndResolvers: 'paramsOrQueryParamsChange',
        loadComponent: () => import('./features/auth/pages/my-access/my-access.component').then(m => m.MyAccessComponent) },
      { path: 'utilisateurs', title: 'Utilisateurs | Industrial Predict AI',
        runGuardsAndResolvers: 'paramsOrQueryParamsChange',
        loadComponent: () => import('./features/auth/pages/company-users/company-users.component').then(m => m.CompanyUsersComponent) },
      ...routes[0].children!.filter(route => ['companies', 'sites', 'equipments', 'sensors', 'measurements', 'data-acquisition', 'maintenance', 'predictions', 'equipment-monitoring', 'alerts', 'analytics', 'predictive-insights'].includes(route.path ?? ''))
        .map(route => ({ ...route, runGuardsAndResolvers: 'paramsOrQueryParamsChange' as const })),
      { path: 'dashboard', canActivate: [professionalHomeGuard], children: [] },
      { path: '', pathMatch: 'full', canActivate: [professionalHomeGuard], children: [] },
      { path: 'acces-refuse', title: 'Accès refusé | Industrial Predict AI',
        data: { pageTitle: 'Accès refusé', accessDenied: true },
        loadComponent: () => import('./shared/pages/not-found/not-found.component').then(m => m.NotFoundComponent) },
      routes[0].children!.find(route => route.path === '**')!,
    ],
  },
];
