import { provideZoneChangeDetection } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { Rbac042PreviewComponent } from './app/features/auth/testing/rbac042-preview';

bootstrapApplication(Rbac042PreviewComponent, {
  providers: [provideZoneChangeDetection({eventCoalescing: true})],
}).catch(() => { document.body.textContent = 'Prévisualisation locale indisponible.'; });
