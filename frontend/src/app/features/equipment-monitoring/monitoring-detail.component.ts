import { ChangeDetectionStrategy, Component, computed, inject, signal, viewChild } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { NbTabComponent, NbTabsetModule } from '@nebular/theme';
import { Subject, catchError, combineLatest, map, of, startWith, switchMap } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { formatAdministrativeDateTime, formatUtcDateTime } from '../../shared/utils/datetime-display';
import { formatMeasurementUtc } from '../measurements/utils/measurement-time';
import { MonitoringApiService } from './monitoring-api.service';
import { MonitoringDetail, MonitoringDetailView, MonitoringTab, analysisLabels } from './monitoring.model';
import { monitoringError } from './monitoring-error';
import { MonitoringTabsDirective } from './monitoring-tabs.directive';
import { MeasurementHistoryChartComponent } from './measurement-history-chart.component';
import { displayValue, groupAnalysisObservations, maintenancePriority, maintenanceStatus, measurementQuality,
  observedReading, readingRange, recommendationStatus, sensorName, sensorStatus, statisticalFacts } from './monitoring-display';

type State = { status: 'loading' } | { status: 'success'; data: MonitoringDetailView }
  | { status: 'error'; message: string };

@Component({
  selector: 'app-monitoring-detail', standalone: true,
  imports: [RouterLink, NbTabsetModule, MonitoringTabsDirective, MeasurementHistoryChartComponent,
    DashboardKpiCardComponent, PageHeaderComponent, LoadingStateComponent, ErrorStateComponent],
  templateUrl: './monitoring-detail.component.html', styleUrl: './monitoring.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MonitoringDetailComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(MonitoringApiService);
  private readonly auth = inject(ProfessionalAuthService);
  private readonly refresh = new Subject<void>();
  private readonly tabs = viewChild(MonitoringTabsDirective);
  readonly selectedTab = signal<MonitoringTab>('overview');
  label(state: MonitoringDetail['equipment']['analysis_state']): string { return analysisLabels[state]; }
  readonly formatTime = formatMeasurementUtc;
  readonly compactTime = formatUtcDateTime;
  readonly administrativeTime = formatAdministrativeDateTime;
  displayValue(value: number | null | undefined): string { return displayValue(value); }
  sensorStatus(value: string): string { return sensorStatus(value); }
  qualityLabel(value: string): string { return measurementQuality(value); }
  workStatus(value: string): string { return maintenanceStatus(value); }
  workPriority(value: string): string { return maintenancePriority(value); }
  trackingStatus(value: string): string { return recommendationStatus(value); }
  sensorName(data: MonitoringDetail, id: number): string { return sensorName(data, id); }
  observedReading(data: MonitoringDetail, sensor: number, measurement: number) { return observedReading(data, sensor, measurement); }
  range(sensor: MonitoringDetail['sensors'][number]) { return readingRange(sensor); }
  get statisticalFacts() { return statisticalFacts; }
  readonly state = toSignal(combineLatest([this.route.paramMap, toObservable(this.auth.activeCompany),
    this.refresh.pipe(startWith(undefined))]).pipe(switchMap(([params, company]) => {
    const raw = params.get('equipmentId');
    this.selectedTab.set('overview');
    if (!company || !raw || !/^[1-9]\d*$/.test(raw) || !Number.isSafeInteger(Number(raw))) {
      return of<State>({ status: 'error', message: 'Équipement ou entreprise invalide.' });
    }
    return this.api.detailView(company.companyId, Number(raw)).pipe(map(data => ({ status: 'success', data }) as State),
      catchError(error => of<State>({ status: 'error', message: monitoringError(error) })),
      startWith<State>({ status: 'loading' }));
  })), { initialValue: { status: 'loading' } as State });
  readonly observations = computed(() => {
    const state = this.state();
    return state.status === 'success' ? groupAnalysisObservations(state.data.analyses) : [];
  });
  context(data: MonitoringDetail) {
    return { company_id: data.company_id, site_id: data.equipment.site_id, equipment_id: data.equipment.id, page: 1, page_size: 20 };
  }
  recommendationContext(data: MonitoringDetail, id: number) { return { ...this.context(data), r102_id: id }; }
  sensorContext(data: MonitoringDetail, id: number) { return { ...this.context(data), sensor_id: id }; }
  linkedRecommendation(data: MonitoringDetail, maintenance: number) { return data.recommendations.find(r => r.maintenance_id === maintenance); }
  sensorUnit(data: MonitoringDetail, id: number): string { return data.sensors.find(s => s.id === id)?.unit ?? ''; }
  tabChanged(tab: NbTabComponent): void { this.selectedTab.set(tab.tabId as MonitoringTab); }
  showTab(id: MonitoringTab): void { this.tabs()?.activate(id); }
  hasOffset(value: string): boolean { return /(Z|[+-]\d{2}:\d{2})$/.test(value); }
  retry(): void { this.refresh.next(); }
}
