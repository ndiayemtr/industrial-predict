import { TestBed } from '@angular/core/testing';
import { DailyVolumeChartComponent } from './daily-volume-chart.component';

describe('DailyVolumeChartComponent', () => {
  afterEach(() => vi.unstubAllGlobals());
  it.each([360, 768, 1024, 1440])(
    'adapts every daily bar to a %s px observed container without forcing 800 px',
    (width) => {
      let resize!: ResizeObserverCallback;
      const disconnect = vi.fn();
      vi.stubGlobal(
        'ResizeObserver',
        class {
          constructor(callback: ResizeObserverCallback) {
            resize = callback;
          }
          observe() {}
          disconnect = disconnect;
        },
      );
      const fixture = TestBed.createComponent(DailyVolumeChartComponent);
      fixture.componentRef.setInput('histogram', true);
      fixture.componentRef.setInput('showTable', true);
      for (const length of [7, 30, 90, 365]) {
        const days = Array.from({ length }, (_, i) => ({
          date: new Date(Date.UTC(2026, 0, i + 1)).toISOString().slice(0, 10),
          count: i % 3,
        }));
        fixture.componentRef.setInput('days', days);
        fixture.detectChanges();
        resize([{ contentRect: { width } }] as ResizeObserverEntry[], {} as ResizeObserver);
        fixture.detectChanges();
        const component = fixture.componentInstance;
        if (length <= 90) expect(component.chartWidth()).toBe(width);
        expect(component.needsScroll()).toBe(length === 365 && width < 1175);
        expect(fixture.nativeElement.querySelectorAll('rect')).toHaveLength(length);
        expect(fixture.nativeElement.querySelectorAll('tbody tr')).toHaveLength(length);
        expect(
          component.dateTicks().every((t, i, all) => i === 0 || t.labelX - all[i - 1].labelX >= 88),
        ).toBe(true);
        expect(component.bars().every((bar) => bar.width >= 1)).toBe(true);
      }
      fixture.destroy();
      expect(disconnect).toHaveBeenCalled();
    },
  );
  it('fits 30 days inside a narrow 248 px chart, reserves scrolling for dense series and reacts to resizing', () => {
    let resize!: ResizeObserverCallback;
    vi.stubGlobal(
      'ResizeObserver',
      class {
        constructor(callback: ResizeObserverCallback) {
          resize = callback;
        }
        observe() {}
        disconnect() {}
      },
    );
    const f = TestBed.createComponent(DailyVolumeChartComponent);
    f.componentRef.setInput('histogram', true);
    for (const length of [30, 90, 365]) {
      f.componentRef.setInput(
        'days',
        Array.from({ length }, (_, i) => ({
          date: new Date(Date.UTC(2026, 0, i + 1)).toISOString().slice(0, 10),
          count: 1,
        })),
      );
      f.detectChanges();
      resize([{ contentRect: { width: 248 } }] as ResizeObserverEntry[], {} as ResizeObserver);
      f.detectChanges();
      expect(f.componentInstance.needsScroll()).toBe(length > 30);
      expect(f.nativeElement.querySelector('.histogram-scroll').getAttribute('tabindex')).toBe(
        length > 30 ? '0' : null,
      );
    }
    resize([{ contentRect: { width: 1440 } }] as ResizeObserverEntry[], {} as ResizeObserver);
    f.detectChanges();
    expect(f.componentInstance.needsScroll()).toBe(false);
    expect(f.componentInstance.days()).toHaveLength(365);
  });
  it.each([7, 30, 90, 365])(
    'renders %s raw daily histogram bars, integer axis, exact tooltips and accessible table',
    (length) => {
      const fixture = TestBed.createComponent(DailyVolumeChartComponent);
      const days = Array.from({ length }, (_, i) => ({
        date: new Date(Date.UTC(2026, 0, i + 1)).toISOString().slice(0, 10),
        count: i % 3,
      }));
      fixture.componentRef.setInput('days', days);
      fixture.componentRef.setInput('histogram', true);
      fixture.componentRef.setInput('showTable', true);
      fixture.componentRef.setInput('countLabel', 'alertes');
      fixture.detectChanges();
      expect(fixture.nativeElement.querySelectorAll('rect')).toHaveLength(length);
      expect(fixture.nativeElement.querySelectorAll('tbody tr')).toHaveLength(length);
      expect(fixture.nativeElement.querySelectorAll('rect title')[1].textContent).toBe(
        days[1].date + ' UTC : 1 alertes',
      );
      expect(fixture.componentInstance.ticks().every(Number.isInteger)).toBe(true);
      expect(
        fixture.nativeElement.querySelector('.histogram-scroll').hasAttribute('tabindex'),
      ).toBe(false);
      expect(
        fixture.componentInstance
          .dateTicks()
          .every((t, i, all) => i === 0 || t.labelX - all[i - 1].labelX >= 88),
      ).toBe(true);
      expect(fixture.componentInstance.days()).toBe(days);
    },
  );
  it('parameterizes Analytics labels and the exact accessible table without inventing values', () => {
    const fixture = TestBed.createComponent(DailyVolumeChartComponent);
    fixture.componentRef.setInput('days', [
      { date: '2026-12-01', count: 2 },
      { date: '2026-12-02', count: 0 },
    ]);
    fixture.componentRef.setInput('title', 'Alertes détectées par jour UTC');
    fixture.componentRef.setInput('countLabel', 'alertes');
    fixture.componentRef.setInput('emptyMessage', 'Aucune alerte détectée');
    fixture.componentRef.setInput('showTable', true);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('figcaption').textContent).toBe(
      'Alertes détectées par jour UTC',
    );
    expect(fixture.nativeElement.querySelector('svg').getAttribute('aria-label')).toContain(
      '2 alertes',
    );
    expect(fixture.nativeElement.querySelector('details').open).toBe(false);
    expect(fixture.nativeElement.querySelectorAll('tbody tr')).toHaveLength(2);
    fixture.componentRef.setInput('days', [{ date: '2026-12-01', count: 0 }]);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.no-measurements').textContent).toBe(
      'Aucune alerte détectée',
    );
  });
  it('retains every API day, including zeros, with accessible scale and date bounds', () => {
    const fixture = TestBed.createComponent(DailyVolumeChartComponent);
    const days = [
      { date: '2026-10-01', count: 0 },
      { date: '2026-10-02', count: 12 },
      { date: '2026-10-03', count: 0 },
    ];
    fixture.componentRef.setInput('days', days);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('polyline').getAttribute('points')).toBe(
      '16,130 400,18 784,130',
    );
    expect(fixture.nativeElement.querySelector('svg').getAttribute('role')).toBe('img');
    expect(fixture.nativeElement.querySelector('svg').getAttribute('aria-label')).toContain(
      'Maximum quotidien : 12',
    );
    expect(fixture.nativeElement.textContent).toContain('2 à zéro');
    expect(fixture.nativeElement.textContent).toContain('2026-10-01');
    expect(fixture.nativeElement.textContent).toContain('2026-10-03');
    expect(days[0].count).toBe(0);
  });
  it('uses a compact state for a real zero day and distinguishes an absent series', () => {
    const fixture = TestBed.createComponent(DailyVolumeChartComponent);
    fixture.componentRef.setInput('days', []);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('svg')).toBeNull();
    expect(fixture.nativeElement.textContent).toContain('Données quotidiennes indisponibles');
    fixture.componentRef.setInput('days', [{ date: '2026-10-01', count: 0 }]);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('svg')).toBeNull();
    expect(fixture.nativeElement.querySelector('.no-measurements').textContent).toBe(
      'Aucune mesure enregistrée sur la période sélectionnée',
    );
    expect(fixture.componentInstance.days()[0].count).toBe(0);
  });
  it('omits the chart for a multi-day all-zero series, without changing the API input', () => {
    const fixture = TestBed.createComponent(DailyVolumeChartComponent);
    const days = [
      { date: '2026-10-01', count: 0 },
      { date: '2026-10-02', count: 0 },
    ];
    const snapshot = JSON.stringify(days);
    fixture.componentRef.setInput('days', days);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('svg')).toBeNull();
    expect(fixture.nativeElement.querySelector('.no-measurements')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('[role="alert"]')).toBeNull();
    expect(JSON.stringify(days)).toBe(snapshot);
  });
  it.each([null, undefined, NaN, -1])(
    'does not turn an unknown or invalid count into no measurements (%s)',
    (count) => {
      const fixture = TestBed.createComponent(DailyVolumeChartComponent);
      fixture.componentRef.setInput('days', [{ date: '2026-10-01', count }]);
      fixture.detectChanges();
      expect(fixture.nativeElement.querySelector('svg, .no-measurements')).toBeNull();
      expect(fixture.nativeElement.querySelector('.unavailable-series')).not.toBeNull();
    },
  );
});
