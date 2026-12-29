import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { throwError } from 'rxjs';
import { ProfessionalAuthService } from './professional-auth.service';
import { PROFESSIONAL_AUTH_WINDOW } from './professional-auth.model';

/** Business services keep their existing DTOs. Only the dedicated auth transport sees the bearer. */
export const professionalBusinessInterceptor: HttpInterceptorFn = (request, next) => {
  const browser = inject(PROFESSIONAL_AUTH_WINDOW);
  const origin = browser?.location.origin;
  if (!origin) return next(request);
  const url = new URL(request.urlWithParams, origin);
  const predictionRead = request.method === 'GET' && /^\/api\/v1\/equipments\/[1-9]\d*\/predictions$/.test(url.pathname);
  const analyticsRead = request.method === 'GET' && url.pathname === '/api/v1/analytics';
  const alertRead = request.method === 'GET' && /^\/api\/v1\/alerts(?:\/(?:[1-9]\d*|indicators))?$/.test(url.pathname);
  if (url.origin !== origin || (!analyticsRead && !alertRead && !predictionRead && !/^\/api\/v1\/(companies|sites|equipments|sensors|measurements|maintenance|dashboard|equipment-monitoring|predictive-insights)(\/[^/]+)?$/.test(url.pathname))) {
    return next(request);
  }
  // Readiness is requested while the auth backend is being constructed.
  // Resolve auth only for business requests, avoiding circular admission DI.
  const auth = inject(ProfessionalAuthService);
  if (!auth.localEnabled()) return next(request);
  if (!url.search && (request.method === 'POST' && url.pathname === '/api/v1/sensors'
    || request.method === 'PATCH' && /^\/api\/v1\/sensors\/[1-9]\d*$/.test(url.pathname))) {
    return auth.writeSensor(request.method as 'POST' | 'PATCH', url.pathname, request.body, request.headers.get('If-Match') ?? undefined);
  }
  if (request.method === 'PATCH' && /^\/api\/v1\/companies\/[1-9]\d*$/.test(url.pathname) && !url.search) {
    return auth.updateCompany(Number(url.pathname.split('/').pop()), request.body);
  }
  if (request.method !== 'GET') return throwError(() => new HttpErrorResponse({ status: 403, statusText: 'READ_ONLY_WORKSPACE' }));
  if (url.pathname === '/api/v1/companies') return auth.readCompanyCatalogue(url.pathname + url.search);
  return auth.readBusiness(url.pathname + url.search);
};
