import { ChangeDetectionStrategy, Component, computed, effect, inject, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Subject, catchError, combineLatest, defaultIfEmpty, defer, map, of, startWith, switchMap, timeout, EMPTY, expand, reduce, concatMap, from, distinctUntilChanged } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { monitoringError } from '../equipment-monitoring/monitoring-error';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { formatUtcDateTime } from '../../shared/utils/datetime-display';
import { Capabilities, InsightDetail, InsightPage, InsightsApiService } from './insights-api.service';

import { IconComponent } from '../../shared/ui/icon/icon.component';
import { recommendationStatus, maintenanceStatus } from '../equipment-monitoring/monitoring-display';
import { SensorsApiService } from '../sensors/data-access/sensors-api.service';
import { ReferenceDataApiService } from '../../core/api/reference-data-api.service';

type State = { kind: 'loading' } | { kind: 'error'; message: string }
  | { kind: 'list'; data: InsightPage } | { kind: 'detail'; data: InsightDetail };
const missingResponse: State = { kind: 'error', message: 'Aucune réponse de Predictive Insights. Vous pouvez réessayer.' };

@Component({
  selector: 'app-insights',
  imports: [IconComponent, FormsModule, RouterLink, PageHeaderComponent, LoadingStateComponent, ErrorStateComponent, DashboardKpiCardComponent],
  templateUrl: './insights.component.html',
  styleUrls: ['../equipment-monitoring/monitoring.scss', './insights.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class InsightsComponent {
  private readonly auth = inject(ProfessionalAuthService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly api = inject(InsightsApiService);
  private readonly refresh = new Subject<void>();
  private readonly params = toSignal(this.route.queryParamMap, { requireSync: true });
  readonly equipmentId = toSignal(this.route.paramMap.pipe(map(params => params.get('equipmentId'))));
  readonly company = this.auth.activeCompany;
  readonly companies = computed(() => this.auth.dashboardCompanies().filter(c =>
    ['assets:read', 'measurements:read', 'predictions:read'].every(p => c.permissions.some(permission => permission === p))));
  readonly capabilities: { key: keyof Capabilities; title: string }[] = [
    { key: 'failure_risk', title: 'Risque de panne' }, { key: 'health_score', title: 'Condition observable' },
    { key: 'rul', title: 'Durée de vie utile restante' },
  ];
  readonly time = formatUtcDateTime;
  readonly labels: Record<string, string> = {
    STATISTICAL_DEVIATION: 'Écart statistique observé', NO_DEVIATION_OBSERVED: 'Aucun écart sur les mesures analysées',
    INDETERMINATE: 'Condition indéterminée', NOT_QUALIFIED: 'Non qualifié', DESCRIPTIVE_ONLY: 'Descriptif uniquement',
    PI_ML_06_OPERATIONAL_NO_GO: 'Usage opérationnel non qualifié.',
    PI_ML_07_OBSERVABLE_CONDITION_ONLY: 'Observations et couverture des données uniquement.',
    PI_ML_08_PREDICTIVE_AND_OPERATIONAL_NO_GO: 'Aucune durée ni intervalle opérationnel admissible.',
    NO_MEASUREMENT: 'Mesure indisponible', NO_ADMISSIBLE_WITNESS: 'Données insuffisantes : aucune preuve admissible',
    HISTORICAL_ONLY: 'Preuve historique uniquement', LATEST_MEASUREMENT_ANALYZED: 'Dernière mesure analysée',
    CONTRADICTORY_WITNESSES: 'Témoins contradictoires', UNSUPPORTED_SENSOR: 'Capteur hors périmètre',
    UNUSABLE_TARGET: 'Qualité de la mesure insuffisante', SYNTHETIC: 'Synthétique', SYNTHETIC_SOURCE: 'Source synthétique',
    DECLARED_NON_SYNTHETIC: 'Déclarée non synthétique', UNDETERMINED: 'Provenance indéterminée',
    INDETERMINATE_PROVENANCE: 'Provenance indéterminée', FRESHNESS_NOT_QUALIFIED: 'Fraîcheur non qualifiée',
    HISTORICAL_AVAILABILITY_NOT_ATTESTED: 'Disponibilité historique non attestée',
    PHYSICAL_PROVENANCE_NOT_QUALIFIED: 'Provenance physique non qualifiée', HISTORICAL_TARGET: 'Mesure historique',
    ACTION_REQUIRED: 'Action requise', planned: 'Planifiée', in_progress: 'En cours', completed: 'Terminée',
    cancelled: 'Annulée', good: 'Bonne', suspect: 'Suspecte', bad: 'Mauvaise', estimated: 'Estimée', missing: 'Manquante',
  };
  site = '';
  equipment = '';
  readonly state = toSignal(combineLatest([this.route.queryParamMap, this.route.paramMap, toObservable(this.company),
    this.refresh.pipe(startWith(undefined))]).pipe(switchMap(([query, params, company]) => {
    if (!company) return of<State>({ kind: 'error', message: 'Sélectionnez une entreprise autorisée.' });
    if (query.has('company_id') && query.get('company_id') !== String(company.companyId)) {
      return of<State>({ kind: 'error', message: 'L’entreprise active ne correspond pas à cette page. Sélectionnez à nouveau l’entreprise.' });
    }
    const id = params.get('equipmentId');
    const result = defer(() => id
      ? this.api.detail(company.companyId, Number(id)).pipe(map(data => ({ kind: 'detail', data }) as State))
      : this.api.list(company.companyId, { site_id: query.get('site_id') ?? undefined,
        equipment_id: query.get('equipment_id') ?? undefined, page: query.get('page') ?? '1' })
        .pipe(map(data => ({ kind: 'list', data }) as State)));
    return result.pipe(timeout({ first: 10_000 }), defaultIfEmpty(missingResponse), startWith<State>({ kind: 'loading' }),
      catchError(error => of<State>({ kind: 'error', message: monitoringError(error) })));
  })), { initialValue: { kind: 'loading' } as State });

  recommendationStatus(value: string): string { return recommendationStatus(value); }
  maintenanceStatus(value: string): string { return maintenanceStatus(value); }
  private readonly sensorsApi = inject(SensorsApiService);
  private readonly references = inject(ReferenceDataApiService);
  readonly sensorMetadata = toSignal(toObservable(this.state).pipe(switchMap(state => {
    if (state.kind !== 'detail' || !state.data.observable_condition.sensors.length) return of({ items: [], warning: '' });
    const equipment = state.data.equipment.id;
    return this.sensorsApi.list({ equipment_id: equipment, page: 1, page_size: 100 }).pipe(
      expand(page => page.page < page.pages ? this.sensorsApi.list({ equipment_id: equipment, page: page.page + 1, page_size: 100 }) : EMPTY),
      reduce((items, page) => [...items, ...page.items.filter(sensor => sensor.equipment_id === equipment)], [] as { id: number; name: string; sensor_type: string }[]),
      map(items => ({ items, warning: '' })), timeout({ first: 10000 }),
      catchError(() => of({ items: [], warning: 'Noms et types des capteurs indisponibles.' })),
      startWith({ items: [], warning: '' }));
  })), { initialValue: { items: [] as { id: number; name: string; sensor_type: string }[], warning: '' } });
  private readonly selectedSite = signal('');
  readonly equipmentOptions = toSignal(combineLatest([
    toObservable(this.company), this.route.queryParamMap, this.route.paramMap, toObservable(this.selectedSite),
  ]).pipe(
    map(([company, query, params, site]) => ({
      company: company && (!query.has('company_id') || query.get('company_id') === String(company.companyId))
        && !params.has('equipmentId') ? company.companyId : null,
      site: Number(site) || null,
    })),
    distinctUntilChanged((a, b) => a.company === b.company && a.site === b.site),
    switchMap(scope => {
      const empty = { items: [] as { id: number; name: string }[], loading: false, error: '' };
      if (!scope.company) return of(empty);
      return this.references.getSites(scope.company, { page: 1, page_size: 100 }).pipe(
        expand(page => page.page < page.pages
          ? this.references.getSites(scope.company!, { page: page.page + 1, page_size: 100 }) : EMPTY),
        reduce((sites, page) => [...sites, ...page.items.filter(site => site.company_id === scope.company)],
          [] as { id: number; company_id: number }[]),
        switchMap(sites => from(sites.filter(site => !scope.site || site.id === scope.site)).pipe(
          concatMap(site => this.references.getEquipments(site.id, { page: 1, page_size: 100 }).pipe(
            expand(page => page.page < page.pages
              ? this.references.getEquipments(site.id, { page: page.page + 1, page_size: 100 }) : EMPTY),
            map(page => page.items.filter(equipment => equipment.site_id === site.id)),
          )),
          reduce((items, page) => [...items, ...page], [] as { id: number; name: string }[]),
        )),
        map(items => ({ ...empty, items })),
        timeout({ first: 10000 }),
        catchError(() => of({ ...empty, error: 'Liste des équipements indisponible. Actualisez la page pour réessayer.' })),
        startWith({ ...empty, loading: true }),
      );
    }),
  ), { initialValue: { items: [] as { id: number; name: string }[], loading: false, error: '' } });
  hasSelectedEquipment(): boolean { return this.equipmentOptions().items.some(item => String(item.id) === this.equipment); }
  changeSite(site: string): void {
    this.site = site;
    this.equipment = '';
    this.selectedSite.set(site);
  }
  sensorTitle(id: number): string {
    const sensor = this.sensorMetadata().items.find(s => s.id === id);
    return sensor ? `${sensor.name} · ${sensor.sensor_type}` : `Capteur nº${id}`;
  }
  exclusionGroups(sensor: InsightDetail['observable_condition']['sensors'][number]) {
    const groups = new Map<string, string[]>();
    for (const witness of sensor.evidence.witnesses) {
      for (const reason of witness.operational_exclusions) {
        groups.set(reason, [...(groups.get(reason) ?? []), `${witness.source} nº${witness.id}`]);
      }
    }
    return [...groups].map(([reason, witnesses]) => ({ reason, witnesses: witnesses.join(', ') }));
  }
  constructor() {
    effect(() => {
      const query = this.params();
      this.site = query.get('site_id') ?? '';
      this.selectedSite.set(this.site);
      this.equipment = query.get('equipment_id') ?? '';
    });
  }
  label(code: string): string { return this.labels[code] ?? code; }
  retry(): void { this.refresh.next(); }
  apply(): void {
    void this.router.navigate([], { relativeTo: this.route, queryParams: {
      company_id: this.company()?.companyId, site_id: this.site || undefined,
      equipment_id: this.equipment || undefined, page: 1,
    } });
  }
  reset(): void { this.changeSite(''); this.apply(); }
  page(page: number): void {
    void this.router.navigate([], { relativeTo: this.route, queryParams: { page }, queryParamsHandling: 'merge' });
  }
  changeCompany(id: string): void {
    void this.router.navigate(['/predictive-insights'], { queryParams: { company_id: id } });
  }
  context(data: InsightDetail): { company_id: number; site_id: number; equipment_id: number } {
    return { company_id: data.company_id, site_id: data.equipment.site_id, equipment_id: data.equipment.id };
  }
}
