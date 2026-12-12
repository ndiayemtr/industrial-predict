import { HttpErrorResponse } from '@angular/common/http';

export function monitoringError(error: unknown): string {
  const status = error instanceof HttpErrorResponse ? error.status : 0;
  return status === 401 ? 'Session expirée. Reconnectez-vous.'
    : status === 403 ? 'Accès refusé : vérifiez l’entreprise et vos permissions de lecture.'
    : status === 404 ? 'Cet équipement est indisponible dans l’entreprise active.'
    : status === 422 ? 'Les filtres demandés ne sont pas valides.'
    : 'Les données de surveillance sont indisponibles. Vous pouvez réessayer.';
}
