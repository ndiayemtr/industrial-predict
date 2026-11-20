import { provideHttpClient } from '@angular/common/http';
import { provideZoneChangeDetection } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { DemoUsersComponent } from './app/features/dev-users/demo-users.component';

import { provideRouter } from '@angular/router';
import { demoUsersRoutes } from './app/features/dev-users/demo-users.routes';

// Separate transport and session; the equipment route uses the business page.
bootstrapApplication(DemoUsersComponent, {
  providers: [provideZoneChangeDetection({ eventCoalescing: true }), provideHttpClient(), provideRouter(demoUsersRoutes)],
}).catch(() => { document.body.textContent = 'Démonstration locale indisponible.'; });
