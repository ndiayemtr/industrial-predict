import { inject } from '@angular/core';
import { CanActivateChildFn, CanActivateFn, PRIMARY_OUTLET, Router } from '@angular/router';
import { ProfessionalAuthService } from './professional-auth.service';
import { canPreviewSensorForm } from '../sensors/models/sensor-form-preview';

export const WORKSPACE_PERMISSIONS: Record<string, string> = {
  companies: 'companies:read', sites: 'assets:read', equipments: 'assets:read',
  sensors: 'assets:read', measurements: 'measurements:read', maintenance: 'assets:read',
  predictions: 'predictions:read',
  'equipment-monitoring': 'assets:read',
  alerts: 'assets:read',
  analytics: 'assets:read',
  'predictive-insights': 'assets:read',
  'data-acquisition': 'measurements:read',
};

export const professionalWorkspaceGuard: CanActivateChildFn = (route, state) => {
  const auth = inject(ProfessionalAuthService);
  const router = inject(Router);
  const tree = router.parseUrl(state.url);
  const segments = tree.root.children[PRIMARY_OUTLET]?.segments.map(segment => segment.path) ?? [];
  if (!auth.localEnabled() || !auth.backendReady() || !auth.authenticated()) return router.createUrlTree(['/connexion']);
  if (!segments.length || segments[0] === 'dashboard') return true;
  if (route.data?.['isNotFound'] || route.data?.['accessDenied']) return true;
  if (segments[0] === 'entreprises') return true; // The Dashboard guard validates and selects its company.
  if (['mes-acces', 'utilisateurs'].includes(segments[0]) && segments.length === 1) {
    const companies = tree.queryParamMap.getAll('company_id');
    if (companies.length > 1 || (companies.length === 1 && (!/^[1-9]\d*$/.test(companies[0])
      || !Number.isSafeInteger(Number(companies[0])) || !auth.selectAccessCompany(Number(companies[0]))))) {
      return router.createUrlTree(['/acces-refuse']);
    }
    return auth.accessCompany() && (segments[0] !== 'utilisateurs' || auth.canViewCompanyUsers())
      ? true : router.createUrlTree(['/acces-refuse']);
  }
  const requested = tree.queryParamMap.getAll('company_id');
  if (requested.length > 1 || (requested.length === 1 && (!/^[1-9]\d*$/.test(requested[0])
    || !Number.isSafeInteger(Number(requested[0])) || !(['predictions','data-acquisition'].includes(segments[0])
      ? auth.selectAccessCompany(Number(requested[0])) : auth.selectCompany(Number(requested[0])))))) {
    return router.createUrlTree(['/acces-refuse']);
  }
  const company = ['predictions','data-acquisition'].includes(segments[0]) ? auth.accessCompany() : auth.activeCompany();
  // Admit the existing form with the same reference-read scope. Its fresh server
  // capability selects recording or local validation; this guard grants no write.
  if (segments[0] === 'sensors' && ((segments.length === 2 && segments[1] === 'new')
    || (segments.length === 3 && /^[1-9]\d*$/.test(segments[1]) && segments[2] === 'edit'))
    && (tree.queryParamMap.getAll('preview').length === 0
      || tree.queryParamMap.getAll('preview').length === 1 && tree.queryParamMap.get('preview') === '1')
    && canPreviewSensorForm(auth)) return true;
  if (segments[0] === 'companies' && segments.length === 3 && segments[2] === 'edit'
    && /^[1-9]\d*$/.test(segments[1]) && company?.permissions.includes('companies:read')
    && auth.canUpdateCompany(Number(segments[1]))) return true;
  const permission = WORKSPACE_PERMISSIONS[segments[0]];
  if(segments[0]==='data-acquisition'&&!(['companies:read','assets:read','measurements:read'] as const).every(p=>company?.permissions.includes(p)))return router.createUrlTree(['/acces-refuse']);
  if (segments[0] === 'analytics' && !(['companies:read','assets:read','measurements:read','predictions:read'] as const).every(p=>company?.permissions.includes(p))) return router.createUrlTree(['/acces-refuse']);
  if (['equipment-monitoring', 'alerts', 'predictive-insights'].includes(segments[0]) && !(['assets:read', 'measurements:read', 'predictions:read'] as const)
    .every(p => company?.permissions.includes(p))) return router.createUrlTree(['/acces-refuse']);
  if (company && permission && company.permissions.some(p => p === permission)
    && (segments[0] !== 'predictions' || segments.length === 1)
    && (segments.length === 1 || (segments.length === 2 && /^[1-9]\d*$/.test(segments[1])))) {
    if (segments.length === 1 && !requested.length && segments[0] !== 'companies') {
      tree.queryParams = { ...tree.queryParams, company_id: String(company.companyId) };
      return tree;
    }
    return true;
  }
  return router.createUrlTree(['/acces-refuse']);
};

export const professionalHomeGuard: CanActivateFn = () => {
  const auth = inject(ProfessionalAuthService);
  const company = auth.activeCompany();
  return inject(Router).createUrlTree(!auth.authenticated() ? ['/connexion']
    : company ? ['/entreprises', company.companyId, 'dashboard']
    : auth.accessCompany() ? ['/mes-acces'] : ['/connexion']);
};
