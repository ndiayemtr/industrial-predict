import { UserIdentityPipe } from '../../shared/identity/user-identity.pipe';
import { Component, inject, signal, effect, OnInit, OnDestroy } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { NbCardModule } from '@nebular/theme';
import { LoadingStateComponent } from '../../shared/components/loading-state/loading-state.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { ErrorStateComponent } from '../../shared/components/error-state/error-state.component';
import { IconComponent } from '../../shared/ui/icon/icon.component';
import { PlatformAuthService } from './platform-auth.service';
import { PlatformAccess, CompanyRow, AdminRow, Slice, PlatformDelta } from './platform.model';
@Component({
  selector: 'app-platform-admin',
  standalone: true,
  imports: [UserIdentityPipe,
    ReactiveFormsModule,
    RouterLink,
    NbCardModule,
    LoadingStateComponent,
    EmptyStateComponent,
    ErrorStateComponent,
    IconComponent,
  ],
  templateUrl: './platform-admin.component.html',
  styleUrl: './platform.component.scss',
})
export class PlatformAdminComponent implements OnInit, OnDestroy {
  readonly auth = inject(PlatformAuthService);
  readonly companies = signal<Slice<CompanyRow> | null>(null);
  readonly administrators = signal<Slice<AdminRow> | null>(null);
  readonly company = signal<number | null>(null);
  readonly user = signal<number | null>(null);
  readonly access = signal<PlatformAccess | null>(null);
  readonly busy = signal(false);
  readonly error = signal('');
  readonly notice = signal('');
  readonly confirming = signal(false);
  readonly selected = signal<ReadonlySet<string>>(new Set());
  readonly reason = new FormControl('', {
    nonNullable: true,
    validators: [Validators.minLength(8), Validators.maxLength(500), Validators.required],
  });
  private requests = new Subscription();
  private epoch = 0;
  constructor() {
    effect(() => {
      if (!this.auth.profile()) {
        this.reset();
        this.company.set(null);
        this.user.set(null);
        this.access.set(null);
        this.companies.set(null);
        this.administrators.set(null);
        this.selected.set(new Set());
      }
    });
  }
  userLabel(id: number): string | null | undefined { return this.administrators()?.items.find(user => user.user_id === id)?.displayName; }
  ngOnInit() {
    this.loadCompanies();
  }
  private reset() {
    this.epoch++;
    this.requests.unsubscribe();
    this.requests = new Subscription();
    this.busy.set(false);
    this.error.set('');
    this.notice.set('');
    this.confirming.set(false);
    this.reason.setValue('');
  }
  private failure(error: unknown) {
    const status = error instanceof HttpErrorResponse ? error.status : null;
    this.error.set(
      status === 412
        ? 'Les permissions ont changé. Rechargez le détail.'
        : status === 428
          ? 'Une connexion récente ou une version valide est requise.'
          : status === 403
            ? 'Cette opération administrative n’est pas autorisée.'
            : 'Opération non confirmée. Rechargez avant de réessayer.',
    );
    this.busy.set(false);
    this.confirming.set(false);
  }
  loadCompanies(page = 1) {
    this.reset();
    this.company.set(null);
    this.user.set(null);
    this.access.set(null);
    this.administrators.set(null);
    this.companies.set(null);
    this.busy.set(true);
    const epoch = this.epoch;
    this.requests.add(
      this.auth.listCompanies(page).subscribe({
        next: (v) => {
          if (epoch === this.epoch) {
            this.companies.set(v);
            this.busy.set(false);
          }
        },
        error: (e) => {
          if (epoch === this.epoch) this.failure(e);
        },
      }),
    );
  }
  selectCompany(id: number, page = 1) {
    this.reset();
    this.company.set(id);
    this.user.set(null);
    this.access.set(null);
    this.administrators.set(null);
    this.busy.set(true);
    const epoch = this.epoch;
    this.requests.add(
      this.auth.listAdmins(id, page).subscribe({
        next: (v) => {
          if (epoch === this.epoch) {
            this.administrators.set(v);
            this.busy.set(false);
          }
        },
        error: (e) => {
          if (epoch === this.epoch) this.failure(e);
        },
      }),
    );
  }
  selectUser(id: number) {
    const company = this.company();
    if (!company) return;
    this.reset();
    this.user.set(id);
    this.access.set(null);
    this.busy.set(true);
    const epoch = this.epoch;
    this.requests.add(
      this.auth.permissions(company, id).subscribe({
        next: (v) => {
          if (epoch === this.epoch) {
            this.access.set(v);
            this.selected.set(new Set(v.assignedPermissions));
            this.busy.set(false);
          }
        },
        error: (e) => {
          if (epoch === this.epoch) this.failure(e);
        },
      }),
    );
  }
  choices(): string[] {
    const a = this.access();
    return a
      ? [
          ...new Set([
            ...a.assignedPermissions,
            ...a.addablePermissions,
            ...a.removablePermissions,
          ]),
        ].sort()
      : [];
  }
  editable(p: string): boolean {
    const a = this.access();
    return (
      !!a &&
      (a.assignedPermissions.includes(p)
        ? a.removablePermissions.includes(p)
        : a.addablePermissions.includes(p)) &&
      a.userId !== this.auth.profile()?.userId
    );
  }
  toggle(p: string, event: Event) {
    if (!this.editable(p) || this.busy() || this.confirming()) return;
    const on = (event.target as HTMLInputElement).checked;
    this.selected.update((old) => {
      const next = new Set(old);
      on ? next.add(p) : next.delete(p);
      return next;
    });
  }
  change(): PlatformDelta {
    const assigned = new Set(this.access()?.assignedPermissions ?? []);
    return {
      add: [...this.selected()].filter((p) => !assigned.has(p)),
      remove: [...assigned].filter((p) => !this.selected().has(p)),
      reason: this.reason.value,
    };
  }
  confirm() {
    const c = this.change();
    if (
      this.busy() ||
      this.reason.invalid ||
      (!c.add.length && !c.remove.length) ||
      c.reason !== c.reason.trim() ||
      /[\x00-\x1f\x7f]/.test(c.reason)
    )
      return;
    this.confirming.set(true);
    this.error.set('');
  }
  save() {
    const previous = this.access();
    if (!previous || !this.confirming() || this.busy()) return;
    this.busy.set(true);
    const epoch = this.epoch;
    this.requests.add(
      this.auth.patch(previous, this.change()).subscribe({
        next: (v) => {
          if (epoch !== this.epoch) return;
          this.access.set(v.access);
          this.selected.set(new Set(v.access.assignedPermissions));
          this.reason.setValue('');
          this.confirming.set(false);
          this.busy.set(false);
          this.notice.set(
            v.changed
              ? `Modification enregistrée. Audit ${v.auditEventId} ; ${v.revokedSessions} session(s) révoquée(s).`
              : 'Aucune modification nécessaire.',
          );
        },
        error: (e) => {
          if (epoch === this.epoch) this.failure(e);
        },
      }),
    );
  }
  ngOnDestroy() {
    this.requests.unsubscribe();
    this.epoch++;
  }
}
