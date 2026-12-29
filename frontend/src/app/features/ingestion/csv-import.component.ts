import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  ViewChild,
  computed,
  effect,
  inject,
  input,
  output,
  signal,
  untracked,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { NbButtonModule } from '@nebular/theme';
import { Subscription } from 'rxjs';
import { ProfessionalAuthService } from '../auth/professional-auth.service';
import { IngestionApiService, Source, ReceiptResult } from './ingestion-api.service';
import { IconComponent } from '../../shared/ui/icon/icon.component';
import { DashboardKpiCardComponent } from '../dashboard/components/dashboard-kpi-card/dashboard-kpi-card.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { measurementQualityLabels } from '../measurements/utils/measurement-display';
import { diagnosticMessage, diagnosticField, conflictCode, knownIngestionCode } from './ingestion-diagnostics';
import { formatMeasurementValue } from '../measurements/utils/measurement-display';
import { MeasurementNumericReadError } from '../measurements/utils/measurement-number';

export interface CsvPreview {
  company_id: number;
  source: Source;
  profile: string;
  mapping_version: number;
  source_version: number;
  rows: number;
  valid_rows: number;
  invalid_rows: number;
  can_confirm: boolean;
  confirmation: string | null;
  batch_key: string | null;
  expires_at: number;
  total_errors: number;
  replay: boolean;
  counts: { inserted: number; repeated: number; total: number } | null;
  preview: {
    row: number;
    event_id: string;
    sensor_ref: string;
    observed_at: string;
    value: number;
    unit: string;
    quality: string;
  }[];
  errors: { row: number | null; field: string; code: string }[];
}
export interface CsvResult extends ReceiptResult {
  replay: boolean;
  company_id: number;
}
@Component({
  selector: 'app-csv-import',
  standalone: true,
  imports: [FormsModule, NbButtonModule, IconComponent, DashboardKpiCardComponent, EmptyStateComponent],
  templateUrl: './csv-import.component.html',
  styleUrl: './csv-import.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CsvImportComponent {
  readonly sources = input.required<Source[]>();
  readonly canImport = input(false);
  readonly moreSources = input(false);
  readonly loadMore = output<void>();
  readonly createSource = output<void>();
  readonly preferredSourceId = input('');
  readonly activeSources = computed(() => this.sources().filter(s =>
    s.state === 'ACTIVE' && (s.access_mode === 'CSV_ONLY' || s.permissions.includes('measurements:ingest'))));
  readonly openReceipt = output<string>();
  private readonly api = inject(IngestionApiService);
  private readonly auth = inject(ProfessionalAuthService);
  @ViewChild('fileInput') fileInput?: ElementRef<HTMLInputElement>;
  readonly sourceId = signal('');
  readonly profile = signal('csv-v1-comma-dot');
  readonly selected = computed(() => this.sources().find((s) => s.id === this.sourceId()));
  readonly filename = signal('');
  readonly size = signal(0);
  readonly busy = signal(false);
  readonly error = signal('');
  readonly errorCode = signal('');
  readonly correlationId = signal('');
  diagnosticMessage(code: string, field?: string) { return diagnosticMessage(code, field); }
  diagnosticField(field: string) { return diagnosticField(field); }
  conflictCode(code: string) { return conflictCode(code); }
  readonly qualityLabels: Readonly<Record<string, string>> = measurementQualityLabels();
  readonly hasConflict = computed(() => this.preview()?.errors.some(e => conflictCode(e.code)) ?? false);
  readonly preview = signal<CsvPreview | null>(null);
  readonly result = signal<CsvResult | null>(null);
  readonly expired = signal(false);
  readonly checked = signal(false);
  readonly uncertain = signal(false);
  readonly formatNumber = formatMeasurementValue;
  private content = '';
  private lastPreferredSourceId = '';
  private generation = 0;
  private request: Subscription | null = null;
  private expiry: ReturnType<typeof setTimeout> | null = null;
  private reader: FileReader | null = null;
  constructor() {
    effect(() => {
      const company = this.auth.accessCompany()?.companyId,
        authenticated = this.auth.authenticated();
      untracked(() => {
        this.invalidate(true);
        this.sourceId.set('');
      });
    });
    effect(() => {
      const version = this.selected()?.version,
        state = this.selected()?.state,
        permission = this.canImport();
      untracked(() => this.invalidate(true));
    });
    effect(() => {
      const preferred = this.preferredSourceId();
      const available = this.activeSources().some(s => s.id === preferred);
      if (preferred && available && preferred !== this.lastPreferredSourceId) untracked(() => {
        this.lastPreferredSourceId = preferred;
        this.changeSource(preferred);
      });
    });
    inject(DestroyRef).onDestroy(() => this.invalidate(true));
  }
  invalidate(clearFile = false) {
    this.generation++;
    this.request?.unsubscribe();
    this.request = null;
    this.reader?.abort();
    this.reader = null;
    if (this.expiry) clearTimeout(this.expiry);
    this.expiry = null;
    this.busy.set(false);
    this.preview.set(null);
    this.result.set(null);
    this.error.set('');
    this.errorCode.set('');
    this.correlationId.set('');
    this.checked.set(false);
    this.expired.set(false);
    this.uncertain.set(false);
    if (clearFile) {
      this.content = '';
      this.filename.set('');
      this.size.set(0);
      if (this.fileInput) this.fileInput.nativeElement.value = '';
    }
  }
  changeSource(value: string) {
    this.sourceId.set(value);
    this.invalidate(true);
  }
  changeProfile(value: string) {
    this.invalidate(false);
    this.profile.set(value);
  }
  async chooseFile(event: Event) {
    const file = (event.target as HTMLInputElement).files?.[0];
    if (!file) return; // Cancelling the picker preserves the loaded file and preview.
    this.invalidate(false);
    this.content = '';
    this.filename.set('');
    this.size.set(0);
    if (
      !this.activeSources().some(s => s.id === this.sourceId()) ||
      file.size === 0 ||
      file.size > (this.selected()?.limits['max_bytes'] ?? 1048576) ||
      !file.name.toLowerCase().endsWith('.csv')
    ) {
      if (this.fileInput) this.fileInput.nativeElement.value = '';
      this.error.set('Choisissez un fichier CSV non vide respectant la limite de la source.');
      return;
    }
    const generation = this.generation;
    this.busy.set(true);
    try {
      const bytes = await new Promise<ArrayBuffer>((resolve, reject) => {
        const reader = new FileReader();
        this.reader = reader;
        reader.onload = () => resolve(reader.result as ArrayBuffer);
        reader.onerror = () => reject(new Error());
        reader.onabort = () => reject(new Error());
        reader.readAsArrayBuffer(file);
      });
      if (generation !== this.generation) return;
      const values = new Uint8Array(bytes);
      let binary = '';
      for (let i = 0; i < values.length; i += 32768)
        binary += String.fromCharCode(...values.subarray(i, i + 32768));
      this.content = btoa(binary);
      this.filename.set(file.name);
      this.size.set(file.size);
    } catch {
      if (generation === this.generation) {
        if (this.fileInput) this.fileInput.nativeElement.value = '';
        this.error.set('Lecture du fichier impossible. Sélectionnez-le à nouveau.');
      }
    } finally {
      if (generation === this.generation) {
        this.busy.set(false);
        this.reader = null;
      }
    }
  }
  body() {
    return {
      source_id: this.sourceId(),
      profile: this.profile(),
      filename: this.filename(),
      content_base64: this.content,
    };
  }
  analyze() {
    if (this.busy() || !this.content || !this.canImport() || !this.activeSources().some(s => s.id === this.sourceId()))
      return;
    this.preview.set(null);
    this.result.set(null);
    this.errorCode.set('');
    this.correlationId.set('');
    this.checked.set(false);
    this.error.set('');
    this.expired.set(false);
    if (this.expiry) clearTimeout(this.expiry);
    const generation = this.generation;
    this.busy.set(true);
    this.request = this.api.csv<CsvPreview>('preview', this.body()).subscribe({
      next: (p) => {
        if (generation !== this.generation) return;
        this.preview.set(p);
        this.busy.set(false);
        this.expiry = setTimeout(
          () => {
            this.expired.set(true);
            this.checked.set(false);
          },
          Math.max(0, p.expires_at * 1000 - Date.now()),
        );
      },
      error: (e) => this.failed(e, generation),
    });
  }
  confirm() {
    const p = this.preview();
    if (
      this.busy() ||
      !this.checked() ||
      !p?.can_confirm ||
      !p.confirmation ||
      this.expired() ||
      p.expires_at * 1000 <= Date.now()
    )
      return;
    const generation = this.generation;
    this.busy.set(true);
    this.error.set('');
    this.request = this.api
      .csv<CsvResult>('confirm', { ...this.body(), confirmation: p.confirmation, confirmed: true })
      .subscribe({
        next: (r) => {
          if (generation !== this.generation) return;
          this.result.set(r);
          this.preview.set(null);
          this.checked.set(false);
          this.busy.set(false);
          if (this.expiry) clearTimeout(this.expiry);
        },
        error: (e) => this.failed(e, generation, true),
      });
  }
  requestSource() {
    if (!this.canImport() || this.busy()) return;
    this.invalidate(true);
    this.createSource.emit();
  }
  newMeasures(p: CsvPreview): number | null {
    return p.replay ? 0 : p.counts?.inserted ?? null;
  }
  repetitions(p: CsvPreview): number | null {
    return p.replay ? p.rows : p.counts?.repeated ?? null;
  }
  private failed(e: { status?: number; error?: { code?: string; correlation_id?: string; missing_columns?: unknown } }, generation: number, confirmation = false) {
    if (generation !== this.generation) return;
    this.busy.set(false);
    this.checked.set(false);
    const code = knownIngestionCode(e.error?.code) ? e.error!.code! : '';
    this.errorCode.set(code);
    this.correlationId.set(e.error?.correlation_id ?? '');
    this.error.set(
      e instanceof MeasurementNumericReadError ? e.message
      : code && ![401, 403, 404].includes(e.status ?? 0) ? diagnosticMessage(code, undefined, e.status === 422 ? e.error?.missing_columns : undefined) : e.status === 403
        ? 'Accès refusé : permissions ou périmètre non autorisés.'
        : e.status === 404
          ? 'Source indisponible dans votre contexte autorisé. Actualisez la liste des sources.'
        : e.status === 401
          ? 'Votre session a expiré. Reconnectez-vous.'
          : e.status === 408
            ? 'Le traitement a dépassé le délai autorisé. Sélectionnez un fichier plus petit puis réessayez.'
          : e.status === 409
            ? 'Conflit ou aperçu devenu obsolète. Analysez à nouveau le fichier.'
            : e.status === 413
              ? 'Le fichier dépasse une limite de la source.'
              : e.status === 415
                ? 'Format refusé. Utilisez un fichier CSV UTF-8 avec le profil choisi.'
                : e.status === 422
                  ? 'Fichier ou données non conformes. Corrigez le CSV puis analysez-le à nouveau.'
                  : e.status === 429
                    ? 'Fréquence maximale atteinte. Réessayez plus tard.'
                    : 'Service indisponible ou réponse non confirmée.',
    );
    if (confirmation) {
      this.expired.set(true);
      this.uncertain.set(!e.status || e.status >= 500);
    }
  }
}
