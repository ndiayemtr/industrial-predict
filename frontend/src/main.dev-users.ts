import { provideHttpClient } from '@angular/common/http';
import { provideZoneChangeDetection } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { DemoUsersComponent } from './app/features/dev-users/demo-users.component';

// Separate entry point: no professional providers, router, OIDC or API proxy.
bootstrapApplication(DemoUsersComponent, {
  providers: [provideZoneChangeDetection({ eventCoalescing: true }), provideHttpClient()],
}).catch(() => { document.body.textContent = 'Démonstration locale indisponible.'; });
