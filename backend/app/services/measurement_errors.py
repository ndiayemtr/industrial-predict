"""Stable public write failures; never derive messages from SQL text."""
class MeasurementWriteError(ValueError):
    def __init__(self, code, message, *, status=409):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status

    def detail(self):
        return dict(code=self.code, message=self.message)


def sensor_unavailable():
    return MeasurementWriteError('MEASUREMENT_SENSOR_UNAVAILABLE',
        'Le rattachement du capteur est indisponible. Vérifiez le contexte industriel.')


def concurrent_write():
    return MeasurementWriteError('MEASUREMENT_CONCURRENT_WRITE',
        'Un conflit de transaction est survenu. Actualisez les données avant toute nouvelle soumission.')


def storage_failure(*, uncertain=False):
    return MeasurementWriteError('MEASUREMENT_WRITE_UNCONFIRMED' if uncertain else 'MEASUREMENT_STORAGE_UNAVAILABLE',
        'L’enregistrement n’a pas pu être confirmé. Vérifiez les données avant toute nouvelle soumission.'
        if uncertain else 'L’opération est indisponible. Aucun enregistrement n’est confirmé.', status=503)


def integrity_failure(error):
    original = error.orig
    state = getattr(original, 'sqlstate', None) or getattr(original, 'pgcode', None)
    diag = getattr(original, 'diag', None)
    if state == '23503' and getattr(diag, 'table_name', None) == 'measurements':
        return sensor_unavailable()
    if state == '23505':
        return MeasurementWriteError('MEASUREMENT_UNIQUENESS_CONFLICT',
            'Une contrainte d’unicité empêche l’opération. Vérifiez les données existantes.')
    return MeasurementWriteError('MEASUREMENT_CONSTRAINT_CONFLICT',
        'Les données ne respectent pas une contrainte de mesure. Vérifiez la saisie et le rattachement.')
