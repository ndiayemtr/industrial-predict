import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { NbCardModule } from '@nebular/theme';

@Component({
  selector: 'app-not-found',
  standalone: true,
  imports: [RouterLink, NbCardModule],
  templateUrl: './not-found.component.html',
  styleUrl: './not-found.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class NotFoundComponent {
  readonly accessDenied = inject(ActivatedRoute).snapshot.data['accessDenied'] === true;
}
