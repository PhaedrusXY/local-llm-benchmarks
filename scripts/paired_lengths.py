"""Reproduce the suite-specific paired length intervals (original run: NumPy 2.5.5).

From the repository root: python scripts/paired_lengths.py
An environment with NumPy is required. The original run used NumPy 2.5.5,
default_rng (PCG64), seed 20261211 reset for each suite, and 40 batches of
500 bootstrap resamples. Each draw resamples complete paired tasks.
"""

import argparse
import csv
import json
import statistics
from pathlib import Path

import numpy as np

from analyze import ROOT, json_bytes, read, save


def analyze(task_csv):
    protocol = read(ROOT / "methodology/evalplus.json")
    with task_csv.open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if {r["suite"] for r in rows} != set(protocol["datasets"]):
        raise ValueError("Paired CSV suite set differs from the manifest")
    result = {}
    for suite, ds in protocol["datasets"].items():
        subset = [r for r in rows if r["suite"] == suite]
        if [r["task_id"] for r in subset] != ds["task_ids"]:
            raise ValueError(f"{suite}: expected one pair per task in frozen order")
        diff = [int(r["nvfp4_generated_tokens"]) - int(r["iq3_generated_tokens"]) for r in subset]
        values = np.array(diff, dtype=float)
        rng = np.random.default_rng(20261211)
        batch_means = []
        for _ in range(40):
            indices = rng.integers(0, len(values), size=(500, len(values)))
            batch_means.append(values[indices].mean(axis=1))
        interval = np.quantile(np.concatenate(batch_means), [0.025, 0.975], method="linear")
        result[suite] = {
            "pairs": len(diff), "nvfp4_shorter": sum(x < 0 for x in diff),
            "nvfp4_longer": sum(x > 0 for x in diff), "tied": diff.count(0),
            "mean_difference": statistics.mean(diff), "median_difference": statistics.median(diff),
            "mean_difference_bootstrap_ci95": interval.tolist(),
        }
    return {"difference": "NVFP4 minus IQ3 generated tokens including reasoning and final output",
            "method": "Paired nonparametric percentile bootstrap within each scored suite, in frozen task order",
            "seed_per_suite": 20261211, "replicates_per_suite": 20_000, "rng": "NumPy default_rng (PCG64)",
            "original_numpy_version": "2.5.5", "suites": result}


def main():
    target = ROOT / "results/paired-20261211"
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tasks", type=Path, default=target/"paired-tasks.csv")
    p.add_argument("--output", type=Path, default=target/"paired-lengths.json")
    args = p.parse_args()
    output = analyze(args.tasks)
    save(args.output, json_bytes(output))
    print(json.dumps(output["suites"], indent=2))


if __name__ == "__main__":
    main()
