"""Missing CSV evidence only; no production resources or prior suites rerun."""
from types import SimpleNamespace

import pytest

from app.services.ingestion import IngestionError
from app.services import ingestion_csv
from ingestion.test_csv import CONFIG, HEADER, ROW, envelope


def test_real_reordering_and_equivalent_offsets_keep_each_csv_event_identity():
    second = ROW.replace('08:00:00Z', '08:01:00.123456Z').replace('42.125', '43.25')
    original = ingestion_csv.parse_file(envelope(HEADER + ROW + second), CONFIG)[0]
    reordered = ingestion_csv.parse_file(envelope(
        HEADER + second.replace('08:01:00.123456Z', '09:01:00.123456+01:00')
        + ROW.replace('08:00:00Z', '07:00:00-01:00'), filename='renamed.csv'), CONFIG)[0]
    assert [e.event_id for e in original.events] == [e.event_id for e in reversed(reordered.events)]
    assert {e.event_id: e.model_dump() for e in original.events} == {
        e.event_id: e.model_dump() for e in reordered.events}


@pytest.mark.parametrize('quality', ['good', 'suspect', 'bad', 'missing', 'estimated'])
def test_each_quality_traverses_csv_without_promotion(quality):
    result = ingestion_csv.parse_file(envelope(HEADER + ROW.replace('suspect', quality)), CONFIG)
    assert not result[4]
    assert result[0].events[0].quality == quality and result[0].events[0].value == 42.125


@pytest.mark.parametrize('value', ['Infinity', '-Infinity', '-NaN', 'false', 'null'])
def test_additional_csv_invalid_numeric_lexemes_are_not_coerced(value):
    batch, _, total, _, errors, _ = ingestion_csv.parse_file(
        envelope(HEADER + ROW.replace('42.125', value)), CONFIG)
    assert batch is None and total == 1
    assert errors == [dict(row=2, field='value', code='CSV_NUMBER_FORMAT')]


@pytest.mark.parametrize('stamp', [
    '2026-12-23T08:00:00.1234567Z',
    '2026-12-23T08:00:00+25:00',
    '2026-02-30T08:00:00Z',
])
def test_csv_dates_reject_excess_precision_bad_offset_and_invalid_calendar(stamp):
    result = ingestion_csv.parse_file(envelope(HEADER + ROW.replace('2026-12-23T08:00:00Z', stamp)), CONFIG)
    assert result[0] is None
    assert result[4] == [dict(row=2, field='observed_at', code='CSV_CANONICAL_INVALID')]


def test_csv_parse_deadline_is_explicit_without_a_real_wait(monkeypatch):
    ticks = iter([0, 4])
    # Replace this module's reference, not the global clock used by drivers/test tools.
    monkeypatch.setattr(ingestion_csv, 'time', SimpleNamespace(monotonic=lambda: next(ticks)))
    with pytest.raises(IngestionError) as failure:
        ingestion_csv.parse_file(envelope(), CONFIG)
    assert failure.value.status == 408
    assert failure.value.detail['code'] == 'CSV_PARSE_TIMEOUT'
