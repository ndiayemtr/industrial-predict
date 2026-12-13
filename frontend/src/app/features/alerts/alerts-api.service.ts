import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { map } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { AlertPage, parseAlert, parseDetail, parseIndicators } from './alerts.model';

@Injectable({ providedIn: 'root' })
export class AlertsApiService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(ProfessionalAuthService);
  list(company: number, query: Record<string, string>) {
    let params = new HttpParams().set('company_id', company);
    for (const [key, value] of Object.entries(query)) if (value) params = params.set(key, value);
    return this.http.get<AlertPage>('/api/v1/alerts', { params }).pipe(map(a => {
      if (!a || !Array.isArray(a.items) || !Number.isSafeInteger(a.page) || a.page < 1
        || !Number.isSafeInteger(a.page_size) || a.page_size < 1 || a.page_size > 100 || a.items.length > a.page_size
        || a.pages !== Math.ceil(a.total / a.page_size) || !Array.isArray(a.sites) || !Array.isArray(a.equipments) || !Array.isArray(a.severities)) throw new TypeError('Page invalide');
      parseIndicators(a.indicators);
      if (a.total !== a.indicators.total) throw new TypeError('Total incohérent');
      a.items.forEach(item => parseAlert(item, company));
      if (!a.severities.every(v => typeof v === 'string') || [...a.sites, ...a.equipments].some(v => !Number.isSafeInteger(v.id) || v.id < 1 || typeof v.name !== 'string')) throw new TypeError('Périmètre invalide');
      return a;
    }));
  }
  detail(company: number, id: number) {
    return this.http.get<unknown>(`/api/v1/alerts/${id}`, { params: { company_id: company } }).pipe(map(a => parseDetail(a, company, id)));
  }
  indicators(company: number, filters: Record<string, string>) {
    return this.http.get<unknown>('/api/v1/alerts/indicators', { params: { ...filters, company_id: company } }).pipe(map(parseIndicators));
  }
  acknowledge(company: number, id: number) {
    return this.auth.acknowledgeAlert(company, id).pipe(map(a => {
      const detail = parseDetail(a, company, id);
      if (detail.status !== 'ACKNOWLEDGED') throw new TypeError('Acquittement non confirmé');
      return detail;
    }));
  }
}
