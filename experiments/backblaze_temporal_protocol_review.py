"""PI-ML-06-FIX-01: descriptive protocol review, never training/calibration.

Reuse qualified numeric shards and manifests. Reread only cohort follow-up
columns, plus the eight SMART snapshots at the three formerly purged dates.
Existing run-01 artifacts and the original adapter are never modified.
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.azure_failure_risk import digest, require, write_json
from experiments.backblaze_failure_risk import (
    BASE, COHORT, PARTITIONS, SMART, causal_features, daily_labels,
)

PROTOCOLS = {
    "nominal": PARTITIONS,
    "A": dict(zip(PARTITIONS, [("2014-01-01", "2014-05-01"), ("2014-05-01", "2014-07-01"),
                               ("2014-07-01", "2014-09-01"), ("2014-09-01", "2015-01-01")])),
    "B": dict(zip(PARTITIONS, [("2014-01-01", "2014-06-01"), ("2014-06-01", "2014-08-01"),
                               ("2014-08-01", "2014-10-01"), ("2014-10-01", "2015-01-01")]))}
ORIGIN = pd.Timestamp("2014-01-01")
OLD_CUTS = [pd.Timestamp(x) for x in ["2014-06-30", "2014-08-31", "2014-10-31"]]
SMART_DATES = {t - pd.Timedelta(days=i) for t in OLD_CUTS for i in range(8)}


def owner(day, bounds):
    for name, (start, stop) in bounds.items():
        if pd.Timestamp(start) <= day < pd.Timestamp(stop):
            return name, day + pd.Timedelta(days=1) < pd.Timestamp(stop)
    raise ValueError("Decision date outside protocol")


def review(root, qualified, output):
    root, qualified, output = root.resolve(), qualified.resolve(), output.resolve()
    repo = Path(__file__).resolve().parents[1]
    require(not output.exists(), "Review output already exists")
    require(not output.is_relative_to(repo) and not output.is_relative_to(root)
            and not output.is_relative_to(qualified), "Separate external review directory required")
    load = lambda name: json.loads((qualified / name).read_text(encoding="utf-8"))
    manifest, eligibility, followup, events = [load(n) for n in
        ["source-manifest.json", "eligibility.json", "drive-followup.json", "events.json"]]
    artifact_manifest = load("artifact-manifest.json")["files"]
    for name in ["source-manifest.json", "eligibility.json", "drive-followup.json", "events.json",
                 "qualification.json", "smart-coverage.json"]:
        require(digest(qualified / name) == artifact_manifest[name]["sha256"], "Qualified artifact changed")
    serials = eligibility["serials"]
    index = pd.Index(serials, name="serial_number")
    bad = load("qualification.json")["identity_inconsistent_drives"]
    parts = {key: {n: {"raw_rows": 0, "rows": 0, "events": 0, "drives": set(),
                       "excluded": 0, "censored": 0, "purged_known_label": 0,
                       "purged_complete_window": 0, "purged_complete_positive": 0,
                       "incomplete_window": 0, "first_decision": None, "last_decision": None}
                   for n in PARTITIONS} for key in PROTOCOLS}
    monthly, previous_ids, ever_seen, failed, windows = {}, set(), set(), set(), {}
    candidate_positive = {}
    owned_positives = {key: {} for key in PROTOCOLS}

    def read(day):
        path = root / f"{day:%Y-%m-%d}.csv"
        require(digest(path) == manifest[path.name]["sha256"], "Raw source changed")
        columns = BASE + SMART if day in SMART_DATES else BASE
        d = pd.read_csv(path, usecols=columns, dtype={"serial_number": str, "model": str})
        d = d[d.model.eq(COHORT)].set_index("serial_number")
        require(d.index.is_unique, "Duplicate qualified identity")
        return d

    current = read(ORIGIN)
    for offset in range(365):
        day = ORIGIN + pd.Timedelta(days=offset)
        following = read(day + pd.Timedelta(days=1)) if offset < 364 else current.iloc[:0].copy()
        month = day.strftime("%Y-%m")
        m = monthly.setdefault(month, {"population": set(), "rows": 0, "first_day_population": len(current),
            "last_day_population": 0, "recorded_events": 0, "new_first_seen": 0,
            "reappearances": 0, "next_day_absences": 0, "terminal_exits": 0,
            "terminal_exits_without_marker": 0, "nominal": collections.Counter()})
        ids = set(current.index)
        m["population"].update(ids)
        m["rows"] += len(current)
        m["last_day_population"] = len(current)
        m["recorded_events"] += int(current.failure.sum())
        m["new_first_seen"] += len(ids - ever_seen) if offset else 0
        m["reappearances"] += len((ids - previous_ids) & ever_seen)
        m["next_day_absences"] += len(ids - set(following.index)) if offset < 364 else 0
        ever_seen.update(ids)
        previous_ids = ids
        labels = daily_labels(current, following, bad, failed).reindex(index)
        known = labels.state.isin(["positive", "negative"]).to_numpy()
        y = labels.label.to_numpy(dtype=float)
        ready = np.zeros(len(index), dtype=bool)
        if day in SMART_DATES:
            v = current.reindex(index)[SMART].to_numpy(dtype=np.float64)
            require(not np.any(v < 0), "Negative SMART")
            v[:, -1] = np.where(np.isnan(v[:, -1]), np.nan, v[:, -1] > 0)
            windows[day] = np.log1p(v).astype(np.float32)
        if day in OLD_CUTS:
            x = causal_features([windows[day-pd.Timedelta(days=i)] for i in range(7, 0, -1)], windows[day])
            ready = np.isfinite(x).all(axis=1)
            windows.clear()
        else:
            shard = qualified / "daily" / f"{day:%Y-%m-%d}.npz"
            if shard.exists():
                require(digest(shard) == artifact_manifest[f"daily/{shard.name}"]["sha256"], "Shard changed")
                with np.load(shard, allow_pickle=False) as data:
                    ids_array = data["ids"]
                    ready[ids_array] = True
                    require(known[ids_array].all() and np.array_equal(y[ids_array], data["y"]), "Label reuse mismatch")
        candidates = known & ready
        for i in np.flatnonzero(candidates & (y == 1)):
            require(serials[i] not in candidate_positive, "Repeated positive event")
            candidate_positive[serials[i]] = day.strftime("%Y-%m-%d")
        for key, bounds in PROTOCOLS.items():
            part, interior = owner(day, bounds)
            p = parts[key][part]
            p["raw_rows"] += len(current)
            p["excluded"] += int(labels.state.eq("excluded").sum())
            p["censored"] += int(labels.state.eq("censored").sum())
            p["purged_known_label"] += int(known.sum()) if not interior else 0
            p["purged_complete_window"] += int(candidates.sum()) if not interior else 0
            p["purged_complete_positive"] += int((candidates & (y == 1)).sum()) if not interior else 0
            p["incomplete_window"] += int((known & ~ready).sum()) if interior else 0
            mask = candidates if interior else np.zeros(len(index), dtype=bool)
            p["rows"] += int(mask.sum())
            p["events"] += int((mask & (y == 1)).sum())
            p["drives"].update(np.flatnonzero(mask).tolist())
            if mask.any():
                p["first_decision"] = p["first_decision"] or str(day.date())
                p["last_decision"] = str(day.date())
            for i in np.flatnonzero(mask & (y == 1)):
                require(serials[i] not in owned_positives[key], "Episode shared across partitions")
                owned_positives[key][serials[i]] = part
            if key == "nominal":
                ledger = m["nominal"]
                for cat, count in [("excluded", labels.state.eq("excluded").sum()),
                    ("censored", labels.state.eq("censored").sum()),
                    ("purged", known.sum() if not interior else 0),
                    ("incomplete_window", (known & ~ready).sum() if interior else 0),
                    ("rows", mask.sum()), ("positive_decisions", (mask & (y == 1)).sum())]:
                    ledger[cat] += int(count)
        failed.update(current.index[current.failure.eq(1)])
        current = following
        if (offset+1) % 60 == 0:
            print(f"Temporal review {offset+1}/365", flush=True)
    for s in followup.values():
        if s[2] == COHORT and s[1] < 364:
            m = monthly[(ORIGIN+pd.Timedelta(days=s[1])).strftime("%Y-%m")]
            m["terminal_exits"] += 1
            m["terminal_exits_without_marker"] += int(s[7] == 0)
    for key, groups in parts.items():
        training_ids = groups["train"]["drives"].copy()
        for name, p in groups.items():
            require(p["raw_rows"] == sum(p[k] for k in ["rows", "excluded", "censored", "purged_known_label", "incomplete_window"]), "Accounting mismatch")
            p["known_training_drives"] = len(p["drives"] & training_ids)
            p["drives"] = len(p["drives"])
            p["prevalence"] = p["events"]/p["rows"] if p["rows"] else None
            p["guard_met"] = p["events"] >= (100 if name == "train" else 50)
            if key == "nominal":
                require(p["rows"] == eligibility["partitions"][name]["rows"] and p["events"] == eligibility["partitions"][name]["positive"], "Nominal regression")
    event_exclusions = {}
    for key in PROTOCOLS:
        records = []
        for e in events:
            if e["model"] != COHORT:
                continue
            date = pd.Timestamp(e["date"])
            decision_day = date-pd.Timedelta(days=1)
            reason = "eligible"
            if not e["identity_valid"]:
                reason = "identity"
            elif e["previous_consecutive_days"] == 0:
                reason = "no_previous_snapshot"
            elif decision_day < ORIGIN or not owner(decision_day, PROTOCOLS[key])[1]:
                reason = "boundary"
            elif e["serial"] not in owned_positives[key]:
                reason = "incomplete_window"
            records.append({"serial": e["serial"], "date": e["date"], "reason": reason,
                            "previous_consecutive_days": e["previous_consecutive_days"]})
            if key == "nominal":
                m = monthly[date.strftime("%Y-%m")]
                m.setdefault("event_reasons_by_marker_month", collections.Counter())[reason] += 1
        event_exclusions[key] = records
    for m in monthly.values():
        m["population"] = len(m["population"])
        m["recorded_per_1000_snapshots"] = m["recorded_events"]/m["rows"]*1000
        m["eligible_positive_per_1000_decisions"] = m["nominal"]["positive_decisions"]/m["nominal"]["rows"]*1000 if m["nominal"]["rows"] else None
    output.mkdir(parents=True)
    write_json(output/"review.json", {"cohort": COHORT, "protocols": PROTOCOLS, "partitions": parts,
        "monthly": monthly, "minimum_events": {"train":100,"validation":50,"calibration":50,"test":50},
        "distinct_complete_candidate_events_before_internal_purge": len(candidate_positive),
        "qualified_artifact_manifest_sha256": digest(qualified/"artifact-manifest.json"),
        "analysis_source_sha256": digest(Path(__file__)), "training": False, "calibration": False})
    write_json(output/"event-exclusions.json", event_exclusions)
    print(json.dumps(parts), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--qualified", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    review(args.data, args.qualified, args.output)
