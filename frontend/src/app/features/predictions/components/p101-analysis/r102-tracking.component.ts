import {
  Component,
  ChangeDetectionStrategy,
  computed,
  effect,
  inject,
  input,
  signal,
  untracked,
  OnDestroy,
} from '@angular/core';
import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { R102Record } from '../../models/r102-history.model';
import { R102Tracking } from '../../models/r102-tracking.model';
import { LoadingStateComponent } from '../../../../shared/components/loading-state/loading-state.component';
import { EmptyStateComponent } from '../../../../shared/components/empty-state/empty-state.component';
import { IconComponent } from '../../../../shared/ui/icon/icon.component';
import { NbToastrService } from '@nebular/theme';

@Component({
  selector: 'app-r102-tracking',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [DatePipe, LoadingStateComponent, EmptyStateComponent, IconComponent],
  templateUrl: './r102-tracking.component.html',
  styleUrl: './r102-tracking.component.scss',
})
export class R102TrackingComponent implements OnDestroy {
  readonly record = input.required<R102Record>();
  private readonly auth = inject(ProfessionalAuthService);
  private readonly toastr = inject(NbToastrService, { optional: true });
  readonly useToast = !!this.toastr;
  readonly statusPresentation = {
    PENDING: { label: 'À traiter', tone: 'warning' },
    UNDER_REVIEW: { label: 'En cours d’analyse', tone: 'info' },
  };
  userLabel(id: number | null): string {
    if (id === null) return 'Non attribué';
    const profile = this.auth.profile?.();
    return profile?.userId === id && profile.displayName?.trim()
      ? profile.displayName.trim()
      : `Utilisateur nº${id}`;
  }
  readonly readable = computed(() => !!this.auth.canReadR102(this.record().company_id));
  readonly writable = computed(() => !!this.auth.canTakeR102?.(this.record().company_id));
  readonly state = signal<R102Tracking | null>(null);
  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly notice = signal('');
  private epoch = 0;
  private requests = new Subscription();
  constructor() {
    effect(() => {
      this.record();
      this.readable();
      this.writable();
      untracked(() => {
        this.epoch++;
        this.requests.unsubscribe();
        this.requests = new Subscription();
        this.state.set(null);
        this.loading.set(false);
        this.saving.set(false);
        this.error.set('');
        this.notice.set('');
        if (this.readable()) this.refresh();
      });
    });
  }
  private message(error: unknown): string {
    const status = error instanceof HttpErrorResponse ? error.status : 0;
    return status === 401
      ? 'Session expirée. Reconnectez-vous.'
      : status === 403
        ? 'Accès au suivi refusé dans cette entreprise.'
        : status === 404 || status === 503
          ? 'Suivi indisponible. L’instantané enregistré reste consultable.'
          : 'Opération non confirmée. Rechargez le suivi avant de réessayer.';
  }
  refresh(): void {
    if (!this.readable() || this.loading() || this.saving()) return;
    const r = this.record(),
      epoch = this.epoch;
    this.loading.set(true);
    this.state.set(null);
    if (!this.auth.r102Tracking) {
      this.loading.set(false);
      this.error.set('Suivi indisponible.');
      return;
    }
    this.requests.add(
      this.auth.r102Tracking(r.company_id, r.equipment_id, r.id, { kind: 'read' }).subscribe({
        next: (value) => {
          if (epoch === this.epoch) {
            this.state.set(value);
            this.loading.set(false);
          }
        },
        error: (error) => {
          if (epoch === this.epoch) {
            this.loading.set(false);
            this.error.set(this.message(error));
          }
        },
      }),
    );
  }
  take(): void {
    const state = this.state();
    if (
      !this.readable() ||
      !this.writable() ||
      state?.status !== 'PENDING' ||
      this.loading() ||
      this.saving()
    )
      return;
    const r = this.record(),
      epoch = this.epoch;
    this.saving.set(true);
    this.error.set('');
    this.notice.set('');
    this.requests.add(
      this.auth
        .r102Tracking(r.company_id, r.equipment_id, r.id, {
          kind: 'take',
          expectedVersion: state.version,
        })
        .subscribe({
          next: (value) => {
            if (epoch !== this.epoch) return;
            this.saving.set(false);
            this.state.set(value);
            this.notice.set('Prise en charge enregistrée.');
            this.toastr?.success(this.notice(), 'Suivi de maintenance');
          },
          error: (error) => {
            if (epoch !== this.epoch) return;
            this.saving.set(false);
            this.state.set(null);
            if (error instanceof HttpErrorResponse && error.status === 409) {
              this.error.set(
                'Le suivi a changé. Actualisation en cours ; aucune nouvelle prise en charge confirmée.',
              );
              this.refresh();
            } else this.error.set(this.message(error));
          },
        }),
    );
  }
  retry(): void {
    this.error.set('');
    this.refresh();
  }
  ngOnDestroy(): void {
    this.epoch++;
    this.requests.unsubscribe();
  }
}
