import { Directive, ElementRef, Renderer2, afterEveryRender, inject } from '@angular/core';
import { NbTabsetComponent } from '@nebular/theme';

/** Supplies tab semantics and roving arrow-key focus to the installed Nebular tabset. */
@Directive({ selector: 'nb-tabset[appMonitoringTabs]', standalone: true, host: { '(keydown)': 'onKey($event)' } })
export class MonitoringTabsDirective {
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly renderer = inject(Renderer2);
  private readonly tabset = inject(NbTabsetComponent);
  constructor() { afterEveryRender(() => this.sync()); }
  private controls() { return [...this.host.nativeElement.querySelectorAll<HTMLElement>('.tabset > .tab')]; }
  private sync(): void {
    const root = this.host.nativeElement;
    const list = root.querySelector('.tabset');
    if (!list) return;
    this.renderer.setAttribute(list, 'role', 'tablist');
    this.renderer.setAttribute(list, 'aria-label', 'Informations de surveillance');
    this.renderer.setAttribute(list, 'aria-orientation', 'horizontal');
    const controls = this.controls(), panels = root.querySelectorAll<HTMLElement>('nb-tab');
    this.tabset.tabs?.forEach((tab, index) => {
      const control = controls[index], panel = panels[index];
      if (!control || !panel) return;
      const id = `monitoring-tab-${tab.tabId}`, panelId = `monitoring-panel-${tab.tabId}`;
      for (const [key, value] of Object.entries({ id, role: 'tab', 'aria-controls': panelId,
        'aria-selected': String(tab.active), tabindex: tab.active ? '0' : '-1' })) this.renderer.setAttribute(control, key, value);
      const link = control.querySelector('a');
      if (link) this.renderer.setAttribute(link, 'role', 'presentation');
      for (const [key, value] of Object.entries({ id: panelId, role: 'tabpanel', 'aria-labelledby': id,
        'aria-hidden': String(!tab.active), tabindex: '0' })) this.renderer.setAttribute(panel, key, value);
    });
  }
  activate(id: string): void {
    const tabs = this.tabset.tabs?.toArray() ?? [], index = tabs.findIndex(t => t.tabId === id);
    if (index < 0) return;
    this.tabset.selectTab(tabs[index]);
    this.sync();
    const control = this.controls()[index];
    control?.focus(); control?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
  }
  onKey(event: KeyboardEvent): void {
    const controls = this.controls();
    const target = event.target instanceof HTMLElement ? event.target.closest<HTMLElement>('.tabset > .tab') : null;
    const current = target ? controls.indexOf(target) : -1;
    if (current < 0 || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? controls.length - 1
      : (current + (event.key === 'ArrowRight' ? 1 : -1) + controls.length) % controls.length;
    const tab = this.tabset.tabs.toArray()[next];
    if (tab) this.activate(tab.tabId);
  }
}
