"""PI-ML-06: bounded-memory, local CSV qualification; no database/runtime.

Phase A only. Daily observations are not independent failure events.
Artifacts must remain outside the checkout and the raw corpus.
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.azure_failure_risk import digest, require, write_json

VERSION = "pi-ml-06-backblaze-daily-v1"
COHORT = "ST3000DM001"
# Four sector/error counters, power-cycle counter and timeout presence. The
# vendor-packed raw 188 value is deliberately not treated as a scalar duration.
SMART = ["smart_5_raw", "smart_187_raw", "smart_197_raw", "smart_198_raw", "smart_12_raw", "smart_188_raw"]
FEATURE_NAMES = [f"{kind}_{c}" for kind in ["current", "lag1", "delta1", "past7_mean", "past7_std"] for c in SMART]
BASE = ["date", "serial_number", "model", "capacity_bytes", "failure"]
PARTITIONS = {"train": ("2014-01-01", "2014-07-01"),
              "validation": ("2014-07-01", "2014-09-01"),
              "calibration": ("2014-09-01", "2014-11-01"),
              "test": ("2014-11-01", "2015-01-01")}


def partition(day):
    """J and J+1 must both belong to the same half-open partition."""
    day = pd.Timestamp(day)
    for name, (start, end) in PARTITIONS.items():
        if pd.Timestamp(start) <= day < pd.Timestamp(end):
            return name if day + pd.Timedelta(days=1) < pd.Timestamp(end) else None
    return None


def read_day(path):
    frame = pd.read_csv(path, dtype={"serial_number": str, "model": str})
    if frame.empty:
        # A header-only daily file represents zero observations, not zeros or
        # an invalid string-valued sensor. Preserve the collection gap.
        frame = frame.astype({c: "float64" for c in frame.columns[3:]})
    require(list(frame.columns[:5]) == BASE, "Unexpected identity columns")
    require(not frame[BASE].isna().any().any(), "Missing identity/date/target")
    require(frame.date.eq(path.stem).all(), "Date differs from filename")
    require(not frame.serial_number.duplicated().any(), "Duplicate serial/date")
    require(frame.failure.isin([0, 1]).all(), "Invalid failure target")
    require(all(pd.api.types.is_numeric_dtype(frame[c]) for c in frame.columns[3:]),
            "Non-numeric capacity, target or SMART")
    return frame


def daily_labels(current, following, excluded=(), failed_before=()):
    """Exact calendar J+1 join. Missing follow-up never becomes a negative.

    All inputs are indexed by serial; serial is used exclusively as a join key.
    Identity exclusions may be retrospective quality control, never features.
    """
    require(current.index.is_unique and following.index.is_unique, "Duplicate identity")
    future = following.reindex(current.index)
    result = pd.DataFrame({"state": "censored", "label": np.nan}, index=current.index)
    excluded_mask = (current.index.isin(excluded) | current.index.isin(failed_before)
                     | current.failure.eq(1).to_numpy() | current.capacity_bytes.le(0).to_numpy())
    exact = (pd.to_datetime(future.date) == pd.to_datetime(current.date) + pd.Timedelta(days=1))
    same = future.model.eq(current.model) & future.capacity_bytes.eq(current.capacity_bytes)
    eligible = exact & same & ~excluded_mask
    if eligible.any():
        result.loc[eligible, "label"] = future.loc[eligible, "failure"].to_numpy(dtype=float)
        result.loc[eligible, "state"] = np.where(future.loc[eligible, "failure"].eq(1), "positive", "negative")
    result.loc[excluded_mask, "state"] = "excluded"
    return result


def causal_features(history, current):
    """Current J snapshot plus seven strictly previous calendar days.

    Arrays have a fixed, identical serial order. A missing day or attribute
    invalidates the complete feature window, rather than compressing time.
    """
    if len(history) != 7:
        return np.full((len(current), len(FEATURE_NAMES)), np.nan, dtype=np.float32)
    past = np.stack(history)
    return np.concatenate([current, past[-1], current-past[-1], past.mean(axis=0),
                           past.std(axis=0)], axis=1).astype(np.float32)


def prepare(root, output, resume=False):
    """Phase A, feature/label eligibility counts. No estimator is fitted here."""
    report = json.loads((output / "qualification.json").read_text(encoding="utf-8"))
    manifest = json.loads((output / "source-manifest.json").read_text(encoding="utf-8"))
    states = json.loads((output / "drive-followup.json").read_text(encoding="utf-8"))
    bad = set(report["identity_inconsistent_drives"])
    serials = sorted(k for k, s in states.items() if s[2] == COHORT)
    require(serials, "Predeclared homogeneous cohort absent")
    index = pd.Index(serials, name="serial_number")
    history = collections.deque(maxlen=7)
    failed = set()
    parts = {n: {"rows": 0, "positive": 0, "drives": set()} for n in PARTITIONS}
    ledger = collections.Counter()
    shards = output / "daily"
    require(not shards.exists() or resume, "Prepared data already exists; explicit resume required")
    require(not (output / "eligibility.json").exists(), "Completed preparation already exists")
    shards.mkdir(exist_ok=True)

    def load(path):
        require(digest(path) == manifest[path.name]["sha256"], "Raw bytes changed")
        d = pd.read_csv(path, usecols=BASE+SMART, dtype={"serial_number": str, "model": str})
        d = d[d.model.eq(COHORT)].set_index("serial_number")
        require(d.index.is_unique, "Duplicate serial/day")
        return d

    paths = sorted(root.glob("*.csv"))
    current = load(paths[0])
    for day, path in enumerate(paths):
        following = load(paths[day+1]) if day < 364 else current.iloc[:0].copy()
        aligned = current.reindex(index)
        values = aligned[SMART].to_numpy(dtype=np.float64)
        require(not np.any(values < 0), "Negative SMART value in cohort")
        values[:, -1] = np.where(np.isnan(values[:, -1]), np.nan, values[:, -1] > 0)
        values = np.log1p(values).astype(np.float32)
        features = causal_features(history, values)
        labels = daily_labels(current, following, bad, failed).reindex(index)
        present = index.isin(current.index)
        ready = np.isfinite(features).all(axis=1)
        assigned = partition(path.stem)
        eligible = labels.state.isin(["positive", "negative"]).to_numpy()
        ledger["cohort_rows"] += int(present.sum())
        for state in ["excluded", "censored"]:
            ledger[state] += int(labels.state.eq(state).sum())
        ledger["purged_boundary"] += int(eligible.sum()) if assigned is None else 0
        ledger["incomplete_feature_history"] += int((eligible & ~ready).sum()) if assigned else 0
        mask = eligible & ready & (assigned is not None)
        if mask.any():
            y = labels.label.to_numpy()[mask].astype(np.int8)
            ids = np.flatnonzero(mask).astype(np.int32)
            target = shards / f"{path.stem}.npz"
            arrays = dict(x=features[mask], y=y, ids=ids, day=np.full(len(y), day, dtype=np.int16))
            if target.exists():
                with np.load(target, allow_pickle=False) as saved:
                    require(set(saved.files) == set(arrays) and all(
                        np.array_equal(saved[k], v) and saved[k].dtype == v.dtype
                        for k, v in arrays.items()), "Resume data differs from deterministic reconstruction")
            else:
                np.savez_compressed(target, **arrays)
            p = parts[assigned]
            p["rows"] += len(y)
            p["positive"] += int(y.sum())
            p["drives"].update(ids.tolist())
            ledger["eligible"] += len(y)
        failed.update(current.index[current.failure.eq(1)])
        history.append(values)
        current = following
        if (day+1) % 60 == 0:
            print(f"Eligibility {day+1}/365 days", flush=True)
    seen_train = parts["train"]["drives"]
    for name, p in parts.items():
        p["prevalence"] = p["positive"] / p["rows"] if p["rows"] else None
        p["known_training_drives"] = len(p["drives"] & seen_train)
        p["drives"] = len(p["drives"])
    require(ledger["cohort_rows"] == sum(ledger[k] for k in ["excluded", "censored", "purged_boundary", "incomplete_feature_history", "eligible"]),
            "Eligibility accounting mismatch")
    # These are explicit minimum exploratory event budgets, not a claim of
    # statistical power or calibrated industrial reliability.
    enough = all(parts[n]["positive"] >= m for n, m in
                 [("train", 100), ("validation", 50), ("calibration", 50), ("test", 50)])
    result = {"cohort": COHORT, "feature_names": FEATURE_NAMES, "partitions": parts,
              "ledger": dict(ledger), "decision": "GO complet expérimental" if enough else "GO limité : arrêt avant entraînement",
              "event_budgets_met": enough, "serials": serials}
    write_json(output / "eligibility.json", result)
    print(json.dumps({k: v for k, v in result.items() if k not in ["serials", "feature_names"]}), flush=True)
    return result


def qualify(root, output):
    root, output = root.resolve(), output.resolve()
    repo = Path(__file__).resolve().parents[1]
    require(not output.is_relative_to(repo) and not output.is_relative_to(root),
            "Outputs must be outside repository and raw corpus")
    require(not output.exists() or not any(output.iterdir()), "Refusing to overwrite an existing run")
    paths = sorted(root.glob("*.csv"))
    expected = pd.date_range("2014-01-01", "2014-12-31").strftime("%Y-%m-%d.csv").tolist()
    require([p.name for p in paths] == expected, "Incomplete daily inventory")
    output.mkdir(parents=True, exist_ok=True)
    manifest, schemas, by_model, by_month = {}, {}, {}, {}
    smart_stats, states, bad_ids, events = {}, {}, set(), []
    gaps, missing_days, reappear_failure, repeated_failure = 0, 0, 0, 0
    capacity_nonpositive, smart_negative, total, max_memory = 0, 0, 0, 0
    # states: first day, last day, model, capacity, observations, continuous run,
    # first failure day, number of failure rows. No complete raw table retained.
    for day, path in enumerate(paths):
        before = digest(path)
        frame = read_day(path)
        max_memory = max(max_memory, int(frame.memory_usage(deep=True).sum()))
        schema = tuple(frame.columns)
        schemas.setdefault(schema, []).append(path.name)
        manifest[path.name] = {"sha256": before, "bytes": path.stat().st_size,
                               "rows": len(frame), "types": frame.dtypes.astype(str).to_dict()}
        total += len(frame)
        capacity_nonpositive += int(frame.capacity_bytes.le(0).sum())
        smart = frame.columns[5:].tolist()
        smart_negative += int(frame[smart].lt(0).sum().sum())
        month = path.stem[:7]
        by_month[month] = by_month.get(month, {"rows": 0, "failure_rows": 0})
        by_month[month]["rows"] += len(frame)
        by_month[month]["failure_rows"] += int(frame.failure.sum())
        valid = frame[smart].notna()
        counts = valid.groupby(frame.model, sort=False).sum()
        nonzero = (valid & frame[smart].ne(0)).groupby(frame.model, sort=False).sum()
        grouped = frame.groupby("model", sort=False).failure.agg(["size", "sum"])
        for model, summary in grouped.iterrows():
            size, failures = int(summary["size"]), int(summary["sum"])
            m = by_model.setdefault(model, {"rows": 0, "failure_rows": 0, "months": {}})
            m["rows"] += size
            m["failure_rows"] += failures
            z = m["months"].setdefault(month, {"rows": 0, "failure_rows": 0})
            z["rows"] += size
            z["failure_rows"] += failures
            key = model + "|" + month
            s = smart_stats.setdefault(key, {"rows": 0, "present": np.zeros(len(smart), dtype=np.int64),
                                            "nonzero": np.zeros(len(smart), dtype=np.int64)})
            s["rows"] += size
            s["present"] += counts.loc[model].to_numpy(dtype=np.int64)
            s["nonzero"] += nonzero.loc[model].to_numpy(dtype=np.int64)
        for serial, model, capacity, failure in frame[["serial_number", "model", "capacity_bytes", "failure"]].itertuples(index=False, name=None):
            old = states.get(serial)
            if old is None:
                old = [day, day-1, model, capacity, 0, 0, None, 0]
                states[serial] = old
            if old[2] != model or old[3] != capacity:
                bad_ids.add(serial)
            delta = day - old[1]
            if old[4] and delta > 1:
                gaps += 1
                missing_days += delta - 1
            if old[6] is not None:
                reappear_failure += 1
            run_before = old[5] if delta == 1 else 0
            if failure:
                repeated_failure += int(old[7] > 0)
                events.append({"serial": serial, "model": model, "date": path.stem,
                               "day": day, "previous_consecutive_days": run_before,
                               "first_failure": old[7] == 0, "after_gap": delta > 1})
                old[6] = day if old[6] is None else old[6]
                old[7] += 1
            old[1], old[4], old[5] = day, old[4]+1, run_before+1
        del frame
        if (day+1) % 30 == 0:
            print(f"Qualified {day+1}/365 days; {total:,} rows", flush=True)
    for event in events:
        event["identity_valid"] = event["serial"] not in bad_ids
        event["last_observation_is_failure"] = states[event["serial"]][1] == event["day"]
        event["admissible_j1"] = bool(event["first_failure"] and event["identity_valid"]
                                       and event["previous_consecutive_days"] >= 1)
        event["partition"] = partition(pd.Timestamp(event["date"])-pd.Timedelta(days=1))
    for model, m in by_model.items():
        m["drives"] = sum(s[2] == model for s in states.values())
        m["admissible_events_by_partition"] = dict(collections.Counter(
            e["partition"] for e in events if e["model"] == model and e["admissible_j1"]))
    report = {"version": VERSION, "csv_files": len(paths), "csv_bytes": sum(p.stat().st_size for p in paths),
              "extra_files": [{"name": p.name, "bytes": p.stat().st_size, "sha256": digest(p)}
                              for p in root.iterdir() if p.is_file() and p.suffix != ".csv"],
              "rows": total, "drives": len(states), "models": len(by_model),
              "empty_daily_files": [name for name, m in manifest.items() if m["rows"] == 0],
              "schemas": [{"columns": list(k), "files": len(v), "first": v[0], "last": v[-1]}
                          for k, v in schemas.items()],
              "by_model": by_model, "by_month": by_month,
              "failure_rows": len(events), "failed_drives": sum(s[7] > 0 for s in states.values()),
              "repeated_failure_rows": repeated_failure, "rows_after_first_failure": reappear_failure,
              "identity_inconsistent_drives": sorted(bad_ids),
              "gap_intervals": gaps, "missing_internal_drive_days": missing_days,
              "new_after_jan1": sum(s[0] > 0 for s in states.values()),
              "absent_before_dec31": sum(s[1] < 364 for s in states.values()),
              "last_seen_without_failure_before_end": sum(s[1] < 364 and s[7] == 0 for s in states.values()),
              "nonpositive_capacity_rows": capacity_nonpositive, "negative_smart_values": smart_negative,
              "max_daily_dataframe_bytes": max_memory,
              "admissible_j1_events": sum(e["admissible_j1"] for e in events)}
    write_json(output / "qualification.json", report)
    write_json(output / "source-manifest.json", manifest)
    write_json(output / "events.json", events)
    write_json(output / "drive-followup.json", states)
    write_json(output / "smart-coverage.json", {k: {"rows": v["rows"],
               "present": dict(zip(smart, v["present"].tolist())),
               "nonzero": dict(zip(smart, v["nonzero"].tolist()))} for k, v in smart_stats.items()})
    print(json.dumps({k: report[k] for k in ["rows", "drives", "models", "failure_rows",
                     "failed_drives", "repeated_failure_rows", "rows_after_first_failure",
                     "gap_intervals", "admissible_j1_events"]}), flush=True)
    return report


def verify_identities_and_sources(root, output):
    """Targeted identity detail and final integrity check; no correction of raw data."""
    report = json.loads((output / "qualification.json").read_text(encoding="utf-8"))
    manifest = json.loads((output / "source-manifest.json").read_text(encoding="utf-8"))
    bad = set(report["identity_inconsistent_drives"])
    variants = collections.defaultdict(dict)
    for name, entry in manifest.items():
        path = root / name
        require(digest(path) == entry["sha256"], f"Raw bytes changed: {name}")
        frame = pd.read_csv(path, usecols=BASE[:4], dtype={"serial_number": str, "model": str})
        for date, serial, model, capacity in frame.loc[frame.serial_number.isin(bad)].itertuples(index=False, name=None):
            key = (model, int(capacity))
            variant = variants[serial].setdefault(key, {"model": model, "capacity_bytes": int(capacity),
                                                      "first": date, "last": date, "rows": 0})
            variant["last"] = date
            variant["rows"] += 1
    for extra in report["extra_files"]:
        require(digest(root / extra["name"]) == extra["sha256"], "Extra file bytes changed")
    write_json(output / "identity-variants.json", {k: list(v.values()) for k, v in variants.items()})
    write_json(output / "source-integrity.json", {"csv_files_verified": len(manifest),
               "extra_files_verified": len(report["extra_files"]), "all_sha256_unchanged": True})
    print(json.dumps({k: list(v.values()) for k, v in variants.items()}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify_identities_and_sources(args.data, args.output)
    elif args.prepare:
        prepare(args.data, args.output, args.resume)
    else:
        qualify(args.data, args.output)
