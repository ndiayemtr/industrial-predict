"""ING-01.2 strict, versioned admission contracts. No resources at import time."""
from datetime import datetime, timezone
import json
import math
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Identifier = Annotated[str, Field(min_length=1, max_length=100, pattern=r'^[A-Za-z0-9][A-Za-z0-9_.:-]*$')]
Positive = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


class StrictContract(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, hide_input_in_errors=True)


class Event(StrictContract):
    event_id: Identifier
    sensor_ref: Identifier
    observed_at: datetime
    value: float
    unit: Annotated[str, Field(min_length=1, max_length=30)]
    quality: Literal['good', 'suspect', 'bad', 'missing', 'estimated']

    @field_validator('observed_at', mode='before')
    @classmethod
    def instant(cls, value):
        if isinstance(value, str):
            if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)', value):
                raise ValueError('TIMESTAMP_OFFSET_AND_MICROSECOND_PRECISION_REQUIRED')
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if type(value) is not datetime or value.utcoffset() is None:
            raise ValueError('TIMESTAMP_OFFSET_REQUIRED')
        try:
            return value.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            raise ValueError('TIMESTAMP_OUT_OF_RANGE') from None

    @field_validator('value', mode='before')
    @classmethod
    def finite(cls, value):
        if type(value) not in (int, float):
            raise ValueError('FINITE_NUMBER_REQUIRED')
        try:
            number = float(value)
        except (OverflowError, ValueError):
            raise ValueError('FINITE_NUMBER_REQUIRED') from None
        if not math.isfinite(number):
            raise ValueError('FINITE_NUMBER_REQUIRED')
        if type(value) is int and int(number) != value:
            raise ValueError('NUMBER_PRECISION_LOSS')
        return 0.0 if number == 0 else number


class BatchCommand(StrictContract):
    schema_version: Literal['ingestion-v1']
    batch_key: Identifier
    events: Annotated[list[Event], Field(min_length=1, max_length=1000)]


class Mapping(StrictContract):
    sensor_id: Positive
    unit: Annotated[str, Field(min_length=1, max_length=30)]


class SourceCommand(StrictContract):
    company_id: Positive
    name: Annotated[str, Field(min_length=1, max_length=150)]
    data_origin: Literal['synthetic_test', 'declared_external']
    mapping: Annotated[dict[Identifier, Mapping], Field(min_length=1, max_length=100)]
    access_mode: Literal['API_CSV', 'CSV_ONLY'] = 'API_CSV'
    permissions: Annotated[list[Literal['measurements:ingest', 'ingestion:read']], Field(max_length=2)]
    max_rows: Annotated[int, Field(ge=1, le=1000)] = 100
    max_bytes: Annotated[int, Field(ge=1024, le=1048576)] = 65536
    batches_per_minute: Annotated[int, Field(ge=1, le=600)] = 60
    max_age_seconds: Annotated[int, Field(ge=1, le=315360000)] = 2592000
    future_tolerance_seconds: Annotated[int, Field(ge=0, le=300)] = 30
    retention_days: Annotated[int, Field(ge=1, le=3650)] = 365

    @model_validator(mode='after')
    def distinct(self):
        if self.access_mode == 'CSV_ONLY' and self.permissions or self.access_mode == 'API_CSV' and not self.permissions:
            raise ValueError('SOURCE_ACCESS_MODE_PERMISSIONS')
        if len(set(self.permissions)) != len(self.permissions):
            raise ValueError('DUPLICATE_PERMISSION')
        return self


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def parse_json(raw):
    """Reject duplicate keys and non-standard JSON constants before Pydantic."""
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('DUPLICATE_JSON_KEY')
            result[key] = value
        return result
    def constant(_):
        raise ValueError('NON_FINITE_JSON')
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
