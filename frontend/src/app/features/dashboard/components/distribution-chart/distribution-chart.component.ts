import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export interface DistributionBar {
  label: string;
  count: number;
  tone?: 'success' | 'warning' | 'danger' | 'info' | 'neutral';
}

@Component({
  selector: 'app-distribution-chart',
  standalone: true,
  templateUrl: './distribution-chart.component.html',
  styleUrl: './distribution-chart.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DistributionChartComponent {
  readonly title = input.required<string>();
  readonly items = input.required<readonly DistributionBar[]>();
  readonly businessView = input(false);
  readonly complete = computed(() =>
    this.items().every((i) => Number.isSafeInteger(i.count) && i.count >= 0),
  );
  readonly total = computed(() =>
    this.items().reduce((n, i) => n + (Number.isFinite(i.count) && i.count >= 0 ? i.count : 0), 0),
  );
  percent(count: number): string {
    return this.complete() && this.total() > 0 && Number.isFinite(count) && count >= 0
      ? new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 }).format(
          (count / this.total()) * 100,
        ) + ' %'
      : '—';
  }
  readonly allZero = computed(
    () => this.items().length > 0 && this.items().every((item) => item.count === 0),
  );
  readonly maximum = computed(() =>
    Math.max(
      0,
      ...this.items().map((item) =>
        Number.isFinite(item.count) && item.count >= 0 ? item.count : 0,
      ),
    ),
  );
  width(count: number): number {
    const denominator = this.businessView() ? (this.complete() ? this.total() : 0) : this.maximum();
    return denominator > 0 && Number.isFinite(count) && count >= 0
      ? (count / denominator) * 100
      : 0;
  }
  // Preserve the existing nullish fallback without asserting non-null API data.
  displayCount(value: number | null | undefined): number | string {
    return value ?? 'Non renseigné';
  }
}
