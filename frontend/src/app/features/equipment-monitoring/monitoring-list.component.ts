import { ChangeDetectionStrategy, Component, computed, effect, inject } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Subject, catchError, combineLatest, map, of, startWith, switchMap } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { formatUtcDateTime } from '../../shared/utils/datetime-display';
import { MonitoringApiService } from './monitoring-api.service';
import { MonitoringPage, MonitoringQuery, analysisLabels } from './monitoring.model';
import { monitoringError } from './monitoring-error';
import { displayValue } from './monitoring-display';
import { IconComponent } from '../../shared/ui/icon/icon.component';

type State = { status: 'loading' } | { status: 'success'; data: MonitoringPage }
  | { status: 'error'; message: string };

@Component({
  selector: 'app-monitoring-list', standalone: true,
  imports: [FormsModule, RouterLink, IconComponent, PageHeaderComponent, LoadingStateComponent, ErrorStateComponent, DashboardKpiCardComponent],
  templateUrl: './monitoring-list.component.html', styleUrl: './monitoring.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MonitoringListComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly api = inject(MonitoringApiService);
  readonly auth = inject(ProfessionalAuthService);
  readonly params = toSignal(this.route.queryParamMap, { requireSync: true });
  private readonly refresh = new Subject<void>();
  label(state: MonitoringPage['items'][number]['analysis_state']): string { return analysisLabels[state]; }
  readonly formatTime = formatUtcDateTime;
  displayValue(value: number | null | undefined): string { return displayValue(value); }
  readonly companyLabel = computed(() => {
    const company = this.auth.activeCompany();
    return company?.displayName?.trim() || (company ? `Entreprise nº${company.companyId}` : 'Aucune entreprise sélectionnée');
  });
  readonly sizes = [10, 20, 50, 100];
  search = ''; site = ''; signal = ''; pageSize = '20';
  readonly state = toSignal(combineLatest([this.route.queryParamMap,
    toObservable(this.auth.activeCompany), this.refresh.pipe(startWith(undefined))]).pipe(
    switchMap(([params, company]) => {
      if (!company) return of<State>({ status: 'error', message: 'Sélectionnez une entreprise autorisée.' });
      const query: MonitoringQuery = { company_id: company.companyId,
        page: Number(params.get('page') ?? 1), page_size: Number(params.get('page_size') ?? 20),
        search: params.get('search') || undefined, site_id: params.has('site_id') ? Number(params.get('site_id')) : undefined,
        signal: params.get('signal') || undefined };
      return this.api.list(query).pipe(map(data => ({ status: 'success', data }) as State),
        catchError(error => of<State>({ status: 'error', message: monitoringError(error) })),
        startWith<State>({ status: 'loading' }));
    })), { initialValue: { status: 'loading' } as State });
  constructor() {
    effect(() => {
      const params = this.params();
      this.search = params.get('search') ?? ''; this.site = params.get('site_id') ?? ''; this.signal = params.get('signal') ?? '';
      this.pageSize = params.get('page_size') ?? '20';
    });
  }
  apply(): void {
    void this.router.navigate([], { relativeTo: this.route, queryParams: {
      company_id: this.auth.activeCompany()?.companyId, search: this.search.trim() || undefined,
      site_id: this.site || undefined, signal: this.signal || undefined, page: 1, page_size: this.pageSize } });
  }
  reset(): void { this.search = ''; this.site = ''; this.signal = ''; this.apply(); }
  page(page: number): void {
    void this.router.navigate([], { relativeTo: this.route, queryParams: { page }, queryParamsHandling: 'merge' });
  }
  retry(): void { this.refresh.next(); }
  context() { return { company_id: this.auth.activeCompany()?.companyId }; }
}
