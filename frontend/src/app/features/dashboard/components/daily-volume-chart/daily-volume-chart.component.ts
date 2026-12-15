import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  effect,
  input,
  signal,
  viewChild,
} from '@angular/core';
import { DailyMeasurementCount } from '../../models/dashboard.model';

@Component({
  selector: 'app-daily-volume-chart',
  standalone: true,
  templateUrl: './daily-volume-chart.component.html',
  styleUrl: './daily-volume-chart.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '[class.histogram-view]': 'histogram()' },
})
export class DailyVolumeChartComponent {
  readonly days = input.required<readonly DailyMeasurementCount[]>();
  readonly title = input('Volume quotidien des mesures');
  readonly countLabel = input('mesures');
  readonly emptyMessage = input('Aucune mesure enregistrée sur la période sélectionnée');
  readonly showTable = input(false);
  readonly histogram = input(false);
  private readonly viewport = viewChild<ElementRef<HTMLElement>>('histogramViewport');
  readonly viewportWidth = signal(0);
  // Keep every day: only dense series need a local scroll area (minimum 3 px/day).
  readonly chartWidth = computed(() =>
    Math.max(240, this.days().length * 3 + 80, Math.floor(this.viewportWidth())),
  );
  readonly needsScroll = computed(
    () => this.viewportWidth() > 0 && this.chartWidth() > this.viewportWidth() + 1,
  );
  constructor() {
    effect((onCleanup) => {
      const element = this.viewport()?.nativeElement;
      if (!element) {
        this.viewportWidth.set(0);
        return;
      }
      this.viewportWidth.set(element.clientWidth);
      if (typeof ResizeObserver === 'undefined') return;
      const observer = new ResizeObserver((entries) => {
        const width = entries[0]?.contentRect.width;
        if (width !== undefined && Number.isFinite(width) && width > 0)
          this.viewportWidth.set(width);
      });
      observer.observe(element);
      onCleanup(() => observer.disconnect());
    });
  }
  readonly step = computed(() => Math.max(1, Math.ceil(this.maximum() / 4)));
  readonly ceiling = computed(() => this.step() * 4);
  readonly ticks = computed(() => Array.from({ length: 5 }, (_, i) => i * this.step()));
  readonly bars = computed(() =>
    this.days().map((day, index) => ({
      ...day,
      x: 56 + (index * (this.chartWidth() - 80)) / this.days().length,
      width: Math.max(1, (this.chartWidth() - 80) / this.days().length - 2),
      height: (day.count / this.ceiling()) * 150,
    })),
  );
  readonly dateTicks = computed(() => {
    const bars = this.bars();
    const candidates = bars.map((bar) => ({
      ...bar,
      labelX: Math.min(this.chartWidth() - 44, Math.max(56, bar.x + bar.width / 2)),
      label: `${bar.date.slice(8, 10)}/${bar.date.slice(5, 7)}/${bar.date.slice(2, 4)}`,
    }));
    if (!candidates.length) return [];
    const first = candidates[0],
      last = candidates[candidates.length - 1],
      ticks = [first];
    for (const tick of candidates.slice(1, -1)) {
      if (tick.labelX - ticks[ticks.length - 1].labelX >= 88 && last.labelX - tick.labelX >= 88)
        ticks.push(tick);
    }
    if (last !== first && last.labelX - ticks[ticks.length - 1].labelX >= 88) ticks.push(last);
    return ticks;
  });
  readonly seriesState = computed(() => {
    const days = this.days();
    if (!days.length) return 'unavailable';
    if (
      days.some(
        (day) => typeof day.count !== 'number' || !Number.isSafeInteger(day.count) || day.count < 0,
      )
    )
      return 'invalid';
    return days.every((day) => day.count === 0) ? 'empty' : 'data';
  });
  readonly maximum = computed(() => this.days().reduce((max, day) => Math.max(max, day.count), 0));
  readonly zeroDays = computed(() => this.days().filter((day) => day.count === 0).length);
  readonly points = computed(() => {
    const days = this.days();
    const max = this.maximum();
    return days
      .map(
        (day, index) =>
          `${days.length === 1 ? 400 : 16 + (index / (days.length - 1)) * 768},${max > 0 ? 130 - (day.count / max) * 112 : 130}`,
      )
      .join(' ');
  });
  readonly description = computed(
    () =>
      `${this.histogram() && this.days().length ? `Du ${this.days()[0].date} au ${this.days()[this.days().length - 1].date}. ` : ''}${this.days().length} journées UTC, dont ${this.zeroDays()} à zéro. Maximum quotidien : ${this.maximum()} ${this.countLabel()}. Les valeurs exactes de chaque jour figurent dans le tableau repliable ci-dessous.`,
  );
}
