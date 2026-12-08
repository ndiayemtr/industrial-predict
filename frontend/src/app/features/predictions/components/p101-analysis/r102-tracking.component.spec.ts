import { TestBed, ComponentFixture } from '@angular/core/testing';
import { signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Subject, of, throwError } from 'rxjs';
import { vi } from 'vitest';
import { ProfessionalAuthService } from '../../../auth/professional-auth.service';
import { historyRecord } from '../../models/r102-history.fixture';
import {
  pendingTracking,
  ownedTracking,
  decidedTracking,
} from '../../models/r102-tracking.fixture';
import { R102Tracking } from '../../models/r102-tracking.model';
import { R102TrackingComponent } from './r102-tracking.component';
import { NbToastrService, NbDialogService, NbThemeModule } from '@nebular/theme';

describe('Tracking in the real R102 detail', () => {
  let f: ComponentFixture<R102TrackingComponent>;
  const write = signal(true),
    read = signal(true),
    api = vi.fn();
  const toastr = { success: vi.fn() };
  const dialogClosed = new Subject<{ comment: string } | undefined>();
  const dialogRef = { onClose: dialogClosed, close: vi.fn() };
  const dialogs = { open: vi.fn(() => dialogRef) };
  const profile = signal<{ userId: number; displayName: string | null } | null>({
    userId: 17,
    displayName: null,
  });
  beforeEach(() => {
    write.set(true);
    read.set(true);
    toastr.success.mockReset();
    dialogs.open.mockClear();
    dialogRef.close.mockClear();
    profile.set({ userId: 17, displayName: null });
    api.mockReset().mockReturnValue(of(pendingTracking));
    TestBed.configureTestingModule({
      imports:[NbThemeModule.forRoot({name:'default'})],
      providers: [
        { provide: NbToastrService, useValue: toastr },
        { provide: NbDialogService, useValue: dialogs },
        {
          provide: ProfessionalAuthService,
          useValue: {
            canReadR102: () => read(),
            canTakeR102: () => write(),
            r102Tracking: api,
            profile,
          },
        },
      ],
    });
    f = TestBed.createComponent(R102TrackingComponent);
    f.componentRef.setInput('record', historyRecord);
    f.detectChanges();
  });
  afterEach(() => f.destroy());
  const text = () => f.nativeElement.textContent;
  const takeButton = () =>
    [...f.nativeElement.querySelectorAll('button')].find((b: any) =>
      b.textContent.includes('Prendre en charge'),
    );
  it('explains that decisions do not create interventions automatically and keeps the timezone notice',()=>{
    const text=f.nativeElement.textContent;
    expect(text).toContain('Les décisions de suivi ne créent pas automatiquement d’intervention.');
    expect(text).toContain('Dates affichées dans votre fuseau horaire.');expect(text).not.toContain('Aucune intervention n’est créée.');
  });
  it('renders logical pending, unassigned owner and empty history', () => {
    expect(text()).toContain('Suivi de maintenance');
    expect(text()).toContain('À traiter');
    expect(text()).toContain('Non attribué');
    expect(text()).toContain('Aucun événement de traitement');
    expect(takeButton()).toBeDefined();
    expect(api).toHaveBeenCalledWith(2, 4, 1, { kind: 'read' });
    expect(
      f.nativeElement
        .querySelector('header [data-status="PENDING"]')
        .classList.contains('status-warning'),
    ).toBe(true);
    expect(f.nativeElement.querySelector('.event-count').textContent).toContain('0 événements');
  });
  it('shows a confirmed owner, date and chronological event with no second action', () => {
    api.mockReturnValue(of(ownedTracking));
    f.componentInstance.refresh();
    f.detectChanges();
    expect(text()).toContain('En cours d’analyse');
    expect(text()).toContain('Utilisateur nº17');
    expect(f.nativeElement.querySelector('time').getAttribute('datetime')).toBe(
      ownedTracking.taken_at,
    );
    expect(f.nativeElement.querySelectorAll('.timeline li').length).toBe(1);
    expect(
      f.nativeElement
        .querySelector('header [data-status="UNDER_REVIEW"]')
        .classList.contains('status-info'),
    ).toBe(true);
    expect(f.nativeElement.querySelectorAll('.ownership-summary > div').length).toBe(2);
    expect(f.nativeElement.querySelector('.event-count').textContent).toContain('1 événement');
    expect(
      [...f.nativeElement.querySelectorAll('.transition [data-status]')].map((b: any) =>
        b.getAttribute('data-status'),
      ),
    ).toEqual(['PENDING', 'UNDER_REVIEW']);
    expect(text()).not.toContain('Version du suivi');
    expect(text()).not.toContain('version 1');
    expect(takeButton()).toBeUndefined();
    f.componentInstance.take();
    expect(api.mock.calls.filter((args) => args[3].kind === 'take')).toHaveLength(0);
  });
  it('disables the action in flight and updates state only after a confirmed take', () => {
    const pending = new Subject<R102Tracking>();
    api.mockReturnValueOnce(pending);
    takeButton().click();
    f.componentInstance.take();
    f.detectChanges();
    expect(f.componentInstance.saving()).toBe(true);
    expect(f.componentInstance.notice()).toBe('');
    expect(f.nativeElement.querySelector('button.primary-button').disabled).toBe(true);
    expect(api.mock.calls.filter((args) => args[3].kind === 'take')).toHaveLength(1);
    expect(api).toHaveBeenLastCalledWith(2, 4, 1, { kind: 'take', expectedVersion: 0 });
    pending.next(ownedTracking);
    f.detectChanges();
    expect(toastr.success).toHaveBeenCalledExactlyOnceWith(
      'Prise en charge enregistrée.',
      'Suivi de maintenance',
    );
    expect(f.nativeElement.querySelector('.feedback-success')).toBeNull();
    expect(takeButton()).toBeUndefined();
    expect(f.componentInstance.state()).toEqual(ownedTracking);
  });
  it('keeps readers read-only without hiding the existing state', () => {
    write.set(false);
    f.detectChanges();
    expect(takeButton()).toBeUndefined();
    expect(text()).toContain('lecture seule');
    f.componentInstance.take();
    expect(api.mock.calls.filter((args) => args[3].kind === 'take')).toHaveLength(0);
  });
  it('refreshes on HTTP409, preserves the actual owner and never announces success', () => {
    api
      .mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 409 })))
      .mockReturnValueOnce(of(ownedTracking));
    f.componentInstance.take();
    f.detectChanges();
    expect(f.componentInstance.notice()).toBe('');
    expect(toastr.success).not.toHaveBeenCalled();
    expect(text()).toContain('Le suivi a changé');
    expect(text()).toContain('Utilisateur nº17');
    expect(api).toHaveBeenLastCalledWith(2, 4, 1, { kind: 'read' });
  });
  it.each([403, 503, 0])('shows error %s without a false success or a retrying write', (status) => {
    api.mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status })));
    f.componentInstance.take();
    f.detectChanges();
    expect(f.componentInstance.notice()).toBe('');
    expect(toastr.success).not.toHaveBeenCalled();
    expect(f.nativeElement.querySelector('[role="alert"]')).not.toBeNull();
    expect(takeButton()).toBeUndefined();
  });
  it('renders loading and discards responses after record or permission changes', () => {
    const pending = new Subject<R102Tracking>();
    api.mockReturnValueOnce(pending);
    f.componentInstance.refresh();
    f.detectChanges();
    expect(f.nativeElement.querySelector('app-loading-state')).not.toBeNull();
    expect(takeButton()).toBeUndefined();
    read.set(false);
    f.detectChanges();
    pending.next(ownedTracking);
    expect(f.componentInstance.state()).toBeNull();
    expect(text()).not.toContain('Utilisateur nº17');
  });
  it('does not carry ownership or a pending response to a different detail', () => {
    const pending = new Subject<R102Tracking>();
    api.mockReturnValueOnce(pending);
    f.componentInstance.take();
    api.mockReturnValueOnce(of({ ...pendingTracking, recommendation_id: 2 }));
    f.componentRef.setInput('record', { ...historyRecord, id: 2 });
    f.detectChanges();
    pending.next(ownedTracking);
    expect(f.componentInstance.state()?.recommendation_id).toBe(2);
    expect(f.componentInstance.notice()).toBe('');
  });
  it('uses scoped server identities for every actor without profile lookup or extra request', () => {
    const value = {...decidedTracking('CONFIRM_ACTION', true, 23), identities: [
      {user_id: 17, label: 'Nom complet autorisé'},
      {user_id: 23, label: 'other.actor@example.test'},
    ]};
    api.mockReturnValue(of(value));
    f.componentInstance.refresh(); f.detectChanges();
    const count = api.mock.calls.length;
    profile.set({userId: 99, displayName: 'Unrelated profile'}); f.detectChanges();
    expect(f.nativeElement.querySelector('.ownership-summary').textContent).toContain('Nom complet autorisé');
    const actors = [...f.nativeElement.querySelectorAll('.event-actor')].map((e: any) => e.textContent);
    expect(actors[0]).toContain('Nom complet autorisé');
    expect(actors[1]).toContain('other.actor@example.test');
    expect(text()).not.toContain('Unrelated profile');
    expect(api.mock.calls.length).toBe(count);
  });

  it('keeps unavailable actors technical while displaying a long authorized email', () => {
    const label = 'a'.repeat(180) + '@example.test';
    api.mockReturnValue(of({...decidedTracking('REJECT', true, 23), identities: [{user_id: 17, label}]}));
    f.componentInstance.refresh(); f.detectChanges();
    expect(f.nativeElement.querySelector('.ownership-summary').textContent).toContain(label);
    expect(f.nativeElement.querySelectorAll('.event-actor')[1].textContent).toContain('Utilisateur nº23');
    expect(f.nativeElement.querySelector('.identity-label')).not.toBeNull();
  });

  it('cancels dialogs and discards late confirmation after scope change', () => {
    f.componentInstance.openDecision('REJECT');
    dialogClosed.next(undefined);
    expect(api.mock.calls.filter((args) => args[3].kind === 'decide')).toHaveLength(0);
    f.componentInstance.openDecision('REJECT');
    read.set(false);
    f.detectChanges();
    dialogClosed.next({ comment: 'motif' });
    expect(dialogRef.close).toHaveBeenCalled();
    expect(api.mock.calls.filter((args) => args[3].kind === 'decide')).toHaveLength(0);
  });
  it('refreshes a conflicting final decision without success or repeat submission', () => {
    api
      .mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 409 })))
      .mockReturnValueOnce(of(decidedTracking('CONFIRM_ACTION')));
    f.componentInstance.openDecision('REJECT');
    dialogClosed.next({ comment: 'motif' });
    f.detectChanges();
    expect(toastr.success).not.toHaveBeenCalled();
    expect(f.componentInstance.state()?.status).toBe('ACTION_REQUIRED');
    expect(api).toHaveBeenLastCalledWith(2, 4, 1, { kind: 'read' });
  });
  it.each(['CONFIRM_ACTION', 'REJECT'] as const)(
    'terminal %s stays read-only and shows the decider separately',
    (action) => {
      api.mockReturnValue(of(decidedTracking(action, true, 23)));
      f.componentInstance.refresh();
      f.detectChanges();
      f.componentInstance.openDecision('REJECT');
      f.componentInstance.take();
      expect(dialogs.open).not.toHaveBeenCalled();
      expect(f.nativeElement.querySelector('.ownership-summary').textContent).toContain(
        'Utilisateur nº17',
      );
      expect(f.nativeElement.querySelectorAll('.event-actor')[1].textContent).toContain(
        'Utilisateur nº23',
      );
      expect(
        f.nativeElement
          .querySelector('header [data-status]')
          .classList.contains(action === 'REJECT' ? 'status-danger' : 'status-success'),
      ).toBe(true);
    },
  );
});
