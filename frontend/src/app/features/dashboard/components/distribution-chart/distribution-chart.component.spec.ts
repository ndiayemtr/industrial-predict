import { TestBed } from '@angular/core/testing';
import { DistributionChartComponent } from './distribution-chart.component';

describe('DistributionChartComponent', () => {
  it('resolves all semantic categories without CSS variables or ordinal color overrides', () => {
    const fixture = TestBed.createComponent(DistributionChartComponent);
    fixture.componentRef.setInput('title', 'Catégories isolées, absentes du jeu DEV');
    fixture.componentRef.setInput('businessView', true);
    fixture.componentRef.setInput('items', [
      { label: 'Efficace', count: 1, tone: 'success' },
      { label: 'Partiellement efficace', count: 1, tone: 'warning' },
      { label: 'Inefficace', count: 1, tone: 'danger' },
      { label: 'Données insuffisantes', count: 1, tone: 'neutral' },
      { label: 'Préventive', count: 1, tone: 'info' },
      { label: 'Corrective', count: 1, tone: 'warning' },
    ]);
    fixture.detectChanges();
    const rows = [...fixture.nativeElement.querySelectorAll('li')] as HTMLElement[];
    const colors = rows.map(
      (row) => getComputedStyle(row.querySelector('.bar-track span')!).backgroundColor,
    );
    expect(new Set(colors.slice(0, 5)).size).toBe(5);
    expect(colors.every((color) => color !== '' && color !== 'rgba(0, 0, 0, 0)')).toBe(true);
    expect(colors[1]).toBe(colors[5]);
    for (const row of rows) {
      expect(row.textContent).toContain('1');
      expect(row.querySelector('.category-marker')).toBeNull();
    }
  });
  it('uses the category total in Analytics, with semantic tones and no ordinals', () => {
    const f = TestBed.createComponent(DistributionChartComponent);
    f.componentRef.setInput('title', 'Évaluations');
    f.componentRef.setInput('businessView', true);
    f.componentRef.setInput('items', [
      { label: 'Efficace', count: 1, tone: 'success' },
      { label: 'Données insuffisantes', count: 3, tone: 'neutral' },
    ]);
    f.detectChanges();
    expect(f.nativeElement.querySelector('.category-marker')).toBeNull();
    expect(f.nativeElement.querySelector('li').getAttribute('data-tone')).toBe('success');
    expect(f.nativeElement.querySelector('.bar-track span').style.width).toBe('25%');
    expect(f.nativeElement.querySelector('strong').textContent).toContain('25 %');
    f.componentRef.setInput('items', [
      { label: 'Inconnue', count: null },
      { label: 'Connue', count: 1 },
    ]);
    f.detectChanges();
    expect(f.componentInstance.percent(1)).toBe('—');
    expect(f.componentInstance.width(1)).toBe(0);
    expect(f.nativeElement.querySelector('strong').textContent).toContain('Non renseigné');
  });
  it.each([
    [null, 'Non renseigné'],
    [undefined, 'Non renseigné'],
    [0, '0'],
    [12, '12'],
    [NaN, 'NaN'],
  ])('preserves the visible counter %s as %s', (value, expected) => {
    const fixture = TestBed.createComponent(DistributionChartComponent);
    fixture.componentRef.setInput('title', 'Statuts');
    fixture.componentRef.setInput('items', [{ label: 'Catégorie API', count: value }]);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('strong').textContent).toBe(expected);
  });
  it('renders exact accessible labels and counts; bar lengths do not claim a business percentage', () => {
    const fixture = TestBed.createComponent(DistributionChartComponent);
    const items = [
      { label: 'Opérationnel', count: 8 },
      { label: 'Inconnu API', count: 4 },
      { label: 'En maintenance', count: 0 },
    ];
    const snapshot = JSON.stringify(items);
    fixture.componentRef.setInput('title', 'Statuts');
    fixture.componentRef.setInput('items', items);
    fixture.detectChanges();
    const rows = fixture.nativeElement.querySelectorAll('li');
    expect(rows).toHaveLength(3);
    expect(rows[1].textContent).toContain('Inconnu API');
    expect([...rows].map((row: Element) => row.querySelector('strong')!.textContent)).toEqual([
      '8',
      '4',
      '0',
    ]);
    expect(rows[0].querySelector('.bar-track').getAttribute('aria-hidden')).toBe('true');
    expect(rows[1].querySelector('.bar-track span').style.width).toBe('50%');
    expect(rows[2].querySelector('.bar-track span').style.width).toBe('0%');
    expect(
      [...rows].map((row: Element) => row.querySelector('.category-marker')!.textContent),
    ).toEqual(['1', '2', '3']);
    expect(fixture.nativeElement.querySelector('.chart-legend').open).toBe(false);
    expect(fixture.nativeElement.querySelector('.chart-note').textContent).toContain(
      'sans indiquer une gravité',
    );
    expect(JSON.stringify(items)).toBe(snapshot);
  });
  it('does not describe an unknown effectif as zero', () => {
    const fixture = TestBed.createComponent(DistributionChartComponent);
    fixture.componentRef.setInput('title', 'Statuts');
    fixture.componentRef.setInput('items', [{ label: 'Inconnu', count: null }]);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('strong').textContent).toBe('Non renseigné');
    expect(fixture.nativeElement.textContent).not.toContain('Aucun effectif');
  });
  it('keeps empty and all-zero distributions distinct without invalid geometry', () => {
    const fixture = TestBed.createComponent(DistributionChartComponent);
    fixture.componentRef.setInput('title', 'Statuts');
    fixture.componentRef.setInput('items', []);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Aucune catégorie');
    fixture.componentRef.setInput('items', [{ label: 'Actif', count: 0 }]);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('Aucun effectif');
    expect(fixture.componentInstance.width(0)).toBe(0);
  });
});
