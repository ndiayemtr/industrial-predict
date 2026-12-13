import { KeyValuePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, effect, inject, ElementRef, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { FormControl, FormGroup, ReactiveFormsModule, FormsModule } from '@angular/forms';
import { NbCardModule } from '@nebular/theme';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Subject, catchError, combineLatest, map, of, startWith, switchMap } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { IconComponent } from '../../shared/ui/icon/icon.component';
import { formatUtcDateTime } from '../../shared/utils/datetime-display';
import { restoreMeasurementBound, validateMeasurementPeriodDraft } from '../measurements/utils/measurement-period-draft';
import { proofCount } from './alerts-presentation';
import { monitoringError } from '../equipment-monitoring/monitoring-error';
import { AlertBadgeComponent } from './alert-badge.component';
import { AlertPage, severityLabel } from './alerts.model';
import { AlertsApiService } from './alerts-api.service';

type State = { status: 'loading' } | { status: 'error'; message: string } | { status: 'success'; data: AlertPage };
const keys = ['search', 'site_id', 'equipment_id', 'severity', 'status', 'start_time', 'end_time', 'sort', 'page', 'page_size'];
@Component({ selector: 'app-alerts-list', standalone: true, changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [KeyValuePipe, NbCardModule, FormsModule, ReactiveFormsModule, RouterLink, PageHeaderComponent, LoadingStateComponent, ErrorStateComponent, DashboardKpiCardComponent, IconComponent, AlertBadgeComponent],
  templateUrl: './alerts-list.component.html', styleUrl: './alerts.scss' })
export class AlertsListComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly api = inject(AlertsApiService);
  readonly auth = inject(ProfessionalAuthService);
  private readonly refresh = new Subject<void>();
  readonly params = toSignal(this.route.queryParamMap, { requireSync: true });
  readonly companyLabel = computed(() => this.auth.activeCompany()?.displayName?.trim() || `Entreprise nº${this.auth.activeCompany()?.companyId ?? '—'}`);
  private readonly element = inject<ElementRef<HTMLElement>>(ElementRef);
  readonly start = this.boundForm();
  readonly end = this.boundForm();
  private startBaseline = restoreMeasurementBound();
  private endBaseline = restoreMeasurementBound();
  readonly periodError = signal('');
  readonly fieldErrors = signal<Readonly<Record<string, string>>>({});
  readonly proofCount = proofCount;
  private boundForm() { return new FormGroup({ date: new FormControl('', { nonNullable: true }), time: new FormControl('', { nonNullable: true }), fraction: new FormControl('', { nonNullable: true }) }); }
  private restorePeriod(start?: string, end?: string) {
    this.startBaseline = restoreMeasurementBound(start); this.endBaseline = restoreMeasurementBound(end);
    this.start.setValue(this.startBaseline.parts); this.end.setValue(this.endBaseline.parts);
    this.periodError.set(''); this.fieldErrors.set({});
  }
  filters: Record<string, string> = {};
  readonly state = toSignal(combineLatest([this.route.queryParamMap, toObservable(this.auth.activeCompany), this.refresh.pipe(startWith(undefined))]).pipe(
    switchMap(([params, company]) => !company ? of<State>({ status: 'error', message: 'Sélectionnez une entreprise autorisée.' })
      : this.api.list(company.companyId, Object.fromEntries(keys.filter(k => params.has(k)).map(k => [k, params.get(k)!]))).pipe(
        map(data => ({ status: 'success', data }) as State), catchError(error => of<State>({ status: 'error', message: monitoringError(error) })), startWith<State>({ status: 'loading' })))), { initialValue: { status: 'loading' } as State });
  constructor() { effect(() => { const p = this.params(); this.restorePeriod(p.get('start_time') ?? undefined, p.get('end_time') ?? undefined); this.filters = Object.fromEntries(keys.map(k => [k, p.get(k) ?? (k === 'sort' ? 'detected_desc' : k === 'page_size' ? '20' : '')])); }); }
  apply() {
    const invalid = [...this.element.nativeElement.querySelectorAll<HTMLInputElement>('.period-bound input')].filter(input => !input.validity.valid).map(input => input.id.slice('alerts-'.length));
    const result = validateMeasurementPeriodDraft(this.start.getRawValue(), this.startBaseline, this.end.getRawValue(), this.endBaseline, invalid);
    this.periodError.set(result.message); this.fieldErrors.set(result.fieldErrors);
    if (!result.period) return;
    void this.router.navigate([], { relativeTo: this.route, queryParams: { ...this.filters, ...result.period, company_id: this.auth.activeCompany()?.companyId, page: 1 } });
  }
  reset() { this.restorePeriod(); this.filters = { sort: 'detected_desc', page_size: '20' }; this.apply(); }
  page(page: number) { void this.router.navigate([], { relativeTo: this.route, queryParams: { page }, queryParamsHandling: 'merge' }); }
  retry() { this.refresh.next(); }
  context() { return { ...Object.fromEntries(keys.filter(k => this.params().has(k)).map(k => [k, this.params().get(k)])), company_id: this.auth.activeCompany()?.companyId }; }
  formatTime(value: string) { return formatUtcDateTime(value); }
  severity(value: string | null) { return severityLabel(value); }
  siteChanged() { this.filters['equipment_id'] = ''; }
}
