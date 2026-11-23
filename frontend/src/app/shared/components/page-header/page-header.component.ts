import { ChangeDetectionStrategy, Component, inject, input } from '@angular/core';

import { ProfessionalAuthService } from '../../../features/auth/professional-auth.service';

@Component({
  selector: 'app-page-header',
  standalone: true,
  templateUrl: './page-header.component.html',
  styleUrl: './page-header.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageHeaderComponent {
  readonly auth = inject(ProfessionalAuthService);
  readonly readActions = input(false);
  readonly writeActions = input(false);
  readonly title = input.required<string>();
  readonly description = input<string>();
}
