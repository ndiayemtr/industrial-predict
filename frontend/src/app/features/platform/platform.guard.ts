import { inject } from '@angular/core';
import { CanActivateChildFn, Router } from '@angular/router';
import { catchError, map, of } from 'rxjs';
import { PlatformAuthService } from './platform-auth.service';
export const platformGuard: CanActivateChildFn = () => {
  const service = inject(PlatformAuthService),
    router = inject(Router);
  if (!service.authenticated()) return router.createUrlTree(['/administration/connexion']);
  return service.refresh().pipe(
    map(() => true),
    catchError(() => {
      if (!service.authenticated()) return of(router.createUrlTree(['/administration/connexion']));
      service.message.set(
        'Vérification administrative indisponible ou refusée. Réessayez avant de poursuivre.',
      );
      return of(false);
    }),
  );
};
