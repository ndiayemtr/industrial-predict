import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { severityLabel } from './alerts.model';

@Component({ selector: 'app-alert-badge', standalone: true, changeDetection: ChangeDetectionStrategy.OnPush,
  template: `<span [class]="'badge tone-' + tone()">{{ label() }}</span>`,
  styleUrl: '../maintenance/components/maintenance-badge.component.scss' })
export class AlertBadgeComponent {
  readonly kind = input.required<'severity' | 'status'>();
  readonly value = input.required<string | null>();
  readonly label = computed(() => this.kind() === 'status' ? this.value() === 'NEW' ? 'Nouvelle' : 'Acquittée' : severityLabel(this.value()));
  readonly tone = computed(() => this.kind() === 'status' ? this.value() === 'NEW' ? 'warning' : 'info'
    : ({ critical: 'danger', high: 'warning', medium: 'info', low: 'basic' } as Record<string, string>)[this.value() ?? ''] ?? 'basic');
}
