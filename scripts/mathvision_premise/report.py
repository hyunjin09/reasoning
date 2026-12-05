"""Validate all receipts and compute paired MathVision effects by source family."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

import numpy as np

from score import ARMS

PAIRS = [
    ("lookback", "baseline"), ("single", "baseline"), ("compare", "baseline"),
    ("single", "lookback"), ("compare", "lookback"), ("compare", "single"),
]


def load_families():
    families = {}
    for path in sorted(Path("outputs/thinking_math_failure_audit/v1/shared/all_thinking_records").glob("part-*.csv")):
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                if row["dataset"] == "MATH-Vision" and row["condition"] == "image" and row["replicate"] == "0":
                    families[row["item_id"]] = row["family_id"]
    return families


def paired_stats(predictions, families):
    groups = defaultdict(list)
    for key in predictions["baseline"]:
        groups[families[key]].append(key)
    rng = np.random.default_rng(42)
    size = np.array([len(group) for group in groups.values()])
    samples = rng.integers(len(size), size=(4000, len(size)), dtype=np.int32)
    denominator = size[samples].sum(axis=1)
    contrasts = {}
    for arm, control in PAIRS:
        differential = {
            key: int(predictions[arm][key]["correct"]) - int(predictions[control][key]["correct"])
            for key in predictions[arm]
        }
        clustered = np.array([sum(differential[key] for key in group) for group in groups.values()])
        draws = 100 * clustered[samples].sum(axis=1) / denominator
        low, high = np.percentile(draws, [2.5, 97.5])
        outcomes = Counter(differential.values())
        contrasts[f"{arm}-{control}"] = {
            "difference_pp": 100 * sum(differential.values()) / len(differential),
            "ci95_pp": [float(low), float(high)],
            "rescues": outcomes[1], "regressions": outcomes[-1],
            "families": len(groups), "n": len(differential),
        }
    return contrasts


def main(run):
    full = run / "full"
    predictions = {arm: json.loads((full / f"scored-{arm}.json").read_text()) for arm in ARMS}
    families = load_families()
    if any(set(predictions[arm]) != set(families) for arm in ARMS):
        raise ValueError("Could not verify all 3040 predictions against the source families")
    seen = {arm: set() for arm in ARMS}
    for path in sorted(full.glob("*.jsonl")):
        with path.open() as handle:
            for line in handle:
                result = json.loads(line)
                arm, key = result["arm"], result["id"]
                if key in seen[arm]:
                    raise ValueError(f"Duplicate {arm} result {key}")
                seen[arm].add(key)
                if result.get("source") == "baseline":
                    final = result["raw"].split("</think>")[-1].strip() if "</think>" in result["raw"] else ""
                    if final != predictions["baseline"][key]["prediction"]:
                        raise ValueError(f"Baseline fallback changed the answer for {arm} {key}")
                if result.get("source") == "new" and not result.get("read", {}).get("observation"):
                    raise ValueError(f"Unverified observation for {arm} {key}")
    if any(seen[arm] != set(families) for arm in ARMS):
        raise ValueError("Four full arms must each have 3040 verified records")
    report = {
        "scores": json.loads((full / "methods-scores.json").read_text()),
        "paired": paired_stats(predictions, families),
        "bootstrap": {"draws": 4000, "seed": 42, "clustering": "source family"},
    }
    (run / "verified_results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
