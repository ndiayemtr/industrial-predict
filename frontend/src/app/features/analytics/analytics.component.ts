import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  effect,
  inject,
  signal,
} from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { FormControl, FormGroup, FormsModule, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { NbButtonModule, NbCardModule } from '@nebular/theme';
import { IconComponent } from '../../shared/ui/icon/icon.component';
import { formatDuration } from '../../shared/utils/duration-display';
import { Subject, catchError, combineLatest, map, of, startWith, switchMap } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { DistributionChartComponent } from '../dashboard/components/distribution-chart/distribution-chart.component';
import { DailyVolumeChartComponent } from '../dashboard/components/daily-volume-chart/daily-volume-chart.component';
import {
  restoreMeasurementBound,
  validateMeasurementPeriodDraft,
} from '../measurements/utils/measurement-period-draft';
import { measurementInstant } from '../measurements/utils/measurement-time';
import { formatUtcDateTime } from '../../shared/utils/datetime-display';
import { monitoringError } from '../equipment-monitoring/monitoring-error';
import { AnalyticsRead, MeanKPI, analyticsPermissions } from './analytics.model';
import { AnalyticsApiService } from './analytics-api.service';
import type { CategoryCount, RatioKPI } from '../dashboard/models/dashboard.model';

type State =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'success'; data: AnalyticsRead };
const number = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 });
@Component({
  selector: 'app-analytics',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    FormsModule,
    ReactiveFormsModule,
    RouterLink,
    NbButtonModule,
    NbCardModule,
    IconComponent,
    PageHeaderComponent,
    LoadingStateComponent,
    ErrorStateComponent,
    DashboardKpiCardComponent,
    DistributionChartComponent,
    DailyVolumeChartComponent,
  ],
  templateUrl: './analytics.component.html',
  styleUrl: './analytics.scss',
})
export class AnalyticsComponent {
  readonly auth = inject(ProfessionalAuthService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly api = inject(AnalyticsApiService);
  private readonly element = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly refresh = new Subject<void>();
  readonly params = toSignal(this.route.queryParamMap, { requireSync: true });
  readonly companies = computed(() =>
    this.auth
      .dashboardCompanies()
      .filter((c) => analyticsPermissions.every((p) => c.permissions.some((v) => v === p))),
  );
  readonly companyLabel = computed(
    () =>
      this.auth.activeCompany()?.displayName?.trim() ||
      `Entreprise nº${this.auth.activeCompany()?.companyId ?? '—'}`,
  );
  filters: Record<string, string> = {};
  readonly start = this.bound();
  readonly end = this.bound();
  private lower = restoreMeasurementBound();
  private upper = restoreMeasurementBound();
  readonly validation = signal('');
  readonly formatTime = formatUtcDateTime;
  readonly sections = [
    ['a', 'Équipements'],
    ['b', 'Alertes'],
    ['c', 'Maintenance'],
    ['d', 'Efficacité'],
    ['e', 'Coûts et arrêts'],
    ['f', 'Qualité des données'],
  ];
  readonly customPeriod = signal(false);
  readonly appliedPreset = computed(() => {
    const p = this.params();
    if (p.get('period_mode') === 'custom' || !p.get('start_time') || !p.get('end_time'))
      return null;
    try {
      const span =
        measurementInstant(p.get('end_time')!) - measurementInstant(p.get('start_time')!);
      return [7, 30, 90].find((days) => span === BigInt(days) * 86400n * 1000000n) ?? null;
    } catch {
      return null;
    }
  });
  readonly formatDuration = formatDuration;
  scrollToSection(key: string) {
    if (!this.sections.some((s) => s[0] === key)) return;
    const section = this.element.nativeElement.querySelector<HTMLElement>('#analytics-' + key);
    if (!section) return;
    section.focus({ preventScroll: true });
    // scrollIntoView follows the real scroll ancestors, including Nebular's .scrollable.
    section.scrollIntoView({ behavior: 'auto', block: 'start', inline: 'nearest' });
  }
  readonly state = toSignal(
    combineLatest([
      this.route.queryParamMap,
      toObservable(this.auth.activeCompany),
      this.refresh.pipe(startWith(undefined)),
    ]).pipe(
      switchMap(([p, c]) => {
        if (!c || !analyticsPermissions.every((k) => c.permissions.some((v) => v === k)))
          return of<State>({ status: 'error', message: 'Accès refusé dans cette entreprise.' });
        if (
          p.get('company_id') !== String(c.companyId) ||
          !p.has('start_time') ||
          !p.has('end_time')
        )
          return of<State>({ status: 'loading' });
        const query = Object.fromEntries(
          ['site_id', 'equipment_id', 'start_time', 'end_time']
            .filter((k) => p.has(k))
            .map((k) => [k, p.get(k)!]),
        );
        return this.api.read(c.companyId, query).pipe(
          map((data) => ({ status: 'success', data }) as State),
          catchError((error) => of<State>({ status: 'error', message: monitoringError(error) })),
          startWith<State>({ status: 'loading' }),
        );
      }),
    ),
    { initialValue: { status: 'loading' } as State },
  );
  constructor() {
    effect(() => {
      const p = this.params(),
        c = this.auth.activeCompany();
      if (c && (!p.has('start_time') || !p.has('end_time'))) {
        this.preset(30);
        return;
      }
      this.filters = { site_id: p.get('site_id') ?? '', equipment_id: p.get('equipment_id') ?? '' };
      this.lower = restoreMeasurementBound(p.get('start_time') ?? undefined);
      this.upper = restoreMeasurementBound(p.get('end_time') ?? undefined);
      this.start.setValue(this.lower.parts);
      this.end.setValue(this.upper.parts);
      this.validation.set('');
      this.customPeriod.set(this.appliedPreset() === null);
    });
  }
  private bound() {
    return new FormGroup({
      date: new FormControl('', { nonNullable: true }),
      time: new FormControl('', { nonNullable: true }),
      fraction: new FormControl('', { nonNullable: true }),
    });
  }
  apply() {
    const invalid = [
      ...this.element.nativeElement.querySelectorAll<HTMLInputElement>('.period-bound input'),
    ]
      .filter((i) => !i.validity.valid)
      .map((i) => i.id.slice('analytics-'.length));
    const result = validateMeasurementPeriodDraft(
      this.start.getRawValue(),
      this.lower,
      this.end.getRawValue(),
      this.upper,
      invalid,
    );
    if (!result.period?.start_time || !result.period.end_time) {
      this.validation.set(result.message || 'Les deux bornes UTC sont obligatoires.');
      return;
    }
    const start = measurementInstant(result.period.start_time),
      end = measurementInstant(result.period.end_time);
    if (
      end - start > 365n * 86400n * 1000000n ||
      end > measurementInstant(new Date().toISOString())
    ) {
      this.validation.set(
        'La période ne doit pas dépasser 365 jours ni se terminer dans le futur.',
      );
      return;
    }
    this.validation.set('');
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: {
        ...this.filters,
        ...result.period,
        period_mode: this.customPeriod() ? 'custom' : null,
        company_id: this.auth.activeCompany()?.companyId,
      },
    });
  }
  preset(days: number, clear = false) {
    const end = new Date(),
      start = new Date(end.getTime() - days * 86400000);
    this.customPeriod.set(false);
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: {
        ...(clear ? {} : this.route.snapshot.queryParams),
        period_mode: null,
        company_id: this.auth.activeCompany()?.companyId,
        start_time: start.toISOString(),
        end_time: end.toISOString(),
      },
    });
  }
  reset() {
    this.filters = {};
    this.preset(30, true);
  }
  companyChanged(raw: string) {
    if (!this.auth.selectCompany(Number(raw))) return;
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: {
        ...this.route.snapshot.queryParams,
        company_id: raw,
        site_id: null,
        equipment_id: null,
      },
    });
  }
  siteChanged() {
    this.filters['equipment_id'] = '';
  }
  retry() {
    this.refresh.next();
  }
  value(value: number | null | undefined) {
    return value == null ? '—' : number.format(value);
  }
  percentage(r: RatioKPI) {
    return r.percentage == null ? '—' : `${this.value(r.percentage)} %`;
  }
  fraction(r: RatioKPI) {
    return `${r.numerator} / ${r.denominator}`;
  }
  duration(m: MeanKPI) {
    return formatDuration(m.value);
  }
  distribution(items: CategoryCount[]) {
    const labels: Record<string, string> = {
      UNAVAILABLE: 'Non renseignée',
      low: 'Basse',
      medium: 'Moyenne',
      high: 'Haute',
      critical: 'Critique',
      preventive: 'Préventive',
      corrective: 'Corrective',
      predictive: 'Prédictive',
      good: 'Bonne (déclarée)',
      suspect: 'Suspecte',
      bad: 'Mauvaise',
      missing: 'Manquante',
      estimated: 'Estimée',
      EFFECTIVE: 'Efficace',
      PARTIALLY_EFFECTIVE: 'Partiellement efficace',
      INEFFECTIVE: 'Inefficace',
      INSUFFICIENT_DATA: 'Données insuffisantes',
      SYNTHETIC: 'Synthétique',
      DECLARED_NON_SYNTHETIC: 'Déclarée non synthétique',
      UNKNOWN: 'Inconnue',
    };
    const tones: Record<string, 'success' | 'warning' | 'danger' | 'info' | 'neutral'> = {
      EFFECTIVE: 'success',
      PARTIALLY_EFFECTIVE: 'warning',
      INEFFECTIVE: 'danger',
      INSUFFICIENT_DATA: 'neutral',
      preventive: 'info',
      corrective: 'warning',
      predictive: 'info',
      low: 'info',
      medium: 'warning',
      high: 'danger',
      critical: 'danger',
    };
    return items.map((i) => ({
      label: labels[i.value] ?? i.value,
      count: i.count,
      tone: tones[i.value] ?? 'neutral',
    }));
  }
  context(equipment?: number) {
    return {
      company_id: this.auth.activeCompany()?.companyId,
      site_id: this.params().get('site_id'),
      equipment_id: equipment ?? this.params().get('equipment_id'),
    };
  }
  maintenanceContext(data: AnalyticsRead) {
    // Carry the validated applied scope, never an unapplied draft or the Analytics dates.
    const scope = data.scope;
    const siteId =
      scope.site_id ??
      data.equipments.find((equipment) => equipment.id === scope.equipment_id)?.site_id ??
      null;
    return {
      company_id: scope.company_id,
      site_id: siteId,
      equipment_id: scope.equipment_id,
    };
  }
  alertContext(equipment?: number) {
    return {
      ...this.context(equipment),
      start_time: this.params().get('start_time'),
      end_time: this.params().get('end_time'),
    };
  }
}
