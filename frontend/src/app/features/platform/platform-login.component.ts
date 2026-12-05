import { Component, inject, OnInit } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { PlatformAuthService } from './platform-auth.service';
import { NbCardModule } from '@nebular/theme';
@Component({
  selector: 'app-platform-login',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, NbCardModule],
  styleUrl: '../auth/pages/professional-login/professional-login.component.scss',
  templateUrl: './platform-login.component.html',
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
    this.auth.login(email, password).subscribe({
      next: () => void this.router.navigateByUrl('/administration'),
      error: () => {},
    });
  }
}
