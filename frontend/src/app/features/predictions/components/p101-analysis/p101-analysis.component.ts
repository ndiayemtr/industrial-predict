import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, effect, inject, input, OnDestroy, signal, untracked } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { SensorsApiService } from '../../../sensors/data-access/sensors-api.service';
import { SensorRead } from '../../../sensors/models/sensor.model';
import { MeasurementsApiService } from '../../../measurements/data-access/measurements-api.service';
import { MeasurementRead } from '../../../measurements/models/measurement.model';
import { measurementUtcParts } from '../../../measurements/utils/measurement-time';
import { restoreMeasurementBound, validateMeasurementPeriodDraft } from '../../../measurements/utils/measurement-period-draft';
import { P101AnalysisRequest, P101AnalysisResponse, validateP101Request } from '../../models/p101-analysis.model';
import { R102HistoryComponent } from './r102-history.component';
import { SimulationEquipment } from '../../models/p101-simulation.model';

@Component({
  selector: 'app-p101-analysis', standalone: true, imports: [ReactiveFormsModule, R102HistoryComponent],
  templateUrl: './p101-analysis.component.html', styleUrl: './p101-analysis.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class P101AnalysisComponent implements OnDestroy {
  readonly equipment = input<SimulationEquipment | null>(null);
  readonly auth = inject(ProfessionalAuthService);
  private readonly sensorApi = inject(SensorsApiService);
  private readonly measurementApi = inject(MeasurementsApiService);
  readonly allowed = computed(() => {
    const equipment = this.equipment();
    return !!equipment && this.auth.canAnalyzeP101(equipment.companyId);
  });
  readonly sensor = new FormControl<number | null>(null);
  readonly target = new FormControl<number | null>(null);
  readonly cutoff = new FormGroup({
    date: new FormControl('', { nonNullable: true }),
    time: new FormControl('', { nonNullable: true }),
    fraction: new FormControl('', { nonNullable: true }),
  });
  readonly cutoffUtc = signal('');
  readonly cutoffErrors = signal<Readonly<Record<string, string>>>({});
  readonly cutoffError = signal('');
  private cutoffEdited = false;
  private readonly nativeCutoffErrors = new Set<string>();
  readonly sensors = signal<readonly SensorRead[]>([]);
  readonly measurements = signal<readonly MeasurementRead[]>([]);
  readonly sensorPage = signal(0);
  readonly sensorPages = signal(0);
  readonly measurementPage = signal(0);
  readonly measurementPages = signal(0);
  readonly catalogBusy = signal(false);
  readonly running = signal(false);
  readonly result = signal<P101AnalysisResponse | null>(null);
  readonly submittedRequest = signal<P101AnalysisRequest | null>(null);
  readonly message = signal('');
  readonly httpStatus = signal<number | null>(null);
  private epoch = 0;
  private scopeKey = '';
  private catalogue = new Subscription();
  private analysis: Subscription | null = null;
  private readonly changes = new Subscription();

  constructor() {
    effect(() => {
      const context = this.equipment(), allowed = this.allowed();
      this.auth.state();
      untracked(() => {
        const expiredMessage = this.httpStatus() === 401 && this.sameScope() ? this.message() : '';
        this.reset();
        if (expiredMessage) { this.httpStatus.set(401); this.message.set(expiredMessage); }
        if (context && allowed) this.loadSensors();
      });
    });
    this.changes.add(this.sensor.valueChanges.subscribe(() => this.changeSensor()));
    this.changes.add(this.target.valueChanges.subscribe(() => { this.clearResult(); this.prefillCutoff(); }));
    this.changes.add(this.cutoff.valueChanges.subscribe(() => {
      this.cutoffEdited = true; this.clearResult(); this.updateCutoff();
    }));
  }
  private updateCutoff(): void {
    const empty = restoreMeasurementBound();
    const checked = validateMeasurementPeriodDraft(this.cutoff.getRawValue(), empty, empty.parts, empty,
      [...this.nativeCutoffErrors].map(field => 'start-' + field));
    this.cutoffUtc.set(checked.period?.start_time ?? '');
    this.cutoffErrors.set(checked.fieldErrors);
    this.cutoffError.set(checked.message ? 'Choisissez une date réelle et une heure UTC valides ; la fraction peut contenir jusqu’à six chiffres.' : '');
  }
  cutoffInput(field: 'date' | 'time' | 'fraction', event: Event): void {
    this.cutoffEdited = true;
    const validity = (event.target as HTMLInputElement).validity;
    if (validity.badInput || validity.rangeUnderflow || validity.rangeOverflow || validity.stepMismatch || validity.patternMismatch)
      this.nativeCutoffErrors.add(field);
    else this.nativeCutoffErrors.delete(field);
    this.updateCutoff();
  }
  private prefillCutoff(): void {
    if (this.cutoffEdited) return;
    const target = this.measurements().find(m => m.id === this.target.value && m.sensor_id === this.sensor.value);
    this.nativeCutoffErrors.clear();
    try {
      this.cutoff.setValue(target ? measurementUtcParts(target.timestamp) : { date: '', time: '', fraction: '' }, { emitEvent: false });
      this.updateCutoff();
    } catch {
      this.cutoff.setValue({ date: '', time: '', fraction: '' }, { emitEvent: false });
      this.updateCutoff();
      this.cutoffError.set('L’horodatage de la mesure cible est invalide. Choisissez une date et une heure UTC.');
    }
  }
  private clearResult(): void {
    this.submittedRequest.set(null);
    this.analysis?.unsubscribe(); this.analysis = null;
    this.running.set(false); this.result.set(null); this.message.set(''); this.httpStatus.set(null);
  }
  private reset(): void {
    this.scopeKey = this.key();
    this.epoch++; this.catalogue.unsubscribe(); this.catalogue = new Subscription();
    this.clearResult(); this.catalogBusy.set(false);
    this.sensor.setValue(null, { emitEvent: false }); this.target.setValue(null, { emitEvent: false });
    this.cutoffEdited = false; this.nativeCutoffErrors.clear();
    this.cutoff.setValue({ date: '', time: '', fraction: '' }, { emitEvent: false }); this.updateCutoff();
    this.sensors.set([]); this.measurements.set([]);
    this.sensorPage.set(0); this.sensorPages.set(0); this.measurementPage.set(0); this.measurementPages.set(0);
  }
  private key(): string { const e = this.equipment(); return e ? `${e.companyId}/${e.siteId}/${e.id}` : ''; }
  private sameScope(): boolean { return this.scopeKey === this.key(); }
  private current(epoch: number): boolean { return epoch === this.epoch && this.sameScope() && this.allowed(); }
  private fail(error: unknown): void {
    const status = error instanceof HttpErrorResponse ? error.status : null;
    this.httpStatus.set(status);
    this.message.set(status === 401 ? 'Session expirée ou absente. Reconnectez-vous.'
      : status === 403 ? 'Vous n’êtes pas autorisé à analyser ces données.'
      : status === 422 ? 'La sélection ou le cutoff UTC a été refusé. Vérifiez les champs.'
      : status === 503 ? 'Analyse indisponible : les préconditions serveur, dont la provenance vérifiée, ne sont pas disponibles.'
      : status === 0 ? 'Connexion au serveur impossible.'
      : 'La réponse ou la sélection est invalide. Aucun résultat n’est affiché.');
  }
  loadSensors(): void {
    const equipment = this.equipment();
    if (!equipment || !this.allowed() || this.catalogBusy()) return;
    const epoch = this.epoch, page = this.sensorPage() + 1;
    this.catalogBusy.set(true);
    this.catalogue.add(this.sensorApi.list({ equipment_id: equipment.id, page, page_size: 50 }).subscribe({
      next: data => {
        if (!this.current(epoch)) return;
        if (!data || data.page !== page || !Number.isSafeInteger(data.pages) || data.pages < 0
          || !Array.isArray(data.items) || data.items.some(s => !s || s.equipment_id !== equipment.id
            || !Number.isSafeInteger(s.id) || s.id <= 0 || s.id > 2147483647
            || typeof s.name !== 'string' || typeof s.code !== 'string'
            || typeof s.unit !== 'string' || typeof s.sensor_type !== 'string')
          || new Set([...this.sensors().map(s => s.id), ...data.items.map(s => s.id)]).size
            !== this.sensors().length + data.items.length) {
          this.catalogBusy.set(false); this.fail(new TypeError()); return;
        }
        this.sensors.update(items => [...items, ...data.items.filter(s => s.sensor_type === 'temperature')]);
        this.sensorPage.set(data.page); this.sensorPages.set(data.pages); this.catalogBusy.set(false);
      },
      error: error => { if (this.current(epoch)) { this.catalogBusy.set(false); this.fail(error); } },
    }));
  }
  private changeSensor(): void {
    this.epoch++; this.catalogue.unsubscribe(); this.catalogue = new Subscription();
    this.catalogBusy.set(false); this.clearResult();
    this.target.setValue(null, { emitEvent: false }); this.measurements.set([]);
    this.prefillCutoff();
    this.measurementPage.set(0); this.measurementPages.set(0);
    if (this.sensors().some(s => s.id === this.sensor.value)) this.loadMeasurements();
  }
  loadMeasurements(): void {
    const sensorId = this.sensor.value;
    if (!sensorId || !this.allowed() || this.catalogBusy() || !this.sensors().some(s => s.id === sensorId)) return;
    const epoch = this.epoch, page = this.measurementPage() + 1;
    this.catalogBusy.set(true);
    // No quality filter: the server evaluates the complete reference window.
    this.catalogue.add(this.measurementApi.list({ sensor_id: sensorId, page, page_size: 50 }).subscribe({
      next: data => {
        if (!this.current(epoch)) return;
        if (data.page !== page) { this.catalogBusy.set(false); this.fail(new TypeError()); return; }
        this.measurements.update(items => [...items, ...data.items]);
        this.measurementPage.set(data.page); this.measurementPages.set(data.pages); this.catalogBusy.set(false);
      },
      error: error => { if (this.current(epoch)) { this.catalogBusy.set(false); this.fail(error); } },
    }));
  }
  submit(): void {
    const equipment = this.equipment(), sensorId = this.sensor.value, targetId = this.target.value;
    if (this.running() || !equipment || !this.allowed()) return;
    this.clearResult();
    if (!sensorId || !targetId || !this.sensors().some(s => s.id === sensorId)
      || !this.measurements().some(m => m.id === targetId && m.sensor_id === sensorId)) {
      this.message.set('Sélectionnez un capteur thermique et une mesure cible existante.'); return;
    }
    const body = { company_id: equipment.companyId, site_id: equipment.siteId, sensor_id: sensorId,
      target_measurement_id: targetId, cutoff_utc: this.cutoffUtc() };
    try { validateP101Request(equipment.id, body); } catch {
      this.message.set('Choisissez une date et une heure UTC valides pour la limite d’analyse.'); return;
    }
    const epoch = this.epoch;
    this.running.set(true);
    this.submittedRequest.set(body);
    this.analysis = this.auth.analyzeP101(equipment.id, body).subscribe({
      next: result => { if (this.current(epoch)) { this.result.set(result); this.running.set(false); } },
      error: error => {
        if (epoch === this.epoch && this.sameScope()) { this.running.set(false); this.fail(error); }
      },
    });
  }
  ngOnDestroy(): void { this.epoch++; this.catalogue.unsubscribe(); this.analysis?.unsubscribe(); this.changes.unsubscribe(); }
}
