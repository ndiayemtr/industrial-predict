import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideNoopAnimations } from '@angular/platform-browser/animations';
import {
  NbDialogRef,
  NbDialogModule,
  NbThemeModule,
  NbLayoutModule,
  NbToastrService,
} from '@nebular/theme';
import { of } from 'rxjs';
import { vi } from 'vitest';
import { R102DecisionDialogComponent } from './r102-decision-dialog.component';
import { R102TrackingComponent } from './r102-tracking.component';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { historyRecord } from '../../models/r102-history.fixture';
import { pendingTracking } from '../../models/r102-tracking.fixture';

describe('Decision dialog input and confirmation', () => {
  const ref = { close: vi.fn() };
  beforeEach(() => {
    ref.close.mockReset();
    TestBed.configureTestingModule({
      imports: [NbThemeModule.forRoot({ name: 'default' })],
      providers: [{ provide: NbDialogRef, useValue: ref }],
    });
  });
  it('rejects whitespace, reports validation and closes once with normalized justification', () => {
    const f = TestBed.createComponent(R102DecisionDialogComponent);
    f.componentRef.setInput('action', 'REJECT');
    f.componentRef.setInput('recordId', 1);
    f.detectChanges();
    const c = f.componentInstance;
    c.comment.setValue(' \u00a0\ufeff ');
    c.comment.markAsTouched();
    f.detectChanges();
    expect(f.nativeElement.querySelector('button[type="submit"]').disabled).toBe(true);
    expect(f.nativeElement.querySelector('[role="alert"]')).not.toBeNull();
    c.confirm();
    expect(ref.close).not.toHaveBeenCalled();
    c.comment.setValue('  Motif\r\nsuite  ');
    f.detectChanges();
    f.nativeElement
      .querySelector('form')
      .dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
    c.confirm();
    expect(ref.close).toHaveBeenCalledExactlyOnceWith({ comment: 'Motif\nsuite' });
    f.destroy();
  });
  it('allows an optional confirmation comment and enforces the Unicode length', () => {
    const f = TestBed.createComponent(R102DecisionDialogComponent);
    f.detectChanges();
    const c = f.componentInstance;
    expect(c.valid()).toBe(true);
    c.comment.setValue('🔧'.repeat(501));
    expect(c.valid()).toBe(false);
    c.comment.setValue('🔧'.repeat(500));
    expect(c.valid()).toBe(true);
    expect(c.count()).toBe(500);
    c.comment.setValue('');
    c.confirm();
    expect(ref.close).toHaveBeenCalledWith({ comment: '' });
    f.destroy();
  });
  it('cancels without a decision', () => {
    const f = TestBed.createComponent(R102DecisionDialogComponent);
    f.detectChanges();
    f.componentInstance.cancel();
    expect(ref.close).toHaveBeenCalledExactlyOnceWith();
    f.destroy();
  });
});

@Component({
  standalone: true,
  imports: [NbLayoutModule, R102TrackingComponent],
  template:
    '<nb-layout><nb-layout-column><app-r102-tracking [record]="record" /></nb-layout-column></nb-layout>',
})
class DialogHost {
  record = historyRecord;
}

describe('Real Nebular dialog in the existing Angular layout', () => {
  it('opens a scoped modal and cancels without a POST', () => {
    const api = vi.fn(() => of(pendingTracking));
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    TestBed.configureTestingModule({
      imports: [NbThemeModule.forRoot({ name: 'default' }), NbDialogModule.forRoot()],
      providers: [
        provideNoopAnimations(),
        { provide: NbToastrService, useValue: { success: vi.fn() } },
        {
          provide: ProfessionalAuthService,
          useValue: { canReadR102: () => true, canTakeR102: () => true, r102Tracking: api },
        },
      ],
    });
    const f = TestBed.createComponent(DialogHost);
    f.detectChanges();
    const button = [...f.nativeElement.querySelectorAll('button')].find((b: any) =>
      b.textContent.includes('Rejeter'),
    );
    button.click();
    f.detectChanges();
    const modal = document.querySelector('app-r102-decision-dialog');
    expect(modal).not.toBeNull();
    expect(modal?.textContent).toContain('Recommandation #1');
    const cancel = [...modal!.querySelectorAll('button')].find((b) =>
      b.textContent?.includes('Annuler'),
    )!;
    cancel.click();
    f.detectChanges();
    expect(document.querySelector('app-r102-decision-dialog')).toBeNull();
    expect(api).toHaveBeenCalledTimes(1);
    f.destroy();
    vi.restoreAllMocks();
  });
});
