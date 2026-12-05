import { Component, inject, OnInit } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { PlatformAuthService } from './platform-auth.service';
@Component({
  selector: 'app-platform-login',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  styleUrl: './platform.component.scss',
  template: ` <main class="platform-page">
    <h1>Administration de plateforme</h1>
    <p>Connexion administrative distincte des accès aux entreprises clientes.</p>
    @if (auth.message()) {
      <p role="status">{{ auth.message() }}</p>
    }
    <form [formGroup]="form" (ngSubmit)="login()">
      <label for="platform-email">Adresse du compte de plateforme</label
      ><input id="platform-email" type="email" autocomplete="username" formControlName="email" />
      <label for="platform-password">Mot de passe</label
      ><input
        id="platform-password"
        type="password"
        autocomplete="current-password"
        formControlName="password"
      />
      <button class="primary-button" [disabled]="auth.busy() || !auth.ready() || form.invalid">
        {{ auth.busy() ? 'Connexion en cours…' : 'Se connecter à l’administration' }}
      </button>
    </form>
    @if (!auth.ready() && !auth.busy()) {
      <button type="button" class="secondary-button" (click)="auth.initialize()">
        Vérifier la disponibilité
      </button>
    }
    <a routerLink="/connexion">Connexion à l’espace entreprise</a>
  </main>`,
})
export class PlatformLoginComponent implements OnInit {
  readonly auth = inject(PlatformAuthService);
  private readonly router = inject(Router);
  readonly form = new FormGroup({
    email: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.email],
    }),
    password: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(128)],
    }),
  });
  ngOnInit() {
    this.auth.initialize();
  }
  login() {
    if (this.form.invalid || this.auth.busy() || !this.auth.ready()) return;
    const { email, password } = this.form.getRawValue();
    this.form.controls.password.setValue('');
    this.auth
      .login(email, password)
      .subscribe({
        next: () => void this.router.navigateByUrl('/administration'),
        error: () => {},
      });
  }
}
