from collections import Counter
import hashlib
from zipfile import ZipFile

import pytest

from experiments import cmapss_fd001 as fd


def records(engine, cycles=130):
    return b"\n".join(
        f"{engine} {cycle} ".encode() + b" ".join(str(cycle + column).encode() for column in range(24))
        for cycle in range(1, cycles + 1)
    )


def test_partitions_cover_each_engine_once_and_keep_holdouts_fixed():
    parts = fd.partitions()
    assert {name: len(ids) for name, ids in parts.items()} == {
        "train": 50, "validation": 15, "calibration": 20, "internal_test": 15,
    }
    assert Counter(engine for ids in parts.values() for engine in ids) == Counter(range(1, 101))
    assert parts["validation"] == [6, 9, 11, 12, 23, 29, 35, 43, 61, 62, 65, 76, 81, 95, 96]
    assert all(40 <= fd.prefix_cycle(engine) <= 120 for engine in range(1, 101))


@pytest.mark.parametrize("raw", [
    b"1 1 5",
    b"1 1 " + b"nan " * 24,
    records(1, 1) + b"\n" + records(1, 1),
    records(1, 3).splitlines()[1],
])
def test_parser_rejects_invalid_values_and_noncontiguous_cycles(raw):
    with pytest.raises(ValueError):
        fd.parse_trajectories(raw)


def test_label_alignment_requires_one_positive_integer_for_each_test_engine():
    raw = b"\n".join(str(value).encode() for value in range(100, 0, -1))
    labels = fd.parse_official_labels(raw)
    assert (len(labels), labels[1], labels[100]) == (100, 100, 1)
    for malformed in (raw + b"\n1", b"0\n" + raw.split(b"\n", 1)[1], raw.replace(b"100", b"1 2", 1)):
        with pytest.raises(ValueError):
            fd.parse_official_labels(malformed)


def test_future_changes_do_not_affect_features():
    trajectory = fd.parse_trajectories(records(1))[1]
    before = fd.features_at(trajectory[:30], 30)
    after = fd.features_at(trajectory[:30] + [(1e9,) * 24] * 40, 30)
    assert before == after
    assert tuple(before) == fd.FEATURE_NAMES and len(before) == 67
    assert (before["sensor_01_last"], before["sensor_01_mean30"], before["sensor_01_delta30"]) == (33, 18.5, 29)
    assert fd.rul_cycles(130, 30) == 100
    assert fd.rul_cycles(130, 130) == 0
    with pytest.raises(ValueError):
        fd.features_at(trajectory, 29)


def test_development_preparation_reads_only_train_and_respects_prefixes(tmp_path, monkeypatch):
    archive_path = tmp_path / "fixture.zip"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("train_FD001.txt", b"\n".join(records(i) for i in range(1, 101)))
        archive.writestr("test_FD001.txt", "intentionally unreadable")
        archive.writestr("RUL_FD001.txt", "intentionally unreadable")
    with pytest.raises(ValueError, match="SHA-256"):
        next(fd.development_examples(archive_path, "train"))
    monkeypatch.setattr(fd, "ARCHIVE_SHA256", hashlib.sha256(archive_path.read_bytes()).hexdigest())
    train = list(fd.development_examples(archive_path, "train"))
    calibration = list(fd.development_examples(archive_path, "calibration"))
    assert {engine for engine, *_ in train} == set(fd.partitions()["train"])
    assert len(calibration) == 20
    for engine, cycle, features, target in calibration:
        assert engine in fd.partitions()["calibration"]
        assert cycle == features["cycle"] == fd.prefix_cycle(engine)
        assert target == 130 - cycle
    assert max(cycle for _, cycle, _, _ in train) == 125
    assert fd.age_baseline([60, 90, 120], 75) == 30
    assert fd.age_baseline([60, 90, 120], 120) is None
