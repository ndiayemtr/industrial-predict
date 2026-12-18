"""Descriptive diagnostics/figure from frozen scores; no model load or fit.

Paired Brier intervals are a post-score descriptive extension of the declared
cluster bootstrap, never used to select a model, threshold or calibration.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from experiments.azure_failure_risk import write_json, require


def render(directory):
    report = json.loads((directory/"metrics.json").read_text(encoding="utf-8"))
    names = ["calibration.svg", "calibration.png", "post-score-descriptives.json"]
    require(not any((directory/n).exists() for n in names), "Diagnostics already exist")
    selected = report["decisions"]["selected"]
    with np.load(directory/"test-predictions.npz", allow_pickle=False) as data:
        y, ids, days, cal, naive = [data[k] for k in ["y", "ids", "day", selected+"_calibrated", "naive"]]
        diff = (y-cal)**2-(y-naive)**2
        paired = {}
        for name, unit in [("drive", ids), ("seven_day_blocks", (days-int(days.min()))//7)]:
            unique, inverse = np.unique(unit, return_inverse=True)
            sums = np.bincount(inverse, weights=diff)
            sizes = np.bincount(inverse)
            rng = np.random.default_rng(4201)
            values = []
            for _ in range(1000):
                weights = np.bincount(rng.integers(len(unique), size=len(unique)), minlength=len(unique))
                values.append(float(sums@weights)/(sizes@weights))
            paired[name] = {"units":len(unique), "difference_calibrated_minus_naive":float(diff.mean()),
                "paired_percentile_95":np.quantile(values,[.025,.975]).tolist()}
        supplemental = {"paired_brier":paired,
            "mean_predicted_probability":float(cal.mean()), "observed_prevalence":float(y.mean()),
            "calibrated_high_probability_rows_ge_0_1":int((cal>=.1).sum()),
            "calibrated_high_probability_events":int(y[cal>=.1].sum()),
            "post_score_descriptive_only":True, "no_refit_or_threshold_change":True}
        write_json(directory/names[2], supplemental)
    fig, axes = plt.subplots(1,2,figsize=(11,4.5),constrained_layout=True)
    for ax,key,title in [(axes[0],"raw","Raw logistic score: fixed-width bins"),
                         (axes[1],"calibrated","Sigmoid: score-quantile bins")]:
        bins=report["reliability"][key]["fixed_width" if key=="raw" else "score_quantiles"]
        bins=[b for b in bins if b["count"]]
        x=[b["mean_probability"] for b in bins];y=[b["observed_frequency"] for b in bins]
        limit=1 if key=="raw" else max(max(x),max(y))*1.12
        ax.plot([0,limit],[0,limit],"--",color="gray",label="frequency = probability")
        ax.plot(x,y,"o-",color="#126782",label="Chronological test")
        ax.set(xlim=(0,limit),ylim=(0,limit),xlabel="Mean predicted score/probability",
               ylabel="Observed event frequency",title=title)
        ax.ticklabel_format(style="plain",axis="both",useOffset=False)
        ax.grid(alpha=.25);ax.legend(fontsize=8)
    fig.suptitle("Backblaze ST3000DM001 — frozen protocol B, October–December 2014\n"
                 "111,360 eligible drive-days; 134 events; adapted boundaries, experimental only",fontsize=10)
    fig.savefig(directory/names[0],metadata={"Description":"Dependent daily snapshots; no IID bin intervals; calibration tail sparse; no client qualification.","Date":None})
    fig.savefig(directory/names[1],dpi=150)
    plt.close(fig)
    print(json.dumps(supplemental),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directory",type=Path)
    render(p.parse_args().directory)
