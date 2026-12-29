"""B-MES-01 read-only contract: explicit offset, UTC, microseconds and [start,end)."""
from datetime import datetime, timezone
import re

_ISO = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-][0-9]{2}:[0-9]{2})')


class MeasurementTimeError(ValueError):
    def __init__(self, *, field, period=False):
        self.status = 400 if period else 422
        self.code = 'MEASUREMENT_PERIOD_INVALID' if period else 'MEASUREMENT_TIME_INVALID'
        self.field = field
        self.message = ('Le début doit être strictement antérieur à la fin (début inclus, fin exclue).'
            if period else 'Utilisez une date réelle avec fuseau explicite (Z ou ±HH:MM), au plus six décimales et un instant UTC entre les années 0001 et 9999.')
        super().__init__(self.message)

    def detail(self):
        return dict(code=self.code, message=self.message, field=self.field)


def measurement_bound(value, *, field):
    if value is None:
        return None
    try:
        if isinstance(value, str):
            if _ISO.fullmatch(value) is None:
                raise ValueError()
            # fromisoformat accepts out-of-range offset minutes; reject them
            # explicitly instead of silently changing the supplied offset.
            if value[-1] != 'Z' and (int(value[-5:-3]) > 23 or int(value[-2:]) > 59):
                raise ValueError()
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError()
        return value.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        raise MeasurementTimeError(field=field) from None


def measurement_period(start=None, end=None, *, required=False):
    if required and (start is None or end is None):
        raise MeasurementTimeError(field='start_time' if start is None else 'end_time')
    lower = measurement_bound(start, field='start_time')
    upper = measurement_bound(end, field='end_time')
    if lower is not None and upper is not None and lower >= upper:
        raise MeasurementTimeError(field='end_time', period=True)
    return lower, upper
