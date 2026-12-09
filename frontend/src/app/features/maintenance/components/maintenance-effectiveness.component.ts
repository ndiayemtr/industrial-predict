import { ChangeDetectionStrategy, Component, OnDestroy, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { DecimalPipe, JsonPipe, PercentPipe } from '@angular/common';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { forkJoin, Subscription } from 'rxjs';
import { NbToastrService } from '@nebular/theme';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { MaintenanceRead } from '../models/maintenance.model';
import { EffectivenessPage, EffectivenessView } from '../models/maintenance-effectiveness.model';
import { ExecutionView } from '../models/maintenance-execution.model';
import { maintenanceTime } from '../utils/maintenance-presentation';
import { MaintenanceBadgeComponent } from './maintenance-badge.component';
import { IconComponent } from '../../../shared/ui/icon/icon.component';
import { UserIdentityPipe } from '../../../shared/identity/user-identity.pipe';
import { LoadingStateComponent } from '../../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';

@Component({
  selector: 'app-maintenance-effectiveness', standalone: true,
  imports: [ReactiveFormsModule, DecimalPipe, JsonPipe, PercentPipe, MaintenanceBadgeComponent, IconComponent,
    UserIdentityPipe, LoadingStateComponent, ErrorStateComponent],
  templateUrl: './maintenance-effectiveness.component.html', styleUrl: './maintenance-effectiveness.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MaintenanceEffectivenessComponent implements OnDestroy {
  private readonly auth = inject(ProfessionalAuthService);
  private readonly toast = inject(NbToastrService);
  readonly maintenance = input.required<MaintenanceRead>();
  readonly companyId = input.required<number>();
  readonly readable = computed(() => this.auth.canReadEffectiveness(this.companyId()));
  readonly writable = computed(() => this.auth.canEvaluateEffectiveness(this.companyId()));
  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly notice = signal('');
  readonly history = signal<EffectivenessPage | null>(null);
  readonly latest = signal<EffectivenessView | null>(null);
  // Sequences start at 1, cannot be deleted, and are allocated contiguously by
  // the R102.5 contract. The first page's highest sequence is the known total.
  readonly total = signal<number | null>(null);
  readonly openId = signal<number | null>(null);
  readonly selected = signal<EffectivenessView | null>(null);
  readonly detailLoading = signal(false);
  readonly detailError = signal('');
  readonly execution = signal<ExecutionView | null>(null);
  readonly time = maintenanceTime;
  readonly form = new FormGroup({
    before: new FormControl(72, { nonNullable: true, validators: [Validators.required, Validators.min(1), Validators.max(720), Validators.pattern(/^\d+$/)] }),
    after: new FormControl(72, { nonNullable: true, validators: [Validators.required, Validators.min(1), Validators.max(720), Validators.pattern(/^\d+$/)] }),
  });
  private requests = new Subscription();
  private detailRequest: Subscription | null = null;
  private epoch = 0;
  private detailEpoch = 0;

  constructor() {
    effect(() => {
      this.maintenance(); this.companyId(); this.readable(); this.writable();
      untracked(() => {
        ++this.epoch; this.requests.unsubscribe(); this.requests = new Subscription();
        this.closeDetail(); this.history.set(null); this.latest.set(null); this.total.set(null);
        this.execution.set(null); this.loading.set(false); this.saving.set(false);
        this.error.set(''); this.notice.set(''); this.form.reset();
        if (this.readable()) this.load();
      });
    });
  }

  load(page = this.history()?.page ?? 1, openAfterLoad: number | null = null): void {
    if (!this.readable() || this.loading() || this.saving()) return;
    const epoch = this.epoch;
    this.closeDetail(); this.loading.set(true); this.error.set('');
    this.requests.add(forkJoin({
      history: this.auth.maintenanceEffectiveness(this.companyId(), this.maintenance().id, { kind: 'history', page }),
      execution: this.auth.maintenanceExecution(this.companyId(), this.maintenance().id, { kind: 'read' }),
    }).subscribe({
      next: ({ history, execution }) => {
        if (epoch !== this.epoch) return;
        this.loading.set(false);
        if (!('items' in history) || !('events' in execution) || execution.company_id !== this.companyId()
          || execution.maintenance_id !== this.maintenance().id || execution.equipment_id !== this.maintenance().equipment_id
          || history.items.some(v => !this.matchesContext(v))) {
          this.error.set('Réponse incohérente. Rechargez la fiche.'); return;
        }
        this.history.set(history); this.execution.set(execution);
        if (page === 1) {
          this.latest.set(history.items[0] ?? null);
          this.total.set(history.items[0]?.sequence ?? 0);
        }
        if (openAfterLoad !== null && history.items.some(v => v.id === openAfterLoad)) this.detail(openAfterLoad);
      },
      error: e => { if (epoch === this.epoch) { this.loading.set(false); this.error.set(this.message(e)); } },
    }));
  }

  evaluate(): void {
    const execution = this.execution();
    if (!this.writable() || !execution || execution.status !== 'completed' || this.maintenance().status !== 'completed'
      || this.loading() || this.saving() || this.form.invalid) return;
    const epoch = this.epoch;
    this.closeDetail(); this.saving.set(true); this.error.set(''); this.notice.set('');
    this.requests.add(this.auth.maintenanceEffectiveness(this.companyId(), this.maintenance().id, {
      kind: 'evaluate', body: { expected_version: execution.version, before_hours: this.form.controls.before.value, after_hours: this.form.controls.after.value },
    }).subscribe({
      next: v => {
        if (epoch !== this.epoch) return;
        this.saving.set(false);
        if ('items' in v || !this.matchesContext(v)) {
          this.error.set('Évaluation non confirmée. Actualisez l’historique avant toute nouvelle demande.'); return;
        }
        this.latest.set(v); this.total.set(v.sequence);
        if (v.outcome === 'INSUFFICIENT_DATA') {
          this.notice.set(`Évaluation n°${v.sequence} enregistrée : données insuffisantes pour conclure sur l’efficacité physique. Consultez ses limites dans l’historique.`);
        } else {
          this.toast.success(`Évaluation n°${v.sequence} enregistrée.`, 'Résultat observé enregistré');
        }
        this.load(1, v.id);
      },
      error: e => { if (epoch === this.epoch) { this.saving.set(false); this.error.set(this.message(e)); } },
    }));
  }

  detail(id: number): void {
    if (!this.readable() || this.loading() || this.saving()) return;
    const item = this.history()?.items.find(v => v.id === id);
    if (!item) return;
    this.closeDetail(); this.openId.set(id); this.detailLoading.set(true);
    const epoch = this.epoch, detailEpoch = this.detailEpoch;
    this.detailRequest = this.auth.maintenanceEffectiveness(this.companyId(), this.maintenance().id, { kind: 'detail', id }).subscribe({
      next: v => {
        if (epoch !== this.epoch || detailEpoch !== this.detailEpoch) return;
        this.detailLoading.set(false);
        if ('items' in v || v.id !== id || !this.matchesContext(v)) {
          this.detailError.set('Le détail reçu ne correspond pas à cette évaluation.'); return;
        }
        this.selected.set(v);
      },
      error: e => { if (epoch === this.epoch && detailEpoch === this.detailEpoch) { this.detailLoading.set(false); this.detailError.set(this.message(e)); } },
    });
  }

  closeDetail(focusTarget?: HTMLButtonElement): void {
    ++this.detailEpoch; this.detailRequest?.unsubscribe(); this.detailRequest = null;
    this.openId.set(null); this.selected.set(null); this.detailLoading.set(false); this.detailError.set('');
    focusTarget?.focus();
  }

  private matchesContext(v: EffectivenessView): boolean {
    return v.company_id === this.companyId() && v.maintenance_id === this.maintenance().id && v.equipment_id === this.maintenance().equipment_id;
  }

  limitation(reason: string): string {
    const [code, sensor, period] = reason.split(':');
    const labels: Record<string, string> = { P101_PROVENANCE_UNAVAILABLE: 'La provenance des mesures n’est pas vérifiable par P101.', SYNTHETIC_SOURCE: 'Les preuves sont synthétiques : aucune conclusion physique.', AFTER_WINDOW_INCOMPLETE: 'La fenêtre après clôture n’est pas encore terminée.', NO_SUPPORTED_TARGETS: 'Aucune mesure cible exploitable.', NON_COMPARABLE_COVERAGE: 'Les effectifs avant/après ne sont pas comparables.', NO_BASELINE_ANOMALY: 'Aucune anomalie initiale ne permet d’évaluer une disparition.', REFERENCE_DURING_EXECUTION: 'Une référence P101 appartient à la période d’exécution exclue.', UNSUPPORTED_SENSOR: 'Type de capteur ou unité non pris en charge par P101.', NO_TARGETS: 'Aucune mesure dans la période.', TARGET_LIMIT: 'Trop de mesures dans la fenêtre ; réduisez sa durée.', TOTAL_TARGET_LIMIT: 'Le nombre total de mesures dépasse la limite d’analyse.', SENSOR_LIMIT: 'Le nombre de capteurs dépasse la limite d’analyse.', P101_TARGET_CHANGED: 'La mesure a changé pendant la collecte ; une nouvelle évaluation est nécessaire.', P101: 'P101 ne peut pas produire de résultat valide pour une mesure.' };
    return (labels[code] ?? 'Preuves insuffisantes pour cette évaluation.') + (sensor && code !== 'P101' ? ` Capteur #${sensor}${period === 'before' ? ' avant intervention' : period === 'after' ? ' après clôture' : ''}.` : '');
  }

  private message(e: unknown): string {
    if (e instanceof HttpErrorResponse) {
      if (e.status === 409) return 'Conflit : rechargez la fiche avant une nouvelle évaluation. Aucune relance automatique.';
      if (e.status === 401 || e.status === 403) return 'Session ou permissions insuffisantes pour cette opération.';
      if (e.status === 404) return 'Intervention ou évaluation introuvable dans cette entreprise.';
    }
    return 'Évaluation indisponible ou résultat non confirmé. Actualisez l’historique avant toute nouvelle demande.';
  }
  ngOnDestroy(): void { ++this.epoch; this.closeDetail(); this.requests.unsubscribe(); }
}
