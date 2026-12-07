import { Component, inject, Input, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { NbCardModule, NbDialogRef } from '@nebular/theme';
import {
  DecisionAction,
  normalizeTrackingComment,
  MAX_TRACKING_COMMENT,
} from '../../models/r102-tracking.model';

@Component({
  selector: 'app-r102-decision-dialog',
  standalone: true,
  imports: [NbCardModule, ReactiveFormsModule],
  templateUrl: './r102-decision-dialog.component.html',
  styleUrl: './r102-decision-dialog.component.scss',
})
export class R102DecisionDialogComponent {
  @Input() action: DecisionAction = 'CONFIRM_ACTION';
  @Input() recordId = 0;
  private readonly ref = inject(NbDialogRef<R102DecisionDialogComponent>);
  readonly submitted = signal(false);
  readonly max = MAX_TRACKING_COMMENT;
  readonly comment = new FormControl('', {
    nonNullable: true,
    validators: [
      (control) => {
        try {
          normalizeTrackingComment(control.value);
          return null;
        } catch {
          return { invalidComment: true };
        }
      },
    ],
  });
  readonly form = new FormGroup({ comment: this.comment });
  get rejecting(): boolean {
    return this.action === 'REJECT';
  }
  count(): number {
    return Array.from(this.comment.value).length;
  }
  valid(): boolean {
    if (this.comment.invalid) return false;
    return !this.rejecting || normalizeTrackingComment(this.comment.value) !== null;
  }
  confirm(): void {
    this.comment.markAsTouched();
    if (!this.valid() || this.submitted()) return;
    this.submitted.set(true);
    this.ref.close({ comment: normalizeTrackingComment(this.comment.value) ?? '' });
  }
  cancel(): void {
    if (!this.submitted()) this.ref.close();
  }
}
