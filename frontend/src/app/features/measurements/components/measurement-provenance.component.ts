import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { Subject, combineLatest, of, startWith, switchMap, map, catchError } from 'rxjs';
import { ProfessionalAuthService } from '../../auth/professional-auth.service';
import { IngestionApiService, MeasurementProvenance } from '../../ingestion/ingestion-api.service';
import { IconComponent } from '../../../shared/ui/icon/icon.component';
import { LoadingStateComponent } from '../../../shared/components/loading-state/loading-state.component';
import { ErrorStateComponent } from '../../../shared/components/error-state/error-state.component';
import { formatUtcDateTime } from '../../../shared/utils/datetime-display';

type ProvenanceState =
  | { status: 'loading' | 'unavailable' | 'undocumented' }
  | { status: 'error'; message: string; retryable: boolean }
  | { status: 'available'; data: MeasurementProvenance };
@Component({
  selector: 'app-measurement-provenance',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, IconComponent, LoadingStateComponent, ErrorStateComponent],
  template: `<section class="provenance" aria-labelledby="measurement-provenance-heading">
    <h2 id="measurement-provenance-heading">
      <app-icon name="data-acquisition" /> Provenance et ingestion
    </h2>
    @let current = state();
    @switch (current.status) {
      @case ('loading') {
        <app-loading-state message="Chargement de la provenance autorisée…" />
      }
      @case ('unavailable') {
        <p>
          La provenance ne peut pas être vérifiée dans ce contexte. Le rattachement et une session
          professionnelle autorisée sont nécessaires.
        </p>
      }
      @case ('undocumented') {
        <p>Provenance non documentée pour cette mesure historique.</p>
        <p class="note">
          Aucune origine, source ou réception n’est déduite ; la mesure reste inchangée.
        </p>
      }
      @case ('error') {
        <app-error-state
          title="Provenance indisponible"
          [message]="current.message"
          [retryable]="current.retryable"
          (retry)="retry()"
        />
      }
      @case ('available') {
        @if (current.data.provenance; as p) {
          <dl>
            <div>
              <dt>Canal d’acquisition</dt>
              <dd>{{ p.channel === 'CSV' ? 'Import CSV' : 'API REST JSON' }}</dd>
            </div>
            <div>
              <dt>Source</dt>
              <dd>
                {{ p.source_name }}
                @if (p.source_state === 'REVOKED') {
                  <span class="badge">Source révoquée — preuves conservées</span>
                }
              </dd>
            </div>
            <div>
              <dt>Origine déclarée</dt>
              <dd>
                {{
                  p.declared_origin === 'synthetic_test' ? 'Synthétique (test)' : 'Externe déclarée'
                }}
              </dd>
            </div>
            <div>
              <dt>Qualification</dt>
              <dd>Non qualifiée industriellement (NOT_QUALIFIED)</dd>
            </div>
            <div>
              <dt>Réception (UTC)</dt>
              <dd>{{ formatTime(p.received_at) }}</dd>
            </div>
            <div>
              <dt>Reçu d’ingestion d’origine</dt>
              <dd>
                <code>{{ p.batch_id }}</code>
              </dd>
            </div>
          </dl>
          <a
            class="provenance-link"
            [routerLink]="['/data-acquisition']"
            [queryParams]="{
              company_id: current.data.company_id,
              tab: 'history',
              batch_id: p.batch_id,
              source_id: p.source_id,
            }"
            ><app-icon name="reports" /> Consulter le reçu d’ingestion</a
          >
          <p class="note">
            Cette provenance décrit l’admission informatique ; elle ne certifie pas la validité
            physique de la mesure.
          </p>
        }
      }
    }
  </section>`,
  styleUrl: './measurement-provenance.scss',
})
export class MeasurementProvenanceComponent {
  readonly measurementId = input.required<number>();
  readonly companyId = input<number | null>(null);
  private readonly auth = inject(ProfessionalAuthService);
  private readonly api = inject(IngestionApiService);
  private readonly refresh = new Subject<void>();
  private readonly context = computed(() => ({
    measurement: this.measurementId(),
    company: this.companyId(),
    selected: this.auth.accessCompany()?.companyId,
    authenticated: this.auth.authenticated(),
    local: this.auth.localEnabled(),
  }));
  readonly formatTime = formatUtcDateTime;
  readonly state = toSignal(
    combineLatest([toObservable(this.context), this.refresh.pipe(startWith(undefined))]).pipe(
      switchMap(([ctx]) => {
        if (!ctx.authenticated || !ctx.local || !ctx.company || ctx.selected !== ctx.company)
          return of<ProvenanceState>({ status: 'unavailable' });
        return this.api
          .call<MeasurementProvenance>('measurements/' + ctx.measurement + '/provenance')
          .pipe(
            map((data): ProvenanceState =>
              data.documented ? { status: 'available', data } : { status: 'undocumented' },
            ),
            catchError((error) =>
              of<ProvenanceState>({
                status: 'error',
                retryable: !error?.status || error.status >= 500,
                message:
                  error?.status === 403
                    ? 'Vos permissions ne permettent pas de consulter cette provenance.'
                    : error?.status === 401
                      ? 'Votre session a expiré. Reconnectez-vous.'
                      : 'La provenance ne peut pas être consultée. Aucune absence de provenance n’est déduite de cet échec.',
              }),
            ),
            startWith<ProvenanceState>({ status: 'loading' }),
          );
      }),
    ),
    { initialValue: { status: 'loading' } as ProvenanceState },
  );
  retry() {
    this.refresh.next();
  }
}
