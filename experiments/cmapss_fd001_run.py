"""Execute the frozen PI-ML-08-B experiment once in a fresh local directory."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import file_digest
from importlib.metadata import version
import json
from math import ceil, isfinite, sqrt
from pathlib import Path
import platform
from statistics import NormalDist, fmean
from zipfile import ZipFile

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

from experiments import cmapss_fd001 as fd


ROOT = Path(__file__).resolve().parents[1]
B_FILES = {
    "docs/pi-ml-08-b-cmapss-fd001.md": "5dfed28208a1f0ac9d1a17cb2e112c5344afd1e803d0f24a07a68410a04921af",
    "experiments/cmapss_fd001.py": "4be448148b2834e02dd4c110bc88bf0686e5dc954dc618594f8aa95dbe2e5657",
    "experiments/cmapss_fd001_manifest.json": "7aec3b2b360d8dfad8ff382343cda2edf5f368d6fff357f1efa1adc7b3576363",
    "tests/test_cmapss_fd001_qualification.py": "b3f37b5e87a83cfd18058202a9cbd5a7b77a5cc335e8162f347b9efccac482b6",
}
BASELINES = ("median", "age")
CANDIDATES = ("ridge", "forest")
INTERVAL_LIMIT = 120
BOOTSTRAPS = 10_000


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def seal(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return digest(path)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def table(features):
    return pd.DataFrame(features, columns=fd.FEATURE_NAMES)


def point(value):
    if value is None or not isfinite(value):
        return None
    return max(0.0, float(value))


def predict(name, estimators, terminals, rows):
    if name == "age":
        return [point(fd.age_baseline(terminals, cycle)) for cycle, _ in rows]
    if not rows:
        return []
    return [point(value) for value in estimators[name].predict(table([x for _, x in rows]))]


def errors(actual, predicted):
    residuals = [yhat - y for y, yhat in zip(actual, predicted, strict=True)]
    if not residuals:
        return dict(n=0, mae=None, rmse=None, bias=None, overestimates=0, over_by_more_than_15=0)
    return dict(n=len(residuals), mae=float(mean_absolute_error(actual, predicted)),
                rmse=sqrt(mean_squared_error(actual, predicted)), bias=fmean(residuals),
                overestimates=sum(e > 0 for e in residuals),
                over_by_more_than_15=sum(e > 15 for e in residuals))


def validate(estimators, terminals, examples):
    rows = [(cycle, x) for _, cycle, x, _ in examples]
    all_predictions = {
        name: predict(name, estimators, terminals, rows) for name in (*BASELINES, *CANDIDATES)
    }
    common = [i for i in range(len(rows)) if all(values[i] is not None for values in all_predictions.values())]
    if not common:
        raise ValueError("no common admissible validation decision")
    actual = [examples[i][3] for i in common]
    scores = {}
    for name, values in all_predictions.items():
        estimates = [values[i] for i in common]
        scores[name] = errors(actual, estimates) | {
            "mean_positive_error": fmean(max(0, yhat - y) for yhat, y in zip(estimates, actual)),
        }
    baseline = min(BASELINES, key=lambda name: (scores[name]["mae"], BASELINES.index(name)))
    candidate = min(CANDIDATES, key=lambda name: (
        scores[name]["mae"], scores[name]["mean_positive_error"], CANDIDATES.index(name)))
    return dict(baseline=baseline, candidate=candidate, scores=scores,
                planned=len(fd.partitions()["validation"]), common=len(common))


def calibration_interval(residuals):
    ordered = sorted(r for r in residuals if isfinite(r) and r >= 0)
    rank = ceil((len(ordered) + 1) * 9 / 10)
    radius = ordered[rank - 1] if 18 <= len(ordered) and rank <= len(ordered) else None
    return dict(n=len(ordered), rank=rank, radius=radius, nominal=0.90)


def interval_decision(estimate, radius):
    if estimate is None:
        return None, "NONFINITE_PREDICTION"
    if radius is None:
        return None, "INSUFFICIENT_CALIBRATION"
    bounds = [max(0.0, estimate - radius), estimate + radius]
    if not all(map(isfinite, bounds)):
        return None, "NONFINITE_INTERVAL"
    if bounds[1] - bounds[0] > INTERVAL_LIMIT:
        return None, "INTERVAL_TOO_WIDE"
    return bounds, None


def prelabel_predictions(name, trajectories, ids, estimators, terminals, selection, radius):
    rows = []
    for engine in ids:
        trajectory = trajectories[engine]
        cycle = fd.prefix_cycle(engine) if name == "internal_test" else len(trajectory)
        reason = None
        if not fd.WINDOW <= cycle <= len(trajectory):
            reason = "INSUFFICIENT_PREFIX"
        elif fd.age_baseline(terminals, cycle) is None:
            reason = "NO_TRAIN_SURVIVOR_AT_CYCLE"
        x = fd.features_at(trajectory, cycle) if reason is None else None
        if x is not None and not all(map(isfinite, x.values())):
            reason, x = "INVALID_FEATURES", None
        rows.append((engine, cycle, x, reason))
    eligible = [(cycle, x) for _, cycle, x, reason in rows if reason is None]
    baseline = iter(predict(selection["baseline"], estimators, terminals, eligible))
    model = iter(predict(selection["candidate"], estimators, terminals, eligible))
    result = []
    for engine, cycle, _, reason in rows:
        reference, estimate, bounds = None, None, None
        if reason is None:
            reference, estimate = next(baseline), next(model)
            bounds, reason = interval_decision(estimate, radius)
            if reference is None and reason is None:
                bounds, reason = None, "NONFINITE_BASELINE"
        result.append(dict(engine=engine, cycle=cycle, baseline=reference,
                           candidate=estimate, interval=bounds, abstention=reason))
    return result


def wilson(covered, n):
    if n == 0:
        return None
    z = NormalDist().inv_cdf(0.975)
    p = covered / n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z * sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return [max(0.0, center - half), min(1.0, center + half)]


def paired_gain(actual, candidate, baseline):
    if not actual:
        return dict(relative=None, mae_difference=None, mae_difference_ci95=None,
                    relative_ci95=None, relative_bootstrap_defined=0)
    model_loss = np.abs(np.asarray(candidate) - actual)
    ref_loss = np.abs(np.asarray(baseline) - actual)
    difference = ref_loss - model_loss
    sample = np.random.default_rng(fd.BOOTSTRAP_SEED).integers(0, len(actual), (BOOTSTRAPS, len(actual)))
    ref_means = ref_loss[sample].mean(axis=1)
    differences = difference[sample].mean(axis=1)
    defined = ref_means > 0

    def ci(values):
        return np.quantile(values, [0.025, 0.975]).tolist()

    return dict(relative=float(difference.mean() / ref_loss.mean()) if ref_loss.mean() > 0 else None,
                mae_difference=float(difference.mean()), mae_difference_ci95=ci(differences),
                relative_ci95=ci(differences[defined] / ref_means[defined]) if defined.all() else None,
                relative_bootstrap_defined=int(defined.sum()))


def summarize(rows):
    served = [row for row in rows if row["abstention"] is None]
    baseline_available = [row for row in rows if row["baseline"] is not None]
    actual = [row["actual"] for row in served]
    model = [row["candidate"] for row in served]
    baseline = [row["baseline"] for row in served]
    covered = sum(lo <= row["actual"] <= hi for row in served for lo, hi in [row["interval"]])
    widths = [hi - lo for lo, hi in (row["interval"] for row in served)]
    reasons = dict(Counter(row["abstention"] for row in rows if row["abstention"] is not None))
    return dict(planned=len(rows), served=len(served), abstentions=reasons,
                abstention_rate=(len(rows) - len(served)) / len(rows) if rows else None,
                candidate=errors(actual, model), baseline_paired=errors(actual, baseline),
                baseline_all=errors([row["actual"] for row in baseline_available],
                                    [row["baseline"] for row in baseline_available]),
                gain=paired_gain(actual, model, baseline),
                coverage=dict(covered=covered, n=len(served), rate=covered/len(served) if served else None,
                              wilson_ci95=wilson(covered, len(served))),
                width_cycles=dict(median=float(np.median(widths)) if widths else None,
                                  p90=float(np.quantile(widths, 0.90)) if widths else None))


def evaluate(predictions, labels):
    if len(predictions) != len(labels) or {row["engine"] for row in predictions} != labels.keys():
        raise ValueError("final predictions and labels do not match one-to-one")
    joined = [row | {"actual": labels[row["engine"]]} for row in predictions]
    return summarize(joined) | {"bands": {
        name: summarize([row for row in joined if low <= row["actual"] <= high])
        for name, low, high in (("0-30", 0, 30), ("31-90", 31, 90), (">90", 91, float("inf")))
    }}


def criteria(internal, official):
    gain = official["gain"]
    near = official["bands"]["0-30"]["candidate"]
    return {
        "mae_gain_at_least_10_percent": gain["relative"] is not None and gain["relative"] >= 0.10,
        "paired_difference_ci_above_zero": gain["mae_difference_ci95"] is not None
        and gain["mae_difference_ci95"][0] > 0,
        "near_terminal_at_least_10": near["n"] >= 10,
        "near_terminal_bias_at_most_5": near["n"] > 0 and near["bias"] <= 5,
        "near_terminal_large_overestimates_at_most_20_percent": near["n"] > 0
        and near["over_by_more_than_15"] / near["n"] <= 0.20,
        "internal_coverage_at_least_85_percent": internal["coverage"]["rate"] is not None
        and internal["coverage"]["rate"] >= 0.85,
        "official_coverage_at_least_85_percent": official["coverage"]["rate"] is not None
        and official["coverage"]["rate"] >= 0.85,
        "internal_abstentions_at_most_1": internal["planned"] - internal["served"] <= 1,
        "official_abstentions_at_most_10": official["planned"] - official["served"] <= 10,
    }


def run(archive_path, output):
    if output.resolve().is_relative_to(ROOT):
        raise ValueError("use a fresh output directory outside the repository")
    fd.require_qualified_archive(archive_path)
    for name, expected in B_FILES.items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"qualified PI-ML-08-B file changed: {name}")
    manifest = json.loads((ROOT / "experiments/cmapss_fd001_manifest.json").read_text(encoding="utf-8"))
    parts = fd.partitions()
    if manifest["partitions"] != parts:
        raise ValueError("partition allocation disagrees with the frozen manifest")
    if manifest["available_fixed_prefixes"]["internal_test"] != len(parts["internal_test"]):
        raise ValueError("the frozen audit did not confirm all internal decisions are in service")
    output.mkdir()

    train = list(fd.development_examples(archive_path, "train"))
    terminals_by_engine = {engine: cycle + target for engine, cycle, _, target in train}
    if terminals_by_engine.keys() != set(parts["train"]):
        raise ValueError("training partition is incomplete")
    terminals = list(terminals_by_engine.values())
    estimators = fd.model_candidates()
    X, y = table([x for _, _, x, _ in train]), [target for _, _, _, target in train]
    for estimator in estimators.values():
        estimator.fit(X, y)
    validation = validate(estimators, terminals, list(fd.development_examples(archive_path, "validation")))
    model_path = output / "fd001_estimators.joblib"
    joblib.dump(estimators, model_path)
    selection_hash = seal(output / "selection.json", dict(
        **validation, training_rows=len(train), trained_engines=len(terminals),
        training_terminal_cycles=terminals_by_engine, estimator_sha256=digest(model_path),
        parameters={name: {key: repr(value) for key, value in estimator.get_params().items()}
                    for name, estimator in estimators.items()},
        feature_names=fd.FEATURE_NAMES, archive_sha256=fd.ARCHIVE_SHA256, partitions=parts,
        seeds=dict(partition=fd.PARTITION_SEED, prefix=fd.PREFIX_SEED, model=fd.MODEL_SEED,
                   bootstrap=fd.BOOTSTRAP_SEED), python=platform.python_version(),
        versions={name: version(name) for name in ("numpy", "pandas", "scikit-learn", "joblib", "scipy")},
        source_sha256=B_FILES | {Path(__file__).name: digest(Path(__file__))}, selected_at=utc_now()))

    calibration = list(fd.development_examples(archive_path, "calibration"))
    estimates = predict(validation["candidate"], estimators, terminals,
                        [(cycle, x) for _, cycle, x, _ in calibration])
    residuals = [abs(estimate - target) for estimate, (_, cycle, _, target) in zip(estimates, calibration, strict=True)
                 if estimate is not None and fd.age_baseline(terminals, cycle) is not None]
    cal = calibration_interval(residuals)
    freeze_hash = seal(output / "freeze.json", dict(calibration=cal, selection_sha256=selection_hash,
                      training_artifact_sha256=digest(model_path), width_limit=INTERVAL_LIMIT,
                      bootstrap_draws=BOOTSTRAPS, frozen_at=utc_now()))

    with ZipFile(archive_path) as archive:
        # Only the unlabeled test member supplies official features.
        official = fd.parse_trajectories(archive.read("test_FD001.txt"))
        if official.keys() != fd.ENGINE_IDS:
            raise ValueError("official test identifiers differ from the manifest")
        full_train = fd.parse_trajectories(archive.read("train_FD001.txt"))
        internal_prefixes = {engine: full_train[engine][:fd.prefix_cycle(engine)]
                             for engine in parts["internal_test"]}
        prelabel = {
            name: prelabel_predictions(name, rows, ids, estimators, terminals, validation, cal["radius"])
            for name, rows, ids in (("internal_test", internal_prefixes, parts["internal_test"]),
                                    ("official_test", official, sorted(official)))
        }
        prediction_path = output / "final_predictions_prelabel.json"
        prediction_hash = seal(prediction_path, dict(freeze_sha256=freeze_hash, sealed_at=utc_now(), **prelabel))
        if digest(prediction_path) != prediction_hash or digest(output / "freeze.json") != freeze_hash:
            raise ValueError("the frozen predictions or pipeline changed before label access")
        labels_opened_at = utc_now()
        internal_labels = {engine: fd.rul_cycles(len(full_train[engine]), fd.prefix_cycle(engine))
                           for engine in parts["internal_test"]}
        official_labels = fd.parse_official_labels(archive.read("RUL_FD001.txt"))

    frozen = json.loads(prediction_path.read_text(encoding="utf-8"))
    internal_result = evaluate(frozen["internal_test"], internal_labels)
    official_result = evaluate(frozen["official_test"], official_labels)
    gates = criteria(internal_result, official_result)
    results = dict(selection=validation, calibration=cal, internal_test=internal_result,
                   official_test=official_result, criteria=gates, predictive_go=all(gates.values()),
                   operational_go=False, selection_sha256=selection_hash, freeze_sha256=freeze_hash,
                   prelabel_predictions_sha256=prediction_hash, labels_opened_at=labels_opened_at,
                   evaluated_at=utc_now())
    seal(output / "metrics.json", results)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.archive, args.output), indent=2, allow_nan=False))
