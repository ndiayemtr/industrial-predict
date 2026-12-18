"""PI-ML-06 phase B: frozen human-approved protocol; local, no DB/runtime.

New external directory only. Never deserialize historical model artifacts.
Execute with BLAS/OMP thread counts set to 2 and Python -B.
"""
from __future__ import annotations

import argparse
import collections
import json
import platform
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from experiments.azure_failure_risk import (
    FailureRiskBaselineClassifier, FailureRiskRandomForestClassifier,
    best_threshold, digest, logit, observation_metrics, reliability, require, write_json,
)
from experiments.backblaze_failure_risk import BASE, COHORT, SMART, FEATURE_NAMES, causal_features, daily_labels
from experiments.backblaze_temporal_protocol_review import PROTOCOLS, OLD_CUTS, owner

VERSION = "pi-ml-06-phase-b-v1"
SEED = 42
NEGATIVE_KEEP = 0.25
EXPECTED = {"train": (399665, 291), "validation": (205733, 344),
            "calibration": (166880, 398), "test": (111360, 134)}


def configuration():
    return {"version": VERSION, "cohort": COHORT, "partitions": PROTOCOLS["B"],
        "expected_rows_events": EXPECTED, "minimum_events": [100, 50, 50, 50],
        "features": FEATURE_NAMES, "history_days": 7, "horizon": "exact calendar J+1",
        "seed": SEED, "train_negative_keep_probability": NEGATIVE_KEEP,
        "sampling": "independent Bernoulli negatives on train only; all positives kept; chronological shard order",
        "scaler": "StandardScaler fitted on sampled training only; no imputation",
        "logistic": {"C": 1., "max_iter": 1000, "class_weight": "balanced", "random_state": SEED},
        "random_forest": {"n_estimators": 80, "max_depth": 12, "min_samples_leaf": 10,
            "max_features": "sqrt", "class_weight": "balanced", "random_state": SEED, "n_jobs": 2},
        "selection": "highest validation Average Precision, logistic wins exact ties; no hyperparameter search",
        "threshold": "highest threshold maximizing validation F1 separately for each probabilistic candidate",
        "smart_rule": "current J raw SMART 187 > 0; binary alert score, not a failure probability",
        "calibration": "sigmoid on clipped raw logit, C=1e6 max_iter=1000 seed=42, natural dedicated calibration partition",
        "calibration_guard": "positive slope required; transport frozen validation threshold without retuning",
        "alarms": "one episode per consecutive eligible daily positive-alert run per drive; active at J detects J+1; gaps reset",
        "lead": "one calendar snapshot by target construction, no physical-hour or first-onset claim",
        "uncertainty": "1000 percentile bootstrap replicates, seed 4201; drive clusters and separate 7-calendar-day block sensitivity",
        "evaluation": "no test scoring until decisions.json written; no refitting after test; no CI for AP/ROC-AUC",
        "adaptation_reserve": "Boundaries revised after examining event distribution; chronological test separate from training, not fully blind confirmatory evaluation"}


def check_approved_protocol(review):
    require(review["protocols"]["B"] == {name: list(bounds) for name, bounds in PROTOCOLS["B"].items()},
            "Approved boundaries differ")


def assemble(root, qualified, reviewed, output):
    """Reuse numeric shards, reconstruct only three old cuts, apply approved B."""
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))
    old_manifest = load(qualified / "artifact-manifest.json")
    review_manifest = load(reviewed / "artifact-manifest.json")
    for directory, manifest in [(qualified, old_manifest), (reviewed, review_manifest)]:
        for name, info in manifest["files"].items():
            require(digest(directory / name) == info["sha256"], "Previous artifact changed: " + name)
    review = load(reviewed / "review.json")
    check_approved_protocol(review)
    eligibility, followup, raw_manifest = [load(qualified / n) for n in
        ["eligibility.json", "drive-followup.json", "source-manifest.json"]]
    serials = eligibility["serials"]
    index = pd.Index(serials, name="serial_number")
    bad = load(qualified / "qualification.json")["identity_inconsistent_drives"]
    restored = {}
    origin = pd.Timestamp("2014-01-01")
    for cut in OLD_CUTS:
        frames, arrays = [], []
        for shift in range(-7, 2):
            day = cut + pd.Timedelta(days=shift)
            path = root / f"{day:%Y-%m-%d}.csv"
            require(digest(path) == raw_manifest[path.name]["sha256"], "Raw source changed")
            frame = pd.read_csv(path, usecols=BASE+SMART, dtype={"serial_number": str, "model": str})
            frame = frame[frame.model.eq(COHORT)].set_index("serial_number")
            frames.append(frame)
            if shift <= 0:
                v = frame.reindex(index)[SMART].to_numpy(dtype=np.float64)
                require(not np.any(v < 0), "Negative SMART")
                v[:, -1] = np.where(np.isnan(v[:, -1]), np.nan, v[:, -1] > 0)
                arrays.append(np.log1p(v).astype(np.float32))
        x = causal_features(arrays[:7], arrays[7])
        failed = [s for s in serials if followup[s][6] is not None
                  and followup[s][6] < (cut-origin).days]
        labels = daily_labels(frames[7], frames[8], bad, failed).reindex(index)
        ready = np.isfinite(x).all(axis=1) & labels.state.isin(["positive", "negative"]).to_numpy()
        restored[cut.strftime("%Y-%m-%d")] = dict(x=x[ready], y=labels.label.to_numpy()[ready].astype(np.int8),
            ids=np.flatnonzero(ready).astype(np.int32), day=np.full(int(ready.sum()), (cut-origin).days, dtype=np.int16))
    parts = {n: {k: [] for k in ["x", "y", "ids", "day"]} for n in EXPECTED}
    natural = {n: {"rows": 0, "events": 0, "drives": set()} for n in EXPECTED}
    rng = np.random.default_rng(SEED)
    dates = sorted(set(p.stem for p in (qualified / "daily").glob("*.npz")) | set(restored))
    for date in dates:
        name, interior = owner(pd.Timestamp(date), PROTOCOLS["B"])
        if not interior:
            continue
        if date in restored:
            values = restored[date]
        else:
            with np.load(qualified / "daily" / f"{date}.npz", allow_pickle=False) as data:
                values = {k: data[k] for k in ["x", "y", "ids", "day"]}
        n = natural[name]
        n["rows"] += len(values["y"])
        n["events"] += int(values["y"].sum())
        n["drives"].update(values["ids"].tolist())
        mask = (values["y"] == 1) | (rng.random(len(values["y"])) < NEGATIVE_KEEP) if name == "train" else np.ones(len(values["y"]), dtype=bool)
        for k in parts[name]:
            parts[name][k].append(values[k][mask])
    positive_owners = {}
    sampled = {}
    for name, values in parts.items():
        natural[name]["drives"] = len(natural[name]["drives"])
        require((natural[name]["rows"], natural[name]["events"]) == EXPECTED[name], "Protocol B count mismatch: " + name)
        for key in values:
            values[key] = np.concatenate(values[key])
        require(values["x"].shape[1] == 30 and np.isfinite(values["x"]).all(), "Feature contract")
        for mid in values["ids"][values["y"] == 1]:
            require(int(mid) not in positive_owners, "Repeated/shared positive event")
            positive_owners[int(mid)] = name
        sampled[name] = dict(rows=len(values["y"]), events=int(values["y"].sum()),
            prevalence=float(values["y"].mean()))
        if name != "train":
            require(sampled[name]["rows"] == natural[name]["rows"], "Holdout subsampled")
        np.savez_compressed(output / f"{name}-metadata.npz", y=values["y"], ids=values["ids"], day=values["day"])
    write_json(output / "partitions.json", {"natural": natural, "used": sampled,
        "restored_dates": list(restored), "excluded_events_test": collections.Counter(
            e["reason"] for e in load(reviewed / "event-exclusions.json")["B"]
            if "2014-10-01" <= e["date"] <= "2014-12-31"),
        "source_manifest_sha256": digest(qualified / "source-manifest.json"),
        "qualified_artifact_manifest_sha256": digest(qualified / "artifact-manifest.json"),
        "reviewed_artifact_manifest_sha256": digest(reviewed / "artifact-manifest.json")})
    return parts, natural, sampled


def alarm_summary(y, ids, days, alert):
    """Persistent daily alert state; a gap/negative decision closes a segment.

    Detection requires an active alert at the unique eligible pre-event J.
    False episodes contain no such positive J. No alert crosses censored gaps.
    """
    y, ids, days, alert = map(np.asarray, (y, ids, days, alert))
    alert = alert.astype(bool)
    require(len(y) == len(ids) == len(days) == len(alert), "Aligned event inputs required")
    require(len(np.unique(ids[y == 1])) == int(y.sum()), "One eligible positive per drive required")
    order = np.lexsort((days, ids))
    require(not ((ids[order][1:] == ids[order][:-1]) & (days[order][1:] == days[order][:-1])).any(),
            "Duplicate drive/day in event inputs")
    chosen = order[alert[order]]
    false_ids, false_days = np.array([], dtype=int), np.array([], dtype=int)
    if len(chosen):
        starts = np.r_[True, (ids[chosen[1:]] != ids[chosen[:-1]]) | (days[chosen[1:]] != days[chosen[:-1]]+1)]
        offsets = np.flatnonzero(starts)
        matched = np.maximum.reduceat(y[chosen], offsets) == 1
        false_ids = ids[chosen[offsets[~matched]]]
        false_days = days[chosen[offsets[~matched]]]
        episode_count = len(offsets)
    else:
        episode_count = 0
    detected = ids[(y == 1) & alert]
    missed = ids[(y == 1) & ~alert]
    result = dict(fully_evaluable_events=int(y.sum()), detected=len(detected), missed=len(missed),
        detected_drive_ids=detected.tolist(), missed_drive_ids=missed.tolist(),
        alert_episodes=int(episode_count), false_alert_episodes=len(false_ids),
        monitored_drive_days=len(y), false_alerts_per_1000_drive_days=len(false_ids)/len(y)*1000 if len(y) else None,
        last_active_alert_lead_readings=1 if len(detected) else None,
        lead_is_target_convention_not_measured_hours=True)
    return result, false_ids, false_days


def reliability_detail(y, p):
    fixed = reliability(y, p)
    # Non-overlapping quantile groups by predicted score. Diagnostic only; ties
    # are never split artificially. No bins are used to change calibration.
    edges = np.unique(np.quantile(p, np.linspace(0, 1, 11)))
    groups = np.searchsorted(edges[1:-1], p, side="right")
    quantiles = []
    for i in np.unique(groups):
        mask = groups == i
        quantiles.append(dict(bin=int(i), count=int(mask.sum()), positives=int(y[mask].sum()),
            mean_probability=float(p[mask].mean()), observed_frequency=float(y[mask].mean())))
    return {"fixed_width": fixed, "score_quantiles": quantiles}


def clustered_intervals(y, p, alert, ids, days, false_ids, repetitions=1000):
    """Paired fixed-model percentile intervals; never refit on bootstrap/test.

    Drive clusters preserve entire observed trajectories. Seven-day blocks are
    a separate sensitivity analysis, not joint independent drive/time coverage.
    """
    result = {}
    for kind, unit in [("drive", ids), ("seven_day_blocks", (days-int(days.min()))//7)]:
        unique, inv = np.unique(unit, return_inverse=True)
        count = len(unique)
        arrays = [np.bincount(inv, weights=v, minlength=count) for v in
                  [np.ones(len(y)), y, (y == 1) & alert, (y == 0) & alert, (y-p)**2]]
        if kind == "drive":
            positions = np.searchsorted(unique, false_ids)
            false = np.bincount(positions, minlength=count)
        samples = collections.defaultdict(list)
        rng = np.random.default_rng(4201)
        for _ in range(repetitions):
            weights = np.bincount(rng.integers(count, size=count), minlength=count)
            n, positives, tp, fp, squares = [float(a @ weights) for a in arrays]
            if positives:
                samples["event_recall"].append(tp/positives)
            if tp+fp:
                samples["precision"].append(tp/(tp+fp))
            samples["brier"].append(squares/n)
            if kind == "drive":
                samples["false_episodes_per_1000_drive_days"].append(float(false @ weights)/n*1000)
        result[kind] = {"units": count, "replicates": repetitions, "percentile_95": {
            k: np.quantile(v, [0.025, 0.975]).tolist() for k, v in samples.items()},
            "limitations": "conditional fixed-model sensitivity; no training uncertainty; common Pod effects unknown; temporal blocks not proven independent"}
    return result


def run(root, qualified, reviewed, output):
    started = time.monotonic()
    output = output.resolve()
    repo = Path(__file__).resolve().parents[1]
    require(not output.exists(), "Use a new external run; never overwrite")
    require(all(not output.is_relative_to(p.resolve()) for p in [repo, root, qualified, reviewed]), "Separate output required")
    output.mkdir(parents=True)
    config = configuration()
    write_json(output / "protocol-before-fit.json", config)
    data, natural, sampled = assemble(root, qualified, reviewed, output)
    print("Protocol B counts verified; training negatives sampled only", flush=True)
    train = data.pop("train")
    scaler = StandardScaler().fit(train["x"])
    train_x = pd.DataFrame(scaler.transform(train["x"]).astype(np.float32), columns=FEATURE_NAMES)
    train_y = pd.Series(train["y"])
    del train
    models = {"logistic": FailureRiskBaselineClassifier(), "random_forest": FailureRiskRandomForestClassifier(
        n_estimators=80, max_depth=12, min_samples_leaf=10, random_state=SEED)}
    models["random_forest"].model.set_params(n_jobs=2)
    fit_seconds, predictions = {}, {}
    prevalence = natural["train"]["events"]/natural["train"]["rows"]
    for name, model in models.items():
        print(f"Fitting {name} once", flush=True)
        begin = time.monotonic()
        model.fit(train_x, train_y)
        fit_seconds[name] = time.monotonic()-begin
        predictions[name] = {}
    del train_x, train_y
    thresholds, validation = {}, {}
    for name in ["validation", "calibration"]:
        d = data[name]
        transformed = pd.DataFrame(scaler.transform(d["x"]).astype(np.float32), columns=FEATURE_NAMES)
        for model_name, model in models.items():
            predictions[model_name][name] = model.predict_proba(transformed).to_numpy()
        predictions.setdefault("naive", {})[name] = np.full(len(d["y"]), prevalence)
        predictions.setdefault("smart_187", {})[name] = (d["x"][:, 1] > 0).astype(float)
        del transformed
    for name, scores in predictions.items():
        thresholds[name] = 0.5 if name == "smart_187" else best_threshold(data["validation"]["y"], scores["validation"])
        validation[name] = observation_metrics(data["validation"]["y"], scores["validation"], thresholds[name])
        if name == "smart_187":
            validation[name]["brier"] = None
    selected = max(models, key=lambda n: (validation[n]["average_precision"], n == "logistic"))
    calibrator = LogisticRegression(C=1e6, max_iter=1000, random_state=SEED)
    cal_start = time.monotonic()
    calibrator.fit(logit(predictions[selected]["calibration"]), data["calibration"]["y"])
    calibration_seconds = time.monotonic()-cal_start
    require(calibrator.coef_[0, 0] > 0, "Stop before test: non-positive sigmoid slope")
    calibrated_threshold = float(calibrator.predict_proba(logit([thresholds[selected]]))[0, 1])
    decisions = dict(selected=selected, validation=validation, thresholds=thresholds,
        calibrated_threshold=calibrated_threshold, calibration_slope=float(calibrator.coef_[0, 0]),
        calibration_intercept=float(calibrator.intercept_[0]), model_parameters={n:m.model.get_params() for n,m in models.items()},
        fit_seconds=fit_seconds, calibration_seconds=calibration_seconds,
        protocol_before_fit_sha256=digest(output / "protocol-before-fit.json"))
    write_json(output / "decisions-before-test.json", decisions)
    frozen_hash = digest(output / "decisions-before-test.json")
    # First and only test scoring, after every selection/calibration decision.
    print(f"Frozen selected model={selected}; scoring final test once", flush=True)
    d = data["test"]
    transformed = pd.DataFrame(scaler.transform(d["x"]).astype(np.float32), columns=FEATURE_NAMES)
    for name, model in models.items():
        predictions[name]["test"] = model.predict_proba(transformed).to_numpy()
    predictions["naive"]["test"] = np.full(len(d["y"]), prevalence)
    predictions["smart_187"]["test"] = (d["x"][:, 1] > 0).astype(float)
    calibrated = calibrator.predict_proba(logit(predictions[selected]["test"]))[:, 1]
    test_scores = {n:s["test"] for n,s in predictions.items()}
    test_scores[selected+"_calibrated"] = calibrated
    thresholds[selected+"_calibrated"] = calibrated_threshold
    comparison, events = {}, {}
    for name, score in test_scores.items():
        comparison[name] = observation_metrics(d["y"], score, thresholds[name])
        if name == "smart_187":
            comparison[name]["brier"] = None
        events[name], _, _ = alarm_summary(d["y"], d["ids"], d["day"], score >= thresholds[name])
    raw = predictions[selected]["test"]
    alert = raw >= thresholds[selected]
    require(np.array_equal(alert, calibrated >= calibrated_threshold), "Calibration changed frozen decisions")
    _, false_ids, _ = alarm_summary(d["y"], d["ids"], d["day"], alert)
    intervals = clustered_intervals(d["y"], calibrated, alert, d["ids"], d["day"], false_ids)
    strata = {}
    risk_present = (d["x"][:, [0,1,2,3,5]] > 0).any(axis=1)
    for name, mask in [("current_187_positive", d["x"][:,1] > 0), ("current_187_zero", d["x"][:,1] == 0),
                       ("any_retirement_smart_positive", risk_present), ("all_five_retirement_smart_zero", ~risk_present)]:
        strata[name] = {"rows": int(mask.sum()), "events": int(d["y"][mask].sum()),
            "selected_detected": int(((d["y"] == 1) & alert & mask).sum()),
            "selected_false_positive_days": int(((d["y"] == 0) & alert & mask).sum())}
    cal_y = data["calibration"]["y"]
    cal_raw = predictions[selected]["calibration"]
    cal_calibrated = calibrator.predict_proba(logit(cal_raw))[:,1]
    calibration_comparison = {"raw": observation_metrics(cal_y, cal_raw, thresholds[selected]),
        "calibrated_in_sample": observation_metrics(cal_y, cal_calibrated, calibrated_threshold)}
    report = dict(version=VERSION, protocol=config, decisions=decisions, natural_partitions=natural,
        used_partitions=sampled, test=comparison, events=events, calibration_partition=calibration_comparison,
        reliability={"raw": reliability_detail(d["y"], raw), "calibrated": reliability_detail(d["y"], calibrated)},
        uncertainty=intervals, retirement_rule_strata=strata,
        selected_validation_lift_over_naive=validation[selected]["average_precision"]/validation["naive"]["average_precision"],
        dependencies=dict(python=platform.python_version(), pandas=pd.__version__, numpy=np.__version__,
            sklearn=sklearn.__version__, joblib=joblib.__version__),
        code_sha256=digest(Path(__file__)), decisions_frozen_sha256=frozen_hash,
        elapsed_seconds=time.monotonic()-started,
        limitations=[config["adaptation_reserve"], "Operational withdrawal flag, not independently confirmed physical failure",
            "Known drive trajectories and informative removals; firmware/Pod unobserved",
            "Raw balanced-class probabilities distorted by training sampling/weights; calibrated only experimentally",
            "Bootstrap conditions on fitted model; unknown common-cause dependence; AP/ROC-AUC CI not asserted",
            "Calibration-partition calibrated Brier is in-sample; only final test evaluates temporal transfer",
            "No client qualification or application activation; source/licence reservations retained"])
    require(digest(output / "decisions-before-test.json") == frozen_hash, "Decisions mutated after test")
    write_json(output / "metrics.json", report)
    np.savez_compressed(output / "test-predictions.npz", y=d["y"], ids=d["ids"], day=d["day"],
        **test_scores)
    for part in ["validation", "calibration"]:
        np.savez_compressed(output / f"{part}-scores.npz", y=data[part]["y"],
            **{n:values[part] for n,values in predictions.items()})
    for name, model in models.items():
        joblib.dump({"model": model, "scaler": scaler, "feature_names": FEATURE_NAMES,
            "experimental_only": True}, output / f"experimental-{name}.joblib")
    joblib.dump(calibrator, output / "experimental-calibrator.joblib")
    print(json.dumps({"selected": selected, "fit_seconds": fit_seconds, "test": comparison,
        "events": {n:{k:v for k,v in e.items() if not k.endswith("_ids")} for n,e in events.items()}}, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--qualified", type=Path, required=True)
    parser.add_argument("--reviewed", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.data, args.qualified, args.reviewed, args.output)
