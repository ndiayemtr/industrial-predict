import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { ProfessionalAuthService } from './professional-auth.service';

export const professionalDashboardGuard: CanActivateFn = route => {
  const auth = inject(ProfessionalAuthService);
  const id = route.paramMap.get('companyId');
  return auth.backendReady() && auth.authenticated() && id !== null && /^[1-9]\d*$/.test(id)
    && Number.isSafeInteger(Number(id)) && auth.dashboardCompanies().some(c => c.companyId === Number(id))
    ? true : inject(Router).createUrlTree(['/connexion']);
};
