import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  computed,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { IngestionRefusalsComponent } from './ingestion-refusals.component';
import { CsvImportComponent } from './csv-import.component';
import { FormsModule } from '@angular/forms';
import { RouterLink, Router, ActivatedRoute } from '@angular/router';
import { NbButtonModule, NbCardModule, NbCheckboxModule } from '@nebular/theme';
import { A11yModule } from '@angular/cdk/a11y';
import { Observable, Subscription } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { IconComponent } from '../../shared/ui/icon/icon.component';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { formatUtcDateTime } from '../../shared/utils/datetime-display';
import { formatMeasurementValue } from '../measurements/utils/measurement-display';
import { toSignal } from '@angular/core/rxjs-interop';
import { PROFESSIONAL_AUTH_WINDOW } from '../auth/professional-auth.model';
import {
  IngestionApiService,
  Source,
  SourcePage,
  SourceResult,
  Mapping,
  BatchPage,
  ReceiptResult,
  Asset,
  Page,
} from './ingestion-api.service';

type AcquisitionTab = 'sources' | 'history' | 'csv' | 'refusals';

@Component({
  selector: 'app-ingestion',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    FormsModule,
    NgTemplateOutlet,
    CsvImportComponent,
    IngestionRefusalsComponent,
    RouterLink,
    NbButtonModule,
    NbCardModule,
    NbCheckboxModule,
    A11yModule,
    PageHeaderComponent,
    LoadingStateComponent,
    ErrorStateComponent,
    EmptyStateComponent,
    IconComponent,
    DashboardKpiCardComponent,
  ],
  templateUrl: './ingestion.component.html',
  styleUrl: './ingestion.scss',
})
export class IngestionComponent {
  readonly auth = inject(ProfessionalAuthService);
  private readonly api = inject(IngestionApiService);
  private readonly element = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly browser = inject(PROFESSIONAL_AUTH_WINDOW);
  readonly params = toSignal(this.route.queryParamMap, { requireSync: true });
  readonly companies = computed(() =>
    (this.auth.profile()?.companies ?? []).filter((c) =>
      ['companies:read', 'assets:read', 'measurements:read'].every((p) =>
        c.permissions.some((v) => v === p),
      ),
    ),
  );
  private readonly selectedTab = signal<AcquisitionTab | null>(null);
  private readonly capabilityCompany = signal<number | null>(null);
  readonly canRead = computed(() => this.auth.authenticated() && this.auth.backendReady()
    && ['companies:read','assets:read','measurements:read'].every(p => this.auth.accessCompany()?.permissions?.some(v => v === p)));
  readonly allowedTabs = computed<AcquisitionTab[]>(() => {
    if (!this.canRead() || this.capabilityCompany() !== this.auth.accessCompany()?.companyId || !this.sourcePage()) return [];
    return ['sources','history',...(this.canManage() ? ['csv' as const] : []),'refusals'];
  });
  readonly tab = computed<AcquisitionTab | null>(() => {
    const tabs = this.allowedTabs(), selected = this.selectedTab();
    return selected && tabs.includes(selected) ? selected : tabs.includes('csv') ? 'csv' : tabs[0] ?? null;
  });
  readonly tabLabels:Record<AcquisitionTab,string> = {sources:'Sources d’ingestion',history:'Historique des ingestions',csv:'Import CSV',refusals:'Refus d’acquisition'};
  readonly refusalRefresh = signal(0);
  readonly busy = signal(false);
  readonly error = signal('');
  readonly success = signal('');
  readonly token = signal('');
  readonly tokenRevealed = signal(false);
  readonly codeCopied = signal('');
  readonly copied = signal(false);
  readonly sourcePage = signal<SourcePage | null>(null);
  readonly history = signal<BatchPage | null>(null);
  readonly detail = signal<Source | null>(null);
  readonly receipt = signal<ReceiptResult | null>(null);
  readonly sourceChoices = signal<Source[]>([]);
  readonly sourcesMore = signal(false);
  readonly canManage = computed(() => this.canRead()
    && this.capabilityCompany() === this.auth.accessCompany()?.companyId
    && this.sourcePage()?.can_manage === true
    && ['memberships:manage','permissions:manage'].every(p => this.auth.accessCompany()?.permissions?.some(v => v === p)));
  readonly companyLabel = computed(
    () => this.auth.accessCompany()?.displayName || 'Entreprise sélectionnée',
  );
  readonly creating = signal(false);
  readonly creationMode = signal<'API_CSV' | 'CSV_ONLY'>('API_CSV');
  readonly createdCsvSourceId = signal('');
  readonly confirmation = signal<'rotate' | 'revoke' | null>(null);
  readonly formatTime = formatUtcDateTime;
  readonly formatNumber = formatMeasurementValue;
  readonly sites = signal<Asset[]>([]);
  readonly equipments = signal<Asset[]>([]);
  readonly sensors = signal<Asset[]>([]);
  readonly more = signal<Record<string, boolean>>({});
  readonly mapping = signal<Mapping[]>([]);
  linePage = 1;
  search = '';
  sourceFilter = '';
  start = '';
  end = '';
  status = '';
  siteId = '';
  equipmentId = '';
  sensorId = '';
  reference = '';
  name = '';
  origin = 'synthetic_test';
  writePermission = true;
  readPermission = true;
  limits: Record<string, number> = {
    max_rows: 100,
    max_bytes: 65536,
    batches_per_minute: 60,
    max_age_seconds: 2592000,
    future_tolerance_seconds: 30,
    retention_days: 365,
  };
  readonly limitFields = [
    ['max_rows', 'Mesures par lot', 1, 1000],
    ['max_bytes', 'Taille du lot (octets)', 1024, 1048576],
    ['batches_per_minute', 'Lots réussis par minute', 1, 600],
    ['max_age_seconds', 'Retard maximal (secondes)', 1, 315360000],
    ['future_tolerance_seconds', 'Tolérance future (secondes)', 0, 300],
    ['retention_days', 'Conservation minimale (jours)', 1, 3650],
  ] as const;
  private requests = new Subscription();
  private generation = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private revealTimer: ReturnType<typeof setTimeout> | null = null;
  private pending = 0;
  private choicePage = 1;
  private cataloguePages: Record<string, number> = {};
  private focusBefore: HTMLElement | null = null;
  constructor() {
    effect(() => {
      const company = this.auth.accessCompany()?.companyId,
        authenticated = this.auth.authenticated(),
        readable = this.canRead(),
        params = this.params();
      untracked(() => {
        this.generation++;
        this.requests.unsubscribe();
        this.requests = new Subscription();
        this.pending = 0;
        this.busy.set(false);
        this.clearToken();
        this.detail.set(null);
        this.receipt.set(null);
        this.creating.set(false);
        this.confirmation.set(null);
        this.sourcePage.set(null);
        this.capabilityCompany.set(null);
        const requested = params.get('tab');
        this.selectedTab.set(['sources','history','csv','refusals'].includes(requested ?? '') ? requested as AcquisitionTab : null);
        this.history.set(null);
        this.sourceChoices.set([]);
        this.createdCsvSourceId.set('');
        this.mapping.set([]);
        this.sites.set([]);
        this.equipments.set([]);
        this.sensors.set([]);
        this.sourceFilter = '';
        this.error.set('');
        this.success.set('');
        if (company && authenticated && readable) {
          this.loadSources();
          this.loadChoices();
          if (this.selectedTab() === 'history') {
            const source = params.get('source_id'),
              batch = params.get('batch_id');
            if (source && /^[0-9a-f-]{36}$/.test(source)) this.sourceFilter = source;
            this.loadHistory();
            if (batch && /^[0-9a-f-]{36}$/.test(batch)) this.openReceipt(batch);
          }
        }
      });
    });
    effect(() => {
      if (!this.canManage()) untracked(() => {
        this.clearToken(); this.creating.set(false); this.confirmation.set(null);
      });
    });
    inject(DestroyRef).onDestroy(() => {
      this.generation++;
      this.requests.unsubscribe();
      this.clearToken();
    });
  }
  private run<T>(observable: Observable<T>, next: (v: T) => void) {
    const generation = this.generation;
    this.pending++;
    this.busy.set(true);
    this.error.set('');
    const finish = () => {
      if (generation === this.generation) {
        this.pending = Math.max(0, this.pending - 1);
        this.busy.set(this.pending > 0);
      }
    };
    this.requests.add(
      observable.subscribe({
        next: (value) => {
          if (generation === this.generation) next(value);
        },
        error: (e: unknown) => {
          if (generation !== this.generation) return;
          const status = (e as { status?: number })?.status;
          this.error.set(
            status === 403
              ? 'Accès refusé : vos permissions ne permettent pas cette opération.'
              : status === 401
                ? 'Votre session a expiré. Reconnectez-vous.'
                : status === 409
                  ? 'La source a changé ou est révoquée. Actualisez avant de recommencer.'
                  : status === 422
                    ? 'Vérifiez les champs, le mapping et la période.'
                    : 'Le service est indisponible ou le résultat de l’opération n’est pas confirmé. Actualisez avant de recommencer.',
          );
          this.clearToken();
          finish();
        },
        complete: finish,
      }),
    );
  }
  loadSources(page = 1) {
    if (!this.canRead()) return;
    const company = this.auth.accessCompany()!.companyId;
    this.run(
      this.api.call<SourcePage>('sources', { page, page_size: 20, search: this.search }),
      (v) => {this.sourcePage.set(v); this.capabilityCompany.set(company);},
    );
  }
  loadChoices(append = false) {
    if (!append) this.choicePage = 1;
    else this.choicePage++;
    this.run(
      this.api.call<SourcePage>('sources', { page: this.choicePage, page_size: 100 }),
      (v) => {
        this.sourceChoices.set(append ? [...this.sourceChoices(), ...v.items] : v.items);
        this.sourcesMore.set(v.page < v.pages);
      },
    );
  }
  switchTab(tab: AcquisitionTab) {
    if (this.busy() || !this.allowedTabs().includes(tab)) return;
    this.clearToken();
    this.selectedTab.set(tab);
    this.confirmation.set(null);
    this.error.set('');
    this.success.set('');
    if (tab === 'history') this.loadHistory();
  }
  tabKey(event: KeyboardEvent) {
    if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) {
      event.preventDefault();
      const tabs = this.allowedTabs();
      if (!tabs.length) return;
      const current = tabs.indexOf(this.tab()!);
      const tab =
        tabs[
          event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? tabs.length - 1
              : (current + (event.key === 'ArrowLeft' ? tabs.length - 1 : 1)) % tabs.length
        ];
      this.switchTab(tab);
      this.focus('tab-' + this.tab());
    }
  }
  refresh() {
    this.clearToken();
    if (!this.allowedTabs().length) {this.loadSources(); return;}
    if (this.tab() === 'sources') {
      const detail = this.detail();
      this.loadSources(this.sourcePage()?.page ?? 1);
      if (detail) this.open(detail);
    } else if (this.tab() === 'history') this.loadHistory(this.history()?.page ?? 1);
    else {this.loadChoices(); if (this.tab() === 'refusals') this.refusalRefresh.update(v => v+1);}
  }
  sensorLabels(source: Source) {
    return (
      source.mapping
        .map((m) => m.sensor_name)
        .slice(0, 2)
        .join(', ') + (source.mapping.length > 2 ? '…' : '')
    );
  }
  companyChanged(value: string) {
    this.clearToken();
    if (this.auth.selectAccessCompany(Number(value)))
      void this.router.navigate([], {
        relativeTo: this.route,
        queryParams: { company_id: Number(value), batch_id: null, source_id: null },
        queryParamsHandling: 'merge',
      });
  }
  open(source: Source) {
    this.clearToken();
    this.receipt.set(null);
    this.creating.set(false);
    this.run(this.api.call<SourceResult>('sources/' + source.id), (v) => {
      this.detail.set(v.source);
      this.focus('source-heading');
    });
  }
  newSource() {
    if (!this.canManage() || this.busy()) return;
    this.creationMode.set(this.tab() === 'csv' ? 'CSV_ONLY' : 'API_CSV');
    this.clearToken();
    this.detail.set(null);
    this.mapping.set([]);
    this.name = '';
    this.origin = 'synthetic_test';
    this.siteId = '';
    this.equipmentId = '';
    this.sensorId = '';
    this.reference = '';
    this.writePermission = true;
    this.readPermission = true;
    this.equipments.set([]);
    this.sensors.set([]);
    this.creating.set(true);
    this.loadCatalogue('sites');
    this.focus('create-heading');
  }
  cancelCreate() {
    this.clearToken();
    this.creating.set(false);
    this.mapping.set([]);
  }
  loadCatalogue(kind: 'sites' | 'equipments' | 'sensors', append = false) {
    const page = append ? (this.cataloguePages[kind] || 1) + 1 : 1;
    this.cataloguePages[kind] = page;
    const query: Record<string, string | number> = { kind, page, page_size: 50 };
    if (kind === 'equipments') query['site_id'] = this.siteId;
    if (kind === 'sensors') query['equipment_id'] = this.equipmentId;
    this.run(this.api.call<Page<Asset>>('catalogue', query), (v) => {
      const target =
        kind === 'sites' ? this.sites : kind === 'equipments' ? this.equipments : this.sensors;
      target.set(append ? [...target(), ...v.items] : v.items);
      this.more.update((m) => ({ ...m, [kind]: v.page < v.pages }));
    });
  }
  siteChanged() {
    this.equipmentId = '';
    this.sensorId = '';
    this.equipments.set([]);
    this.sensors.set([]);
    if (this.siteId) this.loadCatalogue('equipments');
  }
  equipmentChanged() {
    this.sensorId = '';
    this.sensors.set([]);
    if (this.equipmentId) this.loadCatalogue('sensors');
  }
  addMapping() {
    const sensor = this.sensors().find((s) => s.id === Number(this.sensorId)),
      equipment = this.equipments().find((e) => e.id === Number(this.equipmentId)),
      site = this.sites().find((s) => s.id === Number(this.siteId));
    if (
      !sensor ||
      !equipment ||
      !site ||
      sensor.status !== 'active' ||
      !sensor.unit ||
      !/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,99}$/.test(this.reference) ||
      this.mapping().some((m) => m.sensor_ref === this.reference) ||
      this.mapping().length >= 100
    ) {
      this.error.set(
        'Choisissez un capteur actif et une référence externe unique (lettres, chiffres, tirets, points ou deux-points).',
      );
      return;
    }
    this.mapping.update((items) => [
      ...items,
      {
        sensor_ref: this.reference,
        sensor_id: sensor.id,
        sensor_name: sensor.name,
        unit: sensor.unit!,
        site_id: site.id,
        site_name: site.name,
        equipment_id: equipment.id,
        equipment_name: equipment.name,
      },
    ]);
    this.reference = '';
    this.error.set('');
  }
  removeMapping(ref: string) {
    this.mapping.update((items) => items.filter((m) => m.sensor_ref !== ref));
  }
  create() {
    if (this.busy() || !this.canManage()) return;
    if (
      !this.name.trim() ||
      this.name.trim().length > 150 ||
      !this.mapping().length ||
      (this.creationMode() === 'API_CSV' && !this.writePermission && !this.readPermission)
    ) {
      this.error.set(this.creationMode() === 'CSV_ONLY'
        ? 'Renseignez un nom et au moins un capteur autorisé.'
        : 'Renseignez un nom, au moins un capteur et une permission technique.');
      return;
    }
    for (const [key, , min, max] of this.limitFields)
      if (!Number.isInteger(this.limits[key]) || this.limits[key] < min || this.limits[key] > max) {
        this.error.set('Vérifiez les limites de la source.');
        return;
      }
    const mapping = Object.fromEntries(
      this.mapping().map((m) => [m.sensor_ref, { sensor_id: m.sensor_id, unit: m.unit }]),
    );
    const permissions = this.creationMode() === 'CSV_ONLY' ? [] : [
      ...(this.writePermission ? ['measurements:ingest'] : []),
      ...(this.readPermission ? ['ingestion:read'] : []),
    ];
    this.run(
      this.api.call<SourceResult>(
        'sources',
        {},
        {
          company_id: this.auth.accessCompany()!.companyId,
          name: this.name.trim(),
          data_origin: this.origin,
          mapping,
          permissions,
          access_mode: this.creationMode(),
          ...this.limits,
        },
      ),
      (v) => {
        this.creating.set(false);
        this.detail.set(this.tab() === 'csv' ? null : v.source);
        this.showToken(v.token);
        this.success.set(v.source.access_mode === 'CSV_ONLY'
          ? 'Source CSV créée, sans identité technique ni jeton API.'
          : 'Source créée. Enregistrez maintenant le jeton : il ne sera plus consultable ensuite.');
        if (this.tab() === 'csv') {
          this.sourceChoices.update(items => [v.source, ...items.filter(s => s.id !== v.source.id)]);
          this.createdCsvSourceId.set(v.source.id);
        }
        this.loadSources();
        this.loadChoices();
        this.focus(this.tab() === 'csv' ? 'csv-source' : v.token ? 'token-heading' : 'source-heading');
      },
    );
  }
  ask(action: 'rotate' | 'revoke') {
    this.clearToken();
    this.focusBefore = document.activeElement as HTMLElement;
    this.confirmation.set(action);
    this.focus('confirm-cancel');
  }
  cancelConfirmation() {
    this.confirmation.set(null);
    // Wait until Angular removes inert from the background before restoring focus.
    const previous = this.focusBefore;
    setTimeout(() => previous?.focus());
  }
  act() {
    const source = this.detail(),
      action = this.confirmation();
    if (!source || !action || this.busy() || !this.canManage() ||
        action === 'rotate' && source.access_mode === 'CSV_ONLY') return;
    this.confirmation.set(null);
    this.run(
      this.api.call<SourceResult>(
        'sources/' + source.id + '/' + action,
        {},
        { expected_version: source.version, confirmed: true },
      ),
      (v) => {
        this.detail.set(v.source);
        this.showToken(v.token);
        this.success.set(
          action === 'rotate'
            ? 'Jeton renouvelé. L’ancien jeton est immédiatement inutilisable.'
            : 'Source révoquée. Les mesures et les reçus sont conservés.',
        );
        this.loadSources();
        this.loadChoices();
        this.focus(v.token ? 'token-heading' : 'source-heading');
      },
    );
  }
  private showToken(token?: string) {
    this.clearToken();
    if (token) {
      this.token.set(token);
      this.timer = setTimeout(() => this.clearToken(), 60000);
    }
  }
  clearToken() {
    this.concealToken();
    this.token.set('');
    this.copied.set(false);
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
  }
  async copyToken() {
    const value = this.token();
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      if (this.token() === value) this.copied.set(true);
    } catch {
      this.error.set(
        'Copie indisponible. Révélez temporairement le jeton pour le copier manuellement.',
      );
    }
  }
  loadHistory(page = 1) {
    const query: Record<string, string | number> = {
      page,
      page_size: 20,
      source_id: this.sourceFilter,
      status: this.status,
    };
    for (const [key, value] of [
      ['start_time', this.start],
      ['end_time', this.end],
    ])
      if (value) {
        const stamp = new Date(value + 'Z');
        if (!Number.isFinite(stamp.getTime())) {
          this.error.set('Période UTC invalide.');
          return;
        }
        query[key] = stamp.toISOString();
      }
    this.receipt.set(null);
    this.run(this.api.call<BatchPage>('batches', query), (v) => this.history.set(v));
  }
  openReceipt(id: string) {
    this.clearToken();
    this.linePage = 1;
    this.run(this.api.call<ReceiptResult>('batches/' + id), (v) => {
      this.receipt.set(v);
      this.focus('receipt-heading');
    });
  }
  readonly visibleLines = computed(() => this.receipt()?.receipt.lines ?? []);
  get receiptLines() {
    return this.visibleLines().slice((this.linePage - 1) * 20, this.linePage * 20);
  }
  lineEnd() {
    return Math.min(this.linePage * 20, this.visibleLines().length);
  }
  measurementQuery(line: import('./ingestion-api.service').ReceiptLine) {
    return {
      company_id: this.auth.accessCompany()?.companyId,
      site_id: line.context?.site_id,
      equipment_id: line.context?.equipment_id,
      sensor_id: line.sensor_id,
    };
  }
  example(source: Source) {
    const m = source.mapping[0];
    return JSON.stringify(
      {
        schema_version: 'ingestion-v1',
        batch_key: 'lot-exemple-001',
        events: [
          {
            event_id: 'evenement-exemple-001',
            sensor_ref: m?.sensor_ref ?? 'reference-capteur',
            observed_at: '2026-12-22T12:00:00.000000Z',
            value: 42.125,
            unit: m?.unit ?? 'unité',
            quality: 'suspect',
          },
        ],
      },
      null,
      2,
    );
  }
  quality(value: string) {
    return (
      (
        {
          good: 'Bonne',
          suspect: 'Suspecte',
          bad: 'Mauvaise',
          missing: 'Manquante',
          estimated: 'Estimée',
        } as Record<string, string>
      )[value] ?? value
    );
  }
  revealToken() {
    if (!this.token()) return;
    this.concealToken();
    this.tokenRevealed.set(true);
    this.revealTimer = setTimeout(() => this.concealToken(), 10000);
  }
  concealToken() {
    this.tokenRevealed.set(false);
    if (this.revealTimer) clearTimeout(this.revealTimer);
    this.revealTimer = null;
  }
  endpoint(receipt = false) {
    return (
      (this.browser?.location.origin ?? '') +
      '/api/v1/ingestion/batches' +
      (receipt ? '/IDENTIFIANT_DU_LOT' : '')
    );
  }
  async copyConnection(kind: 'post' | 'get' | 'json', source: Source) {
    if (source.state === 'REVOKED') return;
    const value = kind === 'json' ? this.example(source) : this.endpoint(kind === 'get');
    try {
      await navigator.clipboard.writeText(value);
      this.codeCopied.set(kind);
    } catch {
      this.error.set(
        'Copie indisponible. Sélectionnez le texte d’exemple pour le copier manuellement.',
      );
    }
  }
  friendlyLimit(key: string, value: number) {
    if (!Number.isSafeInteger(value) || value < 0) return 'Valeur invalide';
    const number = (v: number) =>
      new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }).format(v);
    if (key === 'max_bytes') {
      const k = Math.floor(value / 1024),
        b = value % 1024;
      return [k ? number(k) + ' Kio' : '', b || !k ? number(b) + ' octet' + (b > 1 ? 's' : '') : '']
        .filter(Boolean)
        .join(' + ');
    }
    if (key === 'max_age_seconds' || key === 'future_tolerance_seconds') {
      let rest = value;
      const parts: string[] = [];
      for (const [size, label] of [
        [86400, 'jour'],
        [3600, 'heure'],
        [60, 'minute'],
        [1, 'seconde'],
      ] as const) {
        const count = Math.floor(rest / size);
        rest %= size;
        if (count) parts.push(number(count) + ' ' + label + (count > 1 ? 's' : ''));
      }
      return parts.join(' ') || '0 seconde';
    }
    if (key === 'retention_days') return number(value) + ' jour' + (value > 1 ? 's' : '');
    return number(value) + (key === 'max_rows' ? ' mesure(s) par lot' : ' lot(s) par minute');
  }
  private focus(id: string) {
    setTimeout(() => this.element.nativeElement.querySelector<HTMLElement>('#' + id)?.focus());
  }
}
