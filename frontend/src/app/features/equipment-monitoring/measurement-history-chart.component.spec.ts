import { TestBed } from '@angular/core/testing';
import { MeasurementHistoryChartComponent, measurementChart } from './measurement-history-chart.component';
import { MonitoringReading } from './monitoring.model';
import { groupAnalysisObservations } from './monitoring-display';

const reading = (id: number, value: number, timestamp = '2026-12-01T08:00:00Z'): MonitoringReading => ({ id, value, timestamp, quality: 'good' });

describe('FIX-01 measurement presentation', () => {
  it('keeps genuine temporal gaps and microsecond precision', () => {
    const c = measurementChart([reading(3, 4.2, '2026-12-01T10:00:00Z'), reading(1, 4.1, '2026-12-01T00:00:00Z'), reading(2, 4.15, '2026-12-01T01:00:00Z')])!;
    expect((c.points[1].x - c.points[0].x) / (c.points[2].x - c.points[0].x)).toBeCloseTo(.1);
    expect(c.lower).toBe(0); expect(c.upper).toBeGreaterThanOrEqual(4.2);
    const precise = measurementChart([reading(1, 1, '2026-12-01T00:00:00.000001Z'), reading(2, 2, '2026-12-01T00:00:00.000002Z')])!;
    expect(precise.points[1].x).toBeGreaterThan(precise.points[0].x);
  });
  it.each([0, 4.1, -3])('handles constant values including %s without invented points', value => {
    const c = measurementChart([reading(1, value), reading(2, value, '2026-12-02T08:00:00Z')])!;
    expect(c.constant).toBe(true); expect(c.points).toHaveLength(2);
    expect(c.points.every(p => Number.isFinite(p.y))).toBe(true);
    expect(c.upper).toBeGreaterThan(c.lower); expect(c.ticks.length).toBeGreaterThan(1);
  });
  it('supports a single point, an empty series and invalid observations', () => {
    expect(measurementChart([])).toBeNull();
    expect(measurementChart([reading(1, 3)])!.points).toHaveLength(1);
    const c = measurementChart([reading(1, NaN), reading(2, 2, 'invalid'), reading(3, 0)])!;
    expect(c.omitted).toBe(2); expect(c.points.map(p => p.id)).toEqual([3]);
  });
  it('offers value, unit and exact date through keyboard and hover', () => {
    const fixture = TestBed.createComponent(MeasurementHistoryChartComponent);
    fixture.componentRef.setInput('readings', [reading(1, 4.1, '2026-12-01T08:00:00.123456Z')]);
    fixture.componentRef.setInput('sensorName', 'Pression'); fixture.componentRef.setInput('unit', 'bar'); fixture.detectChanges();
    const region = fixture.nativeElement.querySelector('.chart-region');
    region.dispatchEvent(new KeyboardEvent('keydown', { key: 'Home', bubbles: true })); fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('4,1 bar');
    expect(fixture.nativeElement.textContent).toContain('08:00:00.123456 UTC');
    region.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.tooltip')).toBeNull();
    fixture.nativeElement.querySelector('circle').dispatchEvent(new MouseEvent('mouseenter')); fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.tooltip')).not.toBeNull();
  });
  it('does not merge different sensors, measures or conflicting observation dates', () => {
    const a = { source: 'R102' as const, id: 1, sensor_id: 5, measurement_id: 40, measured_at: '2026-12-01T08:00:00Z', analyzed_at: '', is_alert: true, synthetic: true, explanation: null, statistics: {} };
    const entries = [a, { ...a, id: 2 }, { ...a, id: 3, sensor_id: 6 }, { ...a, id: 4, measurement_id: 41 }, { ...a, id: 5, measured_at: '2026-12-02T08:00:00Z' }];
    const groups = groupAnalysisObservations(entries);
    expect(groups).toHaveLength(4); expect(groups[0].witnesses.map(w => w.id)).toEqual([1, 2]);
    expect(groups.flatMap(g => g.witnesses)).toHaveLength(5); expect(entries).toHaveLength(5);
  });
});
