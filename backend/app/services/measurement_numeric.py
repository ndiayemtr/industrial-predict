"""B-MES-02 native JSON numbers and binary64 storage; no CSV text conversion."""
import math
from pydantic_core import PydanticCustomError


def finite_measurement_number(value):
    if type(value) not in (int, float):
        raise PydanticCustomError('measurement_number_type',
            'Un nombre JSON est requis ; les booléens et chaînes ne sont pas acceptés.')
    try:
        number = float(value)
    except (OverflowError, ValueError):
        raise PydanticCustomError('measurement_number_range',
            'Ce nombre dépasse la plage du stockage en double précision.') from None
    if not math.isfinite(number):
        raise PydanticCustomError('measurement_number_non_finite',
            'La valeur doit être finie : NaN, Infinity et -Infinity sont interdits.')
    if type(value) is int and int(number) != value:
        raise PydanticCustomError('measurement_number_precision',
            'Cet entier ne peut pas être stocké en double précision sans perte.')
    return number  # No decimal rounding, clipping or signed-zero normalization.


class MeasurementNumericReadError(ValueError):
    status = 503

    def detail(self):
        return dict(code='MEASUREMENT_VALUE_UNAVAILABLE',
            message='Une valeur numérique de mesure est invalide. Aucun résultat de remplacement n’est fourni.')


def numeric_validation_error(error):
    return any(item['loc'] and item['loc'][-1] == 'value'
        and str(item['type']).startswith('measurement_number_') for item in error.errors())


def measurement_document(row):
    from pydantic import ValidationError
    from app.schemas.measurement import MeasurementRead
    try:
        return MeasurementRead.model_validate(row).model_dump(mode='json')
    except ValidationError as error:
        if numeric_validation_error(error):
            raise MeasurementNumericReadError() from None
        raise
