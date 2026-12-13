import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { JsonPipe } from '@angular/common';
import { NbCardModule } from '@nebular/theme';
import { Subject, catchError, combineLatest, finalize, map, of, startWith, switchMap } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { PageHeaderComponent } from '../../shared/components/page-header/page-header.component';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { formatUtcDateTime } from '../../shared/utils/datetime-display';
import { alertProofFacts, alertSummary, formatAlertNumber, proofCount } from './alerts-presentation';
import { monitoringError } from '../equipment-monitoring/monitoring-error';
import { AlertsApiService } from './alerts-api.service';
import { AlertDetail, alertReadPermissions } from './alerts.model';
import { AlertBadgeComponent } from './alert-badge.component';

type State = { status: 'loading' } | { status: 'error'; message: string } | { status: 'success'; data: AlertDetail };
@Component({ selector: 'app-alert-detail', standalone: true, changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [NbCardModule, RouterLink, JsonPipe, PageHeaderComponent, LoadingStateComponent, ErrorStateComponent, AlertBadgeComponent],
  templateUrl: './alert-detail.component.html', styleUrl: './alerts.scss' })
export class AlertDetailComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(AlertsApiService);
  readonly auth = inject(ProfessionalAuthService);
  private readonly refresh = new Subject<void>();
  private readonly destroy = takeUntilDestroyed();
  readonly busy = signal(false);
  readonly confirmation = signal(false);
  readonly feedback = signal('');
  readonly error = signal('');
  readonly canAcknowledge = computed(() => [...alertReadPermissions, 'maintenance:write'].every(p => this.auth.activeCompany()?.permissions.some(v => v === p)));
  readonly state = toSignal(combineLatest([this.route.paramMap, toObservable(this.auth.activeCompany), this.refresh.pipe(startWith(undefined))]).pipe(
    switchMap(([params, company]) => {
      this.confirmation.set(false); this.feedback.set(''); this.error.set('');
      const id = Number(params.get('alertId'));
      if (!company || !/^[1-9]\d*$/.test(params.get('alertId') ?? '') || !Number.isSafeInteger(id)) return of<State>({ status: 'error', message: 'Alerte ou entreprise invalide.' });
      return this.api.detail(company.companyId, id).pipe(
        map(data => ({ status: 'success', data }) as State), catchError(error => of<State>({ status: 'error', message: monitoringError(error) })), startWith<State>({ status: 'loading' }));
    })), { initialValue: { status: 'loading' } as State });
  retry() { this.refresh.next(); }
  backContext() { return { ...this.route.snapshot.queryParams, company_id: this.auth.activeCompany()?.companyId }; }
  context(a: AlertDetail) { return { company_id: a.company_id, site_id: a.site_id, equipment_id: a.equipment_id, page: 1, page_size: 20 }; }
  recommendationContext(a: AlertDetail, id: number) { return { ...this.context(a), r102_id: id }; }
  formatTime(value: string | null) { return value ? formatUtcDateTime(value) : 'Non disponible'; }
  value(n: number) { return formatAlertNumber(n); }
  synthetic(evidence: Record<string, unknown>): string {
    const provenance = evidence['provenance'] as Record<string, unknown> | undefined;
    const value = evidence['synthetic'] ?? provenance?.['synthetic'];
    return value === true ? 'Données synthétiques / qualification' : value === false ? 'Provenance déclarée non synthétique' : 'Provenance synthétique non renseignée';
  }
  readonly proofCount = proofCount;
  readonly proofFacts = alertProofFacts;
  readonly summary = alertSummary;
  explanation(evidence: Record<string, unknown>): string {
    const recommendation = evidence['recommendation'] as Record<string, unknown> | undefined;
    const value = recommendation?.['explanation'] ?? evidence['reason'];
    return typeof value === 'string' ? value : 'Aucune explication enregistrée disponible.';
  }
  acknowledge() {
    const current = this.state();
    if (current.status !== 'success' || !this.canAcknowledge() || !this.confirmation() || this.busy() || current.data.status !== 'NEW') return;
    const a = current.data, company = this.auth.activeCompany()?.companyId;
    if (company !== a.company_id) return;
    this.busy.set(true); this.error.set(''); this.feedback.set('');
    this.api.acknowledge(company, a.id).pipe(this.destroy, finalize(() => this.busy.set(false))).subscribe({
      next: () => {
        this.refresh.next();
        this.feedback.set('Acquittement enregistré par le serveur. La liste sera actualisée à votre retour.');
      },
      error: error => this.error.set(error?.status === 409 ? 'Acquittement en concurrence : actualisez le dossier avant de réessayer.'
        : error?.status === 403 ? 'Acquittement refusé : vérifiez vos droits et l’entreprise active.' : 'Confirmation indisponible. Actualisez le dossier pour vérifier son état avant toute nouvelle tentative.'),
    });
  }
}
