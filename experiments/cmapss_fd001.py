"""FD001 qualification and preparation. The CLI only inspects an existing ZIP."""

import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
from math import isfinite
from pathlib import Path
from statistics import fmean, median
from zipfile import ZipFile


ARCHIVE_SHA256 = "74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f"
PARTITION_SEED = 801
PREFIX_SEED = 802
MODEL_SEED = 42
BOOTSTRAP_SEED = 803
WINDOW = 30
PARTITION_SIZES = (("train", 50), ("validation", 15), ("calibration", 20), ("internal_test", 15))
ENGINE_IDS = frozenset(range(1, 101))
SETTINGS = tuple(f"setting_{i:02}" for i in range(1, 4))
SENSORS = tuple(f"sensor_{i:02}" for i in range(1, 22))
FEATURE_NAMES = ("cycle", *SETTINGS,
                 *(f"{sensor}_{stat}" for sensor in SENSORS for stat in ("last", "mean30", "delta30")))
MEMBERS = ("readme.txt", "train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt")


def seed_digest(seed, engine_id):
    return sha256(f"FD001:{seed}:{engine_id}".encode("ascii")).digest()


def partitions():
    """Return sorted IDs within groups; allocation depends only on train IDs."""
    ranked = sorted(ENGINE_IDS, key=lambda engine: seed_digest(PARTITION_SEED, engine))
    result = {}
    offset = 0
    for name, size in PARTITION_SIZES:
        result[name] = sorted(ranked[offset:offset + size])
        offset += size
    return result


def prefix_cycle(engine_id):
    """One decision age, independent of the observed or eventual lifetime."""
    return 40 + int.from_bytes(seed_digest(PREFIX_SEED, engine_id)[:8], "big") % 81


def parse_trajectories(raw):
    trajectories = {}
    previous_engine = 0
    for line_number, line in enumerate(raw.splitlines(), 1):
        tokens = line.split()
        if len(tokens) != 26:
            raise ValueError(f"line {line_number}: expected 26 fields")
        engine, cycle = (int(token) for token in tokens[:2])
        values = tuple(map(float, tokens[2:]))
        if engine < 1 or engine < previous_engine or not all(map(isfinite, values)):
            raise ValueError(f"line {line_number}: invalid engine order or non-finite feature")
        trajectory = trajectories.setdefault(engine, [])
        if cycle != len(trajectory) + 1:
            raise ValueError(f"line {line_number}: duplicate, missing or unordered cycle")
        trajectory.append(values)
        previous_engine = engine
    return trajectories


def parse_official_labels(raw):
    """NASA label row i belongs to test engine i. Never return a preview in the CLI."""
    rows = raw.splitlines()
    if len(rows) != len(ENGINE_IDS) or any(len(row.split()) != 1 for row in rows):
        raise ValueError("expected one official label per test engine")
    labels = dict(enumerate((int(row) for row in rows), 1))
    if any(value <= 0 for value in labels.values()):
        raise ValueError("official test must end before the terminal cycle")
    return labels


def rul_cycles(terminal_cycle, cycle):
    if not 1 <= cycle <= terminal_cycle:
        raise ValueError("cycle outside complete trajectory")
    return terminal_cycle - cycle


def features_at(trajectory, cycle):
    """Use only the window ending at the requested observed cycle."""
    if not WINDOW <= cycle <= len(trajectory):
        raise ValueError("missing current cycle or insufficient history")
    window = trajectory[cycle - WINDOW:cycle]
    last = window[-1]
    features = (cycle, *last[:len(SETTINGS)],
                *(value for channel in zip(*(row[len(SETTINGS):] for row in window))
                  for value in (channel[-1], fmean(channel), channel[-1] - channel[0])))
    return dict(zip(FEATURE_NAMES, features, strict=True))


def development_examples(path, partition):
    """Read only the official train member and yield keyed examples in cycles."""
    require_qualified_archive(path)
    with ZipFile(path) as archive:
        train = parse_trajectories(archive.read("train_FD001.txt"))
    for engine in partitions()[partition]:
        trajectory = train[engine]
        terminal = len(trajectory)
        decisions = range(WINDOW, terminal, 5) if partition == "train" else (prefix_cycle(engine),)
        for cycle in decisions:
            if cycle < terminal:
                yield engine, cycle, features_at(trajectory, cycle), rul_cycles(terminal, cycle)


def age_baseline(training_terminal_cycles, cycle):
    remaining = [end - cycle for end in training_terminal_cycles if end > cycle]
    return median(remaining) if remaining else None


def model_candidates():
    """Construct unfitted estimators for a separately authorized experiment."""
    from app.ml.rul_baseline_regressor import RULBaselineRegressor
    from app.ml.rul_random_forest_regressor import RULRandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    return {
        "median": RULBaselineRegressor().model,
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "forest": RULRandomForestRegressor(
            max_depth=8, min_samples_leaf=10, random_state=MODEL_SEED).model,
    }


def summarize(trajectories, channels):
    lengths = [len(rows) for rows in trajectories.values()]
    return {
        "engines": len(lengths), "rows": sum(lengths),
        "cycles_per_engine": {"min": min(lengths), "max": max(lengths)},
        "shorter_than_feature_window": sum(length < WINDOW for length in lengths),
        "missing_fields": 0, "non_finite_fields": 0, "duplicate_or_missing_cycles": 0,
        **({"constant_channels": [
            name for index, name in enumerate((*SETTINGS, *SENSORS))
            if len({row[index] for rows in trajectories.values() for row in rows}) == 1
        ]} if channels else {}),
    }


def require_qualified_archive(path):
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    if digest != ARCHIVE_SHA256:
        raise ValueError("archive SHA-256 differs from the qualified NASA snapshot")
    return digest


def qualify(path):
    digest = require_qualified_archive(path)
    with ZipFile(path) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(f"invalid ZIP CRC: {bad_member}")
        members = {name: archive.read(name) for name in MEMBERS}
    train = parse_trajectories(members["train_FD001.txt"])
    official = parse_trajectories(members["test_FD001.txt"])
    labels = parse_official_labels(members["RUL_FD001.txt"])
    if train.keys() != ENGINE_IDS or official.keys() != labels.keys():
        raise ValueError("engine IDs or official label alignment do not match FD001")
    if any(left[0] == right[0] and (left[:len(right)] == right or right[:len(left)] == left)
           for left in train.values() for right in official.values()):
        raise ValueError("an official test prefix duplicates a train trajectory or prefix")
    parts = partitions()
    if Counter(engine for ids in parts.values() for engine in ids) != Counter(train.keys()):
        raise ValueError("partition overlap or incomplete train population")
    return {
        "archive_sha256": digest, "archive_bytes": path.stat().st_size, "zip_crc": "OK",
        "members": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                    for name, raw in members.items()},
        "train": summarize(train, channels=True), "official_test": summarize(official, channels=False),
        "official_label_count": len(labels), "official_label_alignment": "row_i_to_test_engine_i",
        "exact_cross_split_prefix_overlap": False,
        "partitions": parts,
        "available_fixed_prefixes": {
            name: sum(prefix_cycle(engine) < len(train[engine]) for engine in ids)
            for name, ids in parts.items() if name != "train"
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.archive), indent=2))
