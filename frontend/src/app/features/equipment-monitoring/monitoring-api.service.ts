import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { EMPTY, catchError, expand, forkJoin, map, of, reduce, switchMap } from 'rxjs';
import { SensorsApiService } from '../sensors/data-access/sensors-api.service';
import { MaintenanceApiService } from '../maintenance/data-access/maintenance-api.service';
import { MonitoringDetail, MonitoringDetailView, MonitoringPage, MonitoringQuery } from './monitoring.model';

@Injectable({ providedIn: 'root' })
export class MonitoringApiService {
  private readonly http = inject(HttpClient);
  private readonly sensors = inject(SensorsApiService);
  private readonly maintenance = inject(MaintenanceApiService);
  private readonly url = '/api/v1/equipment-monitoring';
  list(query: MonitoringQuery) {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== '') params = params.set(key, String(value));
    }
    return this.http.get<MonitoringPage>(this.url, { params });
  }
  detail(company: number, equipment: number) {
    return this.http.get<MonitoringDetail>(`${this.url}/${equipment}`, { params: { company_id: company } });
  }
  detailView(company: number, equipment: number) {
    return this.detail(company, equipment).pipe(switchMap(detail => {
      if (detail.company_id !== company || detail.equipment.id !== equipment) throw new TypeError('Contexte de surveillance incohérent.');
      const sensors = detail.sensors.length ? this.sensors.list({ equipment_id: equipment, page: 1, page_size: 100 }).pipe(
        expand(page => page.page < page.pages && page.page * 100 < detail.sensors.length
          ? this.sensors.list({ equipment_id: equipment, page: page.page + 1, page_size: 100 }) : EMPTY),
        reduce((types, page) => {
          for (const sensor of page.items) {
            if (sensor.equipment_id !== equipment) throw new TypeError('Capteur hors périmètre.');
            if (detail.sensors.some(s => s.id === sensor.id)) types[sensor.id] = sensor.sensor_type;
          }
          return types;
        }, {} as Record<number, string>),
        map(types => ({ types, warning: '' })),
        catchError(() => of({ types: {}, warning: 'Les types des capteurs sont indisponibles. Les mesures restent consultables.' })),
      ) : of({ types: {}, warning: '' });
      const work = detail.interventions.length ? this.maintenance.list({ equipment_id: equipment, page: 1, page_size: 20 }).pipe(
        map(page => ({ dates: Object.fromEntries(page.items.filter(w => detail.interventions.some(i => i.id === w.id))
          .map(w => [w.id, w.created_at])), warning: '' })),
        catchError(() => of({ dates: {}, warning: 'Les dates de création des interventions sont indisponibles. Leurs statuts et liens restent consultables.' })),
      ) : of({ dates: {}, warning: '' });
      return forkJoin({ sensors, work }).pipe(map(({ sensors, work }): MonitoringDetailView => ({ ...detail,
        sensor_types: sensors.types, maintenance_dates: work.dates,
        metadata_warnings: [sensors.warning, work.warning].filter(Boolean) })));
    }));
  }
}
