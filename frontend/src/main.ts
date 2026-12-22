import { Router, NavigationStart, NavigationEnd, NavigationCancel, NavigationError } from '@angular/router';
import { inject, provideAppInitializer } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ProfessionalAuthService } from './app/features/auth/professional-auth.service';
import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { App } from './app/app.component';

performance.mark('ip:angular:start');
bootstrapApplication(App, { ...appConfig, providers: [...appConfig.providers,
  provideAppInitializer(() => {
    performance.measure('ip:angular:initialization', 'ip:angular:start');
    inject(Router).events.subscribe(event => {
      if (event instanceof NavigationStart) performance.mark('ip:navigation:start');
      else if (event instanceof NavigationEnd || event instanceof NavigationCancel || event instanceof NavigationError) {
        performance.measure('ip:navigation', 'ip:navigation:start');
      }
    });
    return firstValueFrom(inject(ProfessionalAuthService).bootstrapSession());
  }),
] })
  .then(() => performance.measure('ip:angular:bootstrap', 'ip:angular:start'))
  .catch(() => {
    document.querySelector('.startup-state')?.setAttribute('aria-busy', 'false');
    document.querySelector('.loading-indicator')?.setAttribute('hidden', '');
    const message = document.getElementById('startup-message');
    if (message) message.textContent = 'Le démarrage a échoué. Réessayez la connexion.';
    const retry = document.getElementById('startup-retry');
    if (retry) retry.hidden = false;
  });
