"""Render the saved calibration measurements without fitting or loading a model."""
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(directory):
    path = directory / "calibration.svg"
    preview = directory / "calibration.png"
    if path.exists() or preview.exists():
        raise ValueError("Refusing to overwrite an existing figure")
    report = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(7.5, 5.5), constrained_layout=True)
    ax.plot([0, 1], [0, 1], "--", color="gray", label="Reference: frequency = probability")
    for key, label, marker in (("reliability_raw", "Raw", "o"),
                               ("reliability_calibrated", "Sigmoid calibrated", "s")):
        bins = [b for b in report[key] if b["count"]]
        ax.plot([b["mean_probability"] for b in bins],
                [b["observed_frequency"] for b in bins], marker=marker, label=label)
    ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Mean predicted probability (10 fixed-width bins)",
           ylabel="Observed positive frequency", title="Azure PdM synthetic benchmark\nIndependent November–December test")
    ax.grid(alpha=.25)
    ax.legend()
    fig.savefig(path, format="svg", metadata={"Description":
        "Experimental calibration on dependent hourly observations of known simulated machines; no client qualification."})
    fig.savefig(preview, dpi=150)
    plt.close(fig)
    manifest_path = directory / "artifacts.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for artifact in (path, preview):
        manifest[artifact.name] = dict(bytes=artifact.stat().st_size,
            sha256=hashlib.sha256(artifact.read_bytes()).hexdigest())
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(render(parser.parse_args().directory))
