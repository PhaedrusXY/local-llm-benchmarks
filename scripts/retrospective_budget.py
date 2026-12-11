#!/usr/bin/env python3
"""Retrospective budget coverage, not a new reduced-budget benchmark."""

import argparse
import csv
import math
from pathlib import Path

DEFAULT_CSV = (
    Path(__file__).resolve().parents[1]
    / "results/qwen4-iq3-20261211/48889614299-1/task-results.csv"
)
DEFAULT_CAPS = (512, 1024, 2048, 4096, 8192, 16384)


def read_tasks(path):
    tasks = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            task = row["task_id"]
            if task in seen:
                raise ValueError(f"Duplicate task ID: {task}")
            seen.add(task)
            length = int(row["generated_tokens"])
            elapsed = float(row["elapsed_s"])
            rate = float(row["decode_tps"]) if length else 0.0
            status = row["expanded_pass"].strip().lower()
            if (
                length < 0 or not math.isfinite(elapsed) or elapsed < 0
                or (length and (not math.isfinite(rate) or rate <= 0))
                or status not in ("true", "false")
            ):
                raise ValueError(f"Invalid or missing measurement: {task}")
            tasks.append((length, elapsed, rate, status == "true"))
    if not tasks:
        raise ValueError("No task records")
    return tasks


def estimate(tasks, cap):
    retained = sum(passed and length <= cap for length, _, _, passed in tasks)
    seconds = 0.0
    for length, elapsed, rate, _ in tasks:
        removed = (length - cap) / rate if length > cap else 0.0
        if removed > elapsed:
            raise ValueError("Decode time estimate exceeds observed request time")
        seconds += elapsed - removed
    return retained, seconds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=DEFAULT_CSV)
    parser.add_argument("--caps", type=int, nargs="+", default=DEFAULT_CAPS)
    parser.add_argument("--expected-count", type=int, default=542,
                        help="Reject incomplete datasets; override for another suite")
    args = parser.parse_args()
    if any(cap <= 0 for cap in args.caps):
        parser.error("Caps must be positive")
    tasks = read_tasks(args.csv)
    if len(tasks) != args.expected_count:
        raise ValueError(f"Expected {args.expected_count} tasks, got {len(tasks)}")
    actual_passes = sum(t[3] for t in tasks)
    print("Retrospective estimate; not a measured lower-budget run.")
    print(f"{len(tasks)} tasks; {actual_passes} expanded passes; "
          f"{sum(t[1] for t in tasks):.2f} observed request seconds")
    print("| Tokens | Retained passes | Pass retention | All-task coverage | "
          "Estimated min | Estimated passes/h |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: |")
    for cap in sorted(set(args.caps)):
        count, seconds = estimate(tasks, cap)
        retention = f"{count / actual_passes:.1%}" if actual_passes else "n/a"
        hourly = f"{count * 3600 / seconds:.1f}" if seconds else "n/a"
        print(f"| {cap:,} | {count} | {retention} | {count / len(tasks):.1%} | "
              f"{seconds / 60:.1f} | {hourly} |")


if __name__ == "__main__":
    main()
