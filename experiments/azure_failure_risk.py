"""PI-ML-04: direct CSV -> in-memory features -> isolated experiment artifacts.

No database, HTTP, application configuration, training-data download or deployment.
Run from the repository root with the existing backend Python, using -B.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, precision_recall_curve
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.data_pipeline.lag_features import LagFeatureBuilder
from app.data_pipeline.window_features import WindowFeatureBuilder
from app.ml.baseline_classifier import FailureRiskBaselineClassifier
from app.ml.evaluator import FailureRiskEvaluator
from app.ml.failure_risk_preparer import FailureRiskPreparer
from app.ml.random_forest_classifier import FailureRiskRandomForestClassifier

VERSION = "pi-ml-04-azure-v1"
HOURS = 24
SEED = 42
CHANNELS = ("volt", "rotate", "pressure", "vibration")
COMPONENTS = ("comp1", "comp2", "comp3", "comp4")
SCHEMAS = {
    "telemetry": ["datetime", "machineID", *CHANNELS],
    "errors": ["datetime", "machineID", "errorID"],
    "failures": ["datetime", "machineID", "failure"],
    "machines": ["machineID", "model", "age"],
    "maint": ["datetime", "machineID", "comp"],
}
HASHES = {
    "telemetry": "d957f3c45bb83416b716600da8cffd72f4b6961db89867d9696ad19f7cb1bd4e",
    "errors": "9c2a2a010ad77227e2bb0c94e7971bca78810790ddd1f28a8bee4f12c2f62370",
    "failures": "0c6c31a4fd52ef2df95ad7c44e8b0c8c32917bcef29ba5a1ba3ba45531ded3b7",
    "machines": "5e8e1571c4999bf88abb7cae3925964c218d946fe851a9a100bb3d19330652bc",
    "maint": "481ed4e155f609e6ca6130754d2c035453093902a507cce5b3f3e235995f1db6",
}
# Locked before fitting, in the source clock (no invented UTC).
PARTITIONS = {
    "train": ("2015-01-01 06:00", "2015-07-01"),
    "validation": ("2015-07-01", "2015-09-01"),
    "calibration": ("2015-09-01", "2015-11-01"),
    "test": ("2015-11-01", "2016-01-01 07:00"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ns(values):
    return np.asarray(values, dtype="datetime64[ns]").astype("int64")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_corpus(root):
    """Only the five named local CSV files, checked against the audited bytes."""
    frames, manifest = {}, {}
    for name, columns in SCHEMAS.items():
        path = root / f"PdM_{name}.csv"
        sha = digest(path)
        require(sha == HASHES[name], f"Corpus changed: {path.name}")
        frame = pd.read_csv(path)
        require(list(frame.columns) == columns, f"Unexpected schema: {name}")
        require(not frame.isna().any().any(), f"Missing source values: {name}")
        require(not frame.duplicated().any(), f"Duplicate source rows: {name}")
        if "datetime" in frame:
            frame["datetime"] = pd.to_datetime(frame.datetime, errors="raise")
        frames[name] = frame
        manifest[name] = dict(file=path.name, bytes=path.stat().st_size, sha256=sha,
                              rows=len(frame), types=frame.dtypes.astype(str).to_dict())
    return frames, manifest


def qualify(frames):
    t, f, m = (frames[n] for n in ("telemetry", "failures", "maint"))
    machines = frames["machines"]
    ids = set(machines.machineID)
    require(not machines.machineID.duplicated().any(), "Duplicate machine identity")
    for name, frame in frames.items():
        require(set(frame.machineID) <= ids, f"Unknown machine: {name}")
        numeric = frame.select_dtypes("number")
        require(np.isfinite(numeric.to_numpy()).all(), f"Nonfinite value: {name}")
    require(set(f.failure) <= set(COMPONENTS), "Unknown failure component")
    require(set(m.comp) <= set(COMPONENTS), "Unknown maintenance component")
    require(set(frames["errors"].errorID) <= {f"error{i}" for i in range(1, 6)}, "Unknown error")
    require(set(machines.model) <= {f"model{i}" for i in range(1, 5)}, "Unknown model")
    t = t.sort_values(["machineID", "datetime"])
    require(not t.duplicated(["machineID", "datetime"]).any(), "Duplicate telemetry timestamp")
    for mid, group in t.groupby("machineID"):
        require(group.datetime.diff().dropna().eq(pd.Timedelta(hours=1)).all(), f"Gap: {mid}")
        require(group.datetime.min() == t.datetime.min() and group.datetime.max() == t.datetime.max(),
                f"Unequal follow-up: {mid}")
    require(t.datetime.dt.minute.eq(0).all() and t.datetime.dt.second.eq(0).all(), "Nonhourly grid")
    for name in ("failures", "errors"):
        check = frames[name].merge(t[["machineID", "datetime"]], on=["machineID", "datetime"], how="left", indicator=True)
        require(check._merge.eq("both").all(), f"Event outside telemetry: {name}")
    matched = f.merge(m, left_on=["machineID", "datetime", "failure"],
                      right_on=["machineID", "datetime", "comp"], how="left", indicator=True)
    return dict(machines=len(ids), first=str(t.datetime.min()), last=str(t.datetime.max()),
                cadence_hours=1, gaps=0, missing_values=0, duplicates=0,
                component_failures=f.failure.value_counts().to_dict(),
                failures_per_machine=f.groupby("machineID").size().reindex(sorted(ids), fill_value=0).to_dict(),
                failures_per_month=f.groupby(f.datetime.dt.strftime("%Y-%m")).size().to_dict(),
                unmatched_failure_replacements=matched.loc[matched._merge.eq("left_only"),
                    ["machineID", "datetime", "failure"]].astype(str).to_dict("records"))


def make_episodes(failures, horizon=HOURS):
    """Merge simultaneous/nearby failures transitively; no split of positive windows."""
    rows = []
    for mid, group in failures.groupby("machineID"):
        points = group.datetime.drop_duplicates().sort_values()
        cluster = points.diff().gt(pd.Timedelta(hours=horizon)).cumsum()
        for number, times in points.groupby(cluster):
            rows.append(dict(machineID=mid, episode_id=f"m{mid}-e{number}",
                             start=times.min(), end=times.max()))
    return pd.DataFrame(rows, columns=["machineID", "episode_id", "start", "end"]).sort_values(
        ["machineID", "start"]).reset_index(drop=True)


def build_labels(telemetry, failures, maint, horizon=HOURS):
    """Follow-up completeness is distinct from event presence and exclusion."""
    require(horizon > 0, "Positive horizon required")
    meta = telemetry[["machineID", "datetime"]].sort_values(["machineID", "datetime"]).reset_index(drop=True)
    episodes = make_episodes(failures, horizon)
    meta["label"] = pd.array([pd.NA] * len(meta), dtype="Int8")
    meta["state"] = "censored"
    meta["episode_id"] = ""
    hour = 3600 * 10**9
    for mid, group in meta.groupby("machineID"):
        ix = group.index.to_numpy()
        times = ns(group.datetime)
        require(np.all(np.diff(times) == hour), "Label follow-up must be an hourly continuous series")
        ev = episodes[episodes.machineID == mid]
        starts, ends = ns(ev.start), ns(ev.end)
        positions = np.searchsorted(starts, times, side="right")
        next_times = np.full(len(times), np.iinfo("int64").max, dtype="int64")
        found = positions < len(starts)
        next_times[found] = starts[positions[found]]
        followup = times + horizon * hour <= times[-1]
        positive = found & (next_times <= times + horizon * hour)
        meta.loc[ix[followup], "label"] = positive[followup].astype("int8")
        meta.loc[ix[followup], "state"] = np.where(positive[followup], "positive", "negative")
        positive &= followup
        meta.loc[ix[positive], "episode_id"] = ev.episode_id.to_numpy()[positions[positive]]
        excluded = np.zeros(len(times), dtype=bool)
        # Synthetic replacement convention, not evidence of real repair duration:
        # remove the recorded intervention/failure hour and the following hour.
        for stamp in maint.loc[maint.machineID == mid, "datetime"].drop_duplicates():
            value = pd.Timestamp(stamp).value
            excluded |= (times >= value) & (times <= value + hour)
        for start, end in zip(starts, ends):
            excluded |= (times >= start) & (times <= end + hour)
        # A failure without a matching replacement cannot imply instant restoration.
        for row in failures[failures.machineID == mid].itertuples():
            replacements = maint[(maint.machineID == mid) & (maint.comp == row.failure)].datetime
            if not replacements.eq(row.datetime).any():
                later = replacements[replacements > row.datetime]
                restored = pd.Timestamp(later.min()).value + hour if len(later) else times[-1]
                excluded |= (times >= pd.Timestamp(row.datetime).value) & (times <= restored)
        meta.loc[ix[excluded], "state"] = "excluded"
        meta.loc[ix[excluded], "label"] = pd.NA
        meta.loc[ix[excluded], "episode_id"] = ""
    return meta, episodes


def build_features(frames):
    """Every dynamic input is strictly before t. No failure input is accepted here."""
    telemetry = frames["telemetry"].sort_values(["machineID", "datetime"]).reset_index(drop=True)
    X = pd.DataFrame(index=telemetry.index)
    base = pd.DataFrame(dict(sensor_id=telemetry.machineID, timestamp=telemetry.datetime,
                             measurement_id=np.arange(len(telemetry))))
    for channel in CHANNELS:
        source = base.assign(value=telemetry.groupby("machineID")[channel].shift(1))
        lag = LagFeatureBuilder().build(source, lags=(2, 23))
        X[channel + "_lag1"] = source.value.to_numpy()
        X[channel + "_lag3"] = lag.value_lag_2.to_numpy()
        X[channel + "_lag24"] = lag.value_lag_23.to_numpy()
        for window in (6, 24):
            rolling = WindowFeatureBuilder().build(source, window_size=window)
            for statistic in ("mean", "std"):
                X[f"{channel}_{statistic}{window}"] = rolling[f"rolling_{statistic}"].to_numpy()
        # Equivalent to TrendFeatureBuilder on a complete, hourly 24-row window.
        X[channel + "_trend24_per_hour"] = (source.value.to_numpy() - lag.value_lag_23.to_numpy()) / 23
    machines = frames["machines"].set_index("machineID")
    X["age_years_declared"] = telemetry.machineID.map(machines.age)
    model = telemetry.machineID.map(machines.model)
    for i in range(1, 5):
        X[f"model{i}"] = model.eq(f"model{i}").astype("int8")
    hour = 3600 * 10**9
    for code in range(1, 6):
        X[f"error{code}_count24"] = 0
    for comp in COMPONENTS:
        X[comp + "_hours_since_replacement"] = np.nan
    for mid, group in telemetry.groupby("machineID"):
        times, ix = ns(group.datetime), group.index
        for code in range(1, 6):
            errors = frames["errors"]
            events = np.sort(ns(errors.loc[(errors.machineID == mid) & (errors.errorID == f"error{code}"), "datetime"]))
            X.loc[ix, f"error{code}_count24"] = (np.searchsorted(events, times, side="left")
                - np.searchsorted(events, times - 24 * hour, side="left"))
        for comp in COMPONENTS:
            maint = frames["maint"]
            events = np.sort(ns(maint.loc[(maint.machineID == mid) & (maint.comp == comp), "datetime"]))
            position = np.searchsorted(events, times, side="left") - 1
            known = position >= 0
            values = np.full(len(times), np.nan)
            values[known] = (times[known] - events[position[known]]) / hour
            X.loc[ix, comp + "_hours_since_replacement"] = values
    require(not np.isinf(X.to_numpy()).any(), "Nonfinite feature")
    ready = telemetry.groupby("machineID").cumcount().ge(24).to_numpy()
    return X, ready


def partition_masks(meta, ready, partitions=PARTITIONS, horizon=HOURS):
    masks, report = {}, {}
    for name, (start, end) in partitions.items():
        start, end = pd.Timestamp(start), pd.Timestamp(end)
        scope = meta.datetime.ge(start) & meta.datetime.lt(end)
        purge = scope & (meta.datetime + pd.Timedelta(hours=horizon)).ge(end)
        mask = scope & ~purge & ready & meta.label.notna()
        masks[name] = mask.to_numpy()
        group = meta.loc[mask]
        report[name] = dict(start=str(start), end_exclusive=str(end),
            rows=len(group), positive=int(group.label.eq(1).sum()), prevalence=float(group.label.mean()),
            purged_rows=int(purge.sum()), unavailable_features=int((scope & ~ready).sum()),
            label_states=meta.loc[scope, "state"].value_counts().to_dict(),
            machines=int(group.machineID.nunique()), positive_episodes=int(group.episode_id[group.label.eq(1)].nunique()),
            per_machine=group.groupby("machineID").agg(rows=("label", "size"), positive=("label", "sum")).to_dict("index"))
    # Outcome windows for an episode must never straddle partitions.
    owner = {}
    for name, mask in masks.items():
        for eid in set(meta.loc[mask & meta.label.eq(1).fillna(False).to_numpy(dtype=bool), "episode_id"]):
            require(eid not in owner, f"Shared episode {eid}")
            owner[eid] = name
    return masks, report


def best_threshold(y, probabilities):
    precision, recall, thresholds = precision_recall_curve(y, probabilities)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-15)
    # Highest threshold in a tie, selected on validation only.
    index = np.flatnonzero(f1 == f1.max())[-1]
    return float(thresholds[index])


def observation_metrics(y, probabilities, threshold):
    result = FailureRiskEvaluator().evaluate(pd.Series(y), pd.Series((probabilities >= threshold).astype("int8")), pd.Series(probabilities))
    result.update(average_precision=float(average_precision_score(y, probabilities)),
                  brier=float(brier_score_loss(y, probabilities)), prevalence=float(np.mean(y)), threshold=float(threshold))
    return result


def reliability(y, probabilities):
    bins = np.minimum((np.clip(probabilities, 0, 1) * 10).astype(int), 9)
    return [dict(bin=i, count=int((bins == i).sum()),
                 mean_probability=float(probabilities[bins == i].mean()) if (bins == i).any() else None,
                 observed_frequency=float(y[bins == i].mean()) if (bins == i).any() else None)
            for i in range(10)]


def event_metrics(meta, episodes, probabilities, threshold, horizon=HOURS):
    """Fixed refractory alarm: first crossing, then no new alarm for 24 hours.

    Only episodes with the complete 24 hourly eligible decisions are evaluated.
    Partial positive windows are removed from event scoring, not called negatives.
    """
    data = meta.copy().reset_index(drop=True)
    data["p"] = probabilities
    counts = data.loc[data.label.eq(1)].groupby("episode_id").size()
    eligible_ids = set(counts[counts == horizon].index)
    partial = data.label.eq(1) & ~data.episode_id.isin(eligible_ids)
    data = data.loc[~partial]
    eligible = episodes[episodes.episode_id.isin(eligible_ids)]
    alarms, leads, detected = [], [], set()
    for mid, group in data.groupby("machineID"):
        last_alarm = None
        machine_events = eligible[eligible.machineID == mid].sort_values("start")
        for row in group[group.p >= threshold].sort_values("datetime").itertuples():
            if last_alarm is not None and row.datetime - last_alarm < pd.Timedelta(hours=horizon):
                continue
            last_alarm = row.datetime
            future = machine_events[(machine_events.start > row.datetime)
                & (machine_events.start <= row.datetime + pd.Timedelta(hours=horizon))]
            eid = str(future.iloc[0].episode_id) if len(future) else None
            alarms.append(dict(machineID=int(mid), timestamp=str(row.datetime), episode_id=eid))
            if eid and eid not in detected:
                detected.add(eid)
                leads.append(float((future.iloc[0].start - row.datetime).total_seconds() / 3600))
    false_alarms = sum(a["episode_id"] is None for a in alarms)
    hours = len(data)  # Complete hourly exposure, in machine-hours, not wall-clock hours.
    return dict(eligible_episodes=len(eligible_ids), partial_episodes=len(set(counts.index) - eligible_ids),
        detected=len(detected), missed=len(eligible_ids - detected),
        detected_ids=sorted(detected), missed_ids=sorted(eligible_ids - detected),
        alarm_count=len(alarms), false_alarms=false_alarms, monitored_machine_hours=hours,
        false_alarms_per_1000_machine_hours=false_alarms / hours * 1000 if hours else None,
        lead_hours=leads, median_lead_hours=float(np.median(leads)) if leads else None, alarms=alarms)


def logit(probabilities):
    p = np.clip(np.asarray(probabilities), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p)).reshape(-1, 1)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False, default=str) + "\n", encoding="utf-8")


def run(data_root, output):
    started = time.monotonic()
    repo = Path(__file__).resolve().parents[1]
    output = output.resolve()
    require(not output.is_relative_to(repo), "Artifacts must be outside the repository")
    require(not output.is_relative_to(data_root.resolve()), "Never write into the raw corpus")
    require(not output.exists(), "Use a new output directory; never overwrite an experiment")
    frames, manifest = read_corpus(data_root)
    qualification = qualify(frames)
    print("Corpus qualified; building features", flush=True)
    meta, episodes = build_labels(frames["telemetry"], frames["failures"], frames["maint"])
    X, ready = build_features(frames)
    masks, distributions = partition_masks(meta, ready)
    for name in PARTITIONS:
        require(distributions[name]["positive_episodes"] >= 30, f"Insufficient events: {name}")
        require(distributions[name]["positive"] > 0 and distributions[name]["prevalence"] < 1, f"Single class: {name}")
    train, val, cal, test = (masks[n] for n in PARTITIONS)
    # Explicit allowlist only; source IDs, future events and eligibility never enter X.
    labelled = meta.label.notna()
    prepared, y = FailureRiskPreparer().prepare(X.loc[labelled].assign(
        failure_within_horizon=meta.loc[labelled, "label"].astype("int8")))
    # Keep censored/excluded observations missing even in the intermediate target.
    prepared, y = prepared.reindex(meta.index), y.reindex(meta.index)
    require(list(prepared.columns) == list(X.columns), "Feature allowlist changed")
    del X
    imputer = SimpleImputer(strategy="median", add_indicator=True)
    train_x = imputer.fit_transform(prepared.loc[train]).astype("float32")
    scaler = StandardScaler().fit(train_x)
    transformed = {}
    for name, mask in masks.items():
        values = train_x if name == "train" else imputer.transform(prepared.loc[mask]).astype("float32")
        transformed[name] = pd.DataFrame(scaler.transform(values).astype("float32"))
    models = {"logistic": FailureRiskBaselineClassifier(),
              "random_forest": FailureRiskRandomForestClassifier(n_estimators=80, max_depth=12, min_samples_leaf=10)}
    models["random_forest"].model.set_params(n_jobs=2)
    predictions, validation, thresholds, fit_seconds = {}, {}, {}, {}
    prevalence = float(y.loc[train].mean())
    predictions["naive"] = {n: np.full(int(mask.sum()), prevalence) for n, mask in masks.items() if n != "train"}
    for name, model in models.items():
        begin = time.monotonic()
        print(f"Fitting {name} once", flush=True)
        model.fit(transformed["train"], y.loc[train].reset_index(drop=True))
        fit_seconds[name] = time.monotonic() - begin
        # Test predictions are deliberately deferred until decisions are frozen.
        predictions[name] = {n: model.predict_proba(transformed[n]).to_numpy() for n in ("validation", "calibration")}
    for name, values in predictions.items():
        thresholds[name] = best_threshold(y.loc[val].to_numpy(), values["validation"])
        validation[name] = observation_metrics(y.loc[val].to_numpy(), values["validation"], thresholds[name])
    selected = max(models, key=lambda n: (validation[n]["average_precision"], n == "logistic"))
    require(validation[selected]["average_precision"] > validation["naive"]["average_precision"], "NO-GO: no validation lift")
    calibrator = LogisticRegression(C=1e6, max_iter=1000, random_state=SEED)
    calibrator.fit(logit(predictions[selected]["calibration"]), y.loc[cal].to_numpy(dtype=int))
    # Monotone calibration preserves the validation-selected raw decision threshold.
    require(calibrator.coef_[0, 0] > 0, "NO-GO: non-monotone calibration")
    calibrated_threshold = float(calibrator.predict_proba(logit([thresholds[selected]]))[0, 1])
    print(f"Frozen model={selected}; evaluating final test once", flush=True)
    for name, model in models.items():
        predictions[name]["test"] = model.predict_proba(transformed["test"]).to_numpy()
    test_y = y.loc[test].to_numpy(dtype=int)
    comparison = {n: observation_metrics(test_y, p["test"], thresholds[n]) for n, p in predictions.items()}
    raw = predictions[selected]["test"]
    calibrated = calibrator.predict_proba(logit(raw))[:, 1]
    comparison[selected + "_calibrated"] = observation_metrics(test_y, calibrated, calibrated_threshold)
    events = {n: event_metrics(meta.loc[test], episodes, p["test"], thresholds[n]) for n, p in predictions.items()}
    events[selected + "_calibrated"] = event_metrics(meta.loc[test], episodes, calibrated, calibrated_threshold)
    report = dict(version=VERSION, feature_version=VERSION, horizon_hours=HOURS, source_clock="naive; no UTC assertion",
        seed=SEED, corpus=manifest, qualification=qualification, episode_count=len(episodes),
        partitions=distributions, features=list(prepared.columns), transformed_features=int(train_x.shape[1]),
        model_parameters={n:m.model.get_params() for n,m in models.items()}, fit_seconds=fit_seconds,
        validation=validation, selected=selected, thresholds=thresholds, calibrated_threshold=calibrated_threshold,
        calibration_method="sigmoid on clipped raw logit; independent Sep-Oct partition; decisions frozen before test",
        calibration_fit=dict(slope=float(calibrator.coef_[0,0]), intercept=float(calibrator.intercept_[0])),
        calibration_partition_metrics={n:observation_metrics(y.loc[cal].to_numpy(dtype=int), predictions[n]["calibration"], thresholds[n]) for n in predictions},
        test=comparison, event_test=events,
        reliability_raw=reliability(test_y,raw), reliability_calibrated=reliability(test_y,calibrated),
        dependencies=dict(python=platform.python_version(), pandas=pd.__version__, numpy=np.__version__,
                          sklearn=sklearn.__version__, joblib=joblib.__version__),
        source_code_sha256=digest(Path(__file__)), duration_seconds=time.monotonic()-started,
        limitations=["Synthetic benchmark, not industrial/client validation", "Known machines only",
            "Recorded component replacement times, not physically measured onset",
            "Rounded source times; dynamic features strictly before prediction time",
            "One-hour post-intervention guard is an experimental synthetic convention",
            "Unmatched failure restoration excluded until a later replacement of that component",
            "Row observations are dependent; no iid confidence interval asserted",
            "Download origin of local bytes not independently certified; no local licence manifest",
            "Calibration is experimental, not a guarantee of reliable client probabilities"])
    output.mkdir(parents=True)
    write_json(output / "metrics.json", report)
    episodes.to_csv(output / "episodes.csv", index=False)
    meta.assign(partition=np.select(list(masks.values()), list(masks), default="not_scored")).to_csv(output / "eligibility.csv", index=False)
    pd.DataFrame(report["reliability_raw"]).assign(kind="raw").to_csv(output / "calibration_raw.csv", index=False)
    pd.DataFrame(report["reliability_calibrated"]).assign(kind="calibrated").to_csv(output / "calibration_sigmoid.csv", index=False)
    np.savez_compressed(output / "test_predictions.npz", label=test_y, machine=meta.loc[test,"machineID"].to_numpy(),
        timestamp=ns(meta.loc[test,"datetime"]), **{n:p["test"] for n,p in predictions.items()}, calibrated=calibrated)
    joblib.dump(dict(model=models[selected], imputer=imputer, scaler=scaler, calibrator=calibrator,
                     feature_names=list(prepared.columns), threshold=calibrated_threshold, version=VERSION), output / "experimental_model.joblib")
    write_json(output / "artifacts.json", {p.name:dict(bytes=p.stat().st_size, sha256=digest(p)) for p in output.iterdir() if p.is_file()})
    print(json.dumps(dict(selected=selected, validation=validation, test=comparison,
        events={n:{k:v for k,v in e.items() if k not in ("alarms","lead_hours","detected_ids","missed_ids")} for n,e in events.items()},
        partitions={n:{k:v for k,v in z.items() if k!='per_machine'} for n,z in distributions.items()},
        output=str(output)), indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.data_root, args.output)
