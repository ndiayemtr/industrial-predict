import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { formatMeasurementUtc, measurementInstant, measurementUtcParts } from '../measurements/utils/measurement-time';
import { displayValue } from './monitoring-display';
import { MonitoringReading } from './monitoring.model';

export function measurementChart(readings: readonly MonitoringReading[]) {
  const valid = readings.flatMap(reading => {
    try { return Number.isFinite(reading.value) ? [{ ...reading, instant: measurementInstant(reading.timestamp) }] : []; }
    catch { return []; }
  }).sort((a, b) => a.instant === b.instant ? a.id - b.id : a.instant < b.instant ? -1 : 1);
  if (!valid.length) return null;
  const min = Math.min(...valid.map(r => r.value)), max = Math.max(...valid.map(r => r.value));
  // A visible zero baseline avoids exaggerating small variations (e.g. oil
  // pressure 4.1–4.2 bar). These are plotting bounds, never industrial thresholds.
  const span = Math.max(0, max) - Math.min(0, min) || 1;
  const power = 10 ** Math.floor(Math.log10(span / 4));
  const step = [1, 2, 5, 10].find(n => n * power >= span / 4)! * power;
  const lower = Math.floor(Math.min(0, min) / step) * step;
  const upper = Math.ceil(Math.max(0, max) / step) * step || (lower === 0 ? 1 : 0);
  const y = (value: number) => 188 - 160 * (value - lower) / (upper - lower);
  const first = valid[0].instant, last = valid[valid.length - 1].instant;
  const points = valid.map(r => ({ ...r, x: first === last ? 390 : 74 + 632 * Number(r.instant - first) / Number(last - first), y: y(r.value) }));
  const ticks = Array.from({ length: Math.min(10, Math.round((upper - lower) / step) + 1) }, (_, i) => ({ value: lower + i * step, y: y(lower + i * step) }));
  const candidates = points.length <= 3 ? points : [points[0], points[Math.floor(points.length / 2)], points[points.length - 1]];
  const timeTicks = candidates.filter((p, i) => i === 0 || i === candidates.length - 1 || p.x - candidates[0].x > 155 && candidates[candidates.length - 1].x - p.x > 155)
    .filter((p, i, all) => i === 0 || p.instant !== all[i - 1].instant)
    .map(p => ({ ...p, ...measurementUtcParts(p.timestamp) }));
  return { min, max, lower, upper, points, ticks, timeTicks, constant: min === max,
    omitted: readings.length - valid.length, line: points.map(p => `${p.x},${p.y}`).join(' ') };
}

@Component({
  selector: 'app-measurement-history-chart', standalone: true,
  templateUrl: './measurement-history-chart.component.html',
  styleUrl: './measurement-history-chart.component.scss', changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MeasurementHistoryChartComponent {
  readonly readings = input.required<readonly MonitoringReading[]>();
  readonly sensorName = input.required<string>();
  readonly unit = input.required<string>();
  readonly chart = computed(() => measurementChart(this.readings()));
  private readonly selectedId = signal<number | null>(null);
  readonly selected = computed(() => this.chart()?.points.find(p => p.id === this.selectedId()) ?? null);
  displayValue(value: number | null | undefined): string { return displayValue(value); }
  readonly formatTime = formatMeasurementUtc;
  select(id: number): void { this.selectedId.set(id); }
  clear(): void { this.selectedId.set(null); }
  tooltipX(x: number): number { return Math.max(74, Math.min(462, x - 122)); }
  tooltipY(y: number): number { return y < 90 ? y + 14 : y - 66; }
  onKey(event: KeyboardEvent): void {
    const chart = this.chart();
    if (!chart || !['ArrowLeft', 'ArrowRight', 'Home', 'End', 'Escape'].includes(event.key)) return;
    event.preventDefault();
    if (event.key === 'Escape') { this.clear(); return; }
    const current = chart.points.findIndex(p => p.id === this.selectedId());
    const index = event.key === 'Home' ? 0 : event.key === 'End' ? chart.points.length - 1
      : Math.max(0, Math.min(chart.points.length - 1, current + (event.key === 'ArrowRight' ? 1 : -1)));
    this.select(chart.points[index].id);
  }
}
