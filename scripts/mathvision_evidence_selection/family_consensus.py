"""Measure the effect of requiring agreement across two generation families."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np
from lmms_eval.tasks.mathvision.utils import mathvision_aggregate_results_eval, mathvision_process_results

from data import read_test
from paired import family_index

FAMILIES = (
    frozenset(("lookback", "single", "compare")),
    frozenset(("paper_greedy", "paper_lookback")),
)
METRIC = "mathvision_standard_eval"


def unique_leader(votes):
    leaders = votes.most_common(2)
    if leaders and (len(leaders) == 1 or leaders[0][1] > leaders[1][1]):
        return leaders[0][0]
    return None


def select(entry):
    baseline = entry["baseline"]
    candidates = entry["candidates"]
    options = {candidate["id"]: candidate for candidate in candidates}
    plurality = unique_leader(Counter({c["id"]: c["support"] for c in candidates}))
    votes = []
    for family in FAMILIES:
        counts = Counter({c["id"]: len(family.intersection(c["sources"])) for c in candidates})
        votes.append(unique_leader(+counts))
    if not baseline["answer"]:
        return options.get(plurality, baseline), plurality, votes, "missing_default"
    if votes[0] is not None and votes[0] == votes[1]:
        return options[votes[0]], plurality, votes, "agreed"
    return baseline, plurality, votes, "unconfirmed"


def grade(payload):
    doc, final = payload
    return mathvision_process_results(doc, [final])[METRIC]


def compare(rows, comparator, families):
    deltas = [int(row["correct"]["family_consensus"]) - int(row["correct"][comparator]) for row in rows]
    clusters = defaultdict(list)
    for row, delta in zip(rows, deltas):
        clusters[families[row["id"]]].append(delta)
    amounts = np.array([(sum(group), len(group)) for group in clusters.values()])
    rng = np.random.default_rng(42)
    sampled = rng.integers(len(amounts), size=(4000, len(amounts)), dtype=np.int32)
    totals = amounts[sampled].sum(axis=1)
    return {
        "difference_pp": 100 * sum(deltas) / len(rows),
        "family_ci95_pp": np.percentile(100 * totals[:, 0] / totals[:, 1], [2.5, 97.5]).tolist(),
        "rescues": deltas.count(1),
        "regressions": deltas.count(-1),
        "different_answers": sum(row["chosen"]["family_consensus"] != row["chosen"][comparator] for row in rows),
    }


def main(run, previous):
    gold = read_test()
    families = family_index()
    prior = json.loads(previous.read_text())
    old = {row["id"]: row for row in prior}
    with (run / "candidates.jsonl").open() as handle:
        candidates = [json.loads(line) for line in handle]
    ids = [entry["id"] for entry in candidates]
    if len(ids) != len(gold) or len(prior) != len(gold) or set(ids) != set(gold) or set(old) != set(gold):
        raise ValueError("Full-test IDs differ from the previous evaluation")

    rows = []
    payloads = []
    for entry in candidates:
        key = entry["id"]
        picked, plurality, votes, reason = select(entry)
        earlier = old[key]
        if (plurality or "0") != earlier["chosen"]["consensus"]:
            raise ValueError(f"Frozen plurality failed to replay for {key}")
        rows.append({
            "id": key,
            "correct": dict(earlier["correct"]),
            "chosen": {**earlier["chosen"], "family_consensus": picked["id"]},
            "family_votes": votes,
            "reason": reason,
        })
        payloads.append((gold[key], picked["final"]))
    with ProcessPoolExecutor(max_workers=8) as pool:
        marks = list(pool.map(grade, payloads, chunksize=24))
    for row, mark in zip(rows, marks):
        row["correct"]["family_consensus"] = bool(mark["scores"][0])
    result = {
        "n": len(rows),
        "correct": sum(row["correct"]["family_consensus"] for row in rows),
        "accuracy_pct": mathvision_aggregate_results_eval(marks),
        "versus_baseline": compare(rows, "baseline", families),
        "versus_plurality": compare(rows, "consensus", families),
        "reasons": dict(Counter(row["reason"] for row in rows)),
    }
    (run / "scored.json").write_text(json.dumps(rows, indent=2) + "\n")
    (run / "scores.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("previous", type=Path)
    args = parser.parse_args()
    main(args.run, args.previous)
