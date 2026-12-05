"""Evaluate fixed likelihood-weighted decisions and paired ranking diagnostics."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import math
from pathlib import Path

from data import read_test
from paired import family_index
from policy import POLICIES, VIEWS, choose, gains
from pool import records
from relation_score import grade, paired


def collect(stage, entries, ids):
    observed = {}
    for row in records(stage.glob("rank-*.jsonl")):
        k = row["id"]
        if k in observed or k not in ids:
            raise ValueError(f"Invalid or repeated verdict item {k}")
        candidates = row["candidates"]
        if set(candidates) != {x["key"] for x in entries[k]["options"]}:
            raise ValueError(f"Unexpected candidate coverage {k}")
        for values in candidates.values():
            if set(values) != set(VIEWS):
                raise ValueError(f"Missing view {k}")
            for view in VIEWS:
                flips = []
                for call in values[view]:
                    flips.append(call["reverse"])
                    a, b = call["logp"]["A"], call["logp"]["B"]
                    target = b - a if call["reverse"] else a - b
                    if not math.isclose(call["log_odds"], target) or bool(call["visual_tokens"]) != (view == "original"):
                        raise ValueError(f"Incorrect score or image metadata {k}")
                if flips != [False, True]:
                    raise ValueError(f"Unmatched label orderings {k}")
        observed[k] = candidates
    expected = {k for k in ids if entries[k]["options"]}
    if set(observed) != expected:
        raise ValueError(f"Incomplete verdict items: {len(observed)}/{len(expected)}")
    return observed


def samples(rows, entries, gold, run):
    root = Path("outputs/thinking_math_failure_audit/v1/shared/source_metadata")
    evidence = {}
    for r in records(root.glob("part-*.jsonl")):
        key = r["metadata_key"]
        if key.startswith("mv:") and key.endswith("::evidence"):
            evidence[key.split(":")[1]] = r["source_metadata"]["prompt"].split("\n\n", 1)[0]
    selected = {}
    for label, test in (("lift_rescue", lambda c: c["image_lift"] and not c["plurality"]),
                        ("lift_regression", lambda c: c["plurality"] and not c["image_lift"]),
                        ("image_confidence_rescue", lambda c: c["image_confidence"] and not c["plurality"]),
                        ("image_confidence_regression", lambda c: c["plurality"] and not c["image_confidence"])):
        eligible = [r for r in rows if r["id"] in evidence and test(r["correct"])]
        cases = sorted(eligible, key=lambda x: sha256(f"visual-likelihood-v1|{label}|{x['id']}".encode()).digest())[:5]
        selected[label] = [{**r, "source_evidence": evidence[r["id"]], "question": gold[r["id"]]["question"],
                            "gold": gold[r["id"]]["answer"], "entry": entries[r["id"]]} for r in cases]
    (run / "output_analysis/case_sample.json").write_text(json.dumps(selected, ensure_ascii=False, indent=2) + "\n")


def summarize(rows, logs):
    n = len(rows)
    total = {p: sum(r["correct"][p] for r in rows) for p in ("native", "plurality", *POLICIES)}
    if n != 3040 or total["native"] != 1887 or total["plurality"] != 1957:
        raise ValueError(f"Incomplete exact benchmark replay: {n}, {total}")
    fam = family_index()
    rankings = {p: Counter() for p in POLICIES}
    for row in rows:
        d = row["signals"]
        positive = [key for key, result in row["candidate_correct"].items() if result]
        negative = [key for key, result in row["candidate_correct"].items() if not result]
        for policy in POLICIES:
            for a in positive:
                for b in negative:
                    diff = d[a][policy] - d[b][policy]
                    outcome = "tie" if abs(diff) < 1e-6 else "correct_higher" if diff > 0 else "incorrect_higher"
                    rankings[policy][outcome] += 1
    calls = [c for groups in logs.values() for item in groups.values() for view in item.values() for c in view]
    return {
        "n": n, "n_candidates": sum(len(x) for x in logs.values()), "n_likelihood_calls": len(calls),
        "prompt_tokens": sum(x["prompt_tokens"] for x in calls), "visual_tokens": sum(x["visual_tokens"] for x in calls),
        "correct": total, "accuracy_pct": {p: 100*v/n for p,v in total.items()},
        "policy_vs_plurality": {p: paired(rows, p, "plurality", fam) for p in POLICIES},
        "policy_vs_native": {p: paired(rows, p, "native", fam) for p in ("plurality", *POLICIES)},
        "image_vs_text_confidence": paired(rows, "image_confidence", "text_confidence", fam),
        "within_item_pair_ranking": {p: dict(v) for p,v in rankings.items()},
        "shortlist_any_correct_including_default": sum(r["any_correct"] for r in rows),
    }


def main(run, phase):
    docs = read_test()
    native = json.loads((run / "native.json").read_text())
    entries = {e["id"]: e for e in json.loads((run / "pool.json").read_text())}
    ids = set(docs) if phase == "full" else set(json.loads((run / "smoke_ids.json").read_text()))
    if set(docs) != set(native) or set(docs) != set(entries):
        raise ValueError("Pool metadata differs from official test")
    stage = run / phase
    logs = collect(stage, entries, ids)
    keys = sorted(ids, key=int)
    context = {}

    def work():
        for key in keys:
            item = entries[key]
            signals = {k: gains(v) for k,v in logs.get(key, {}).items()}
            outcomes = {p: choose(p, item, signals) for p in POLICIES}
            chosen = {p: o["key"] for p,o in outcomes.items()}
            finals = {"native": native[key]["final"], "plurality": item["default"]["final"],
                      **{p: o["final"] for p,o in outcomes.items()}}
            finals.update({f"candidate_{i}": o["final"] for i,o in enumerate(item["options"])})
            context[key] = (signals, chosen)
            yield docs[key], finals

    rows = []
    with ProcessPoolExecutor(max_workers=8) as process:
        for key, marks in zip(keys, process.map(grade, work(), chunksize=24), strict=True):
            if marks["native"] != native[key]["correct"]:
                raise ValueError(f"Frozen native check failed at {key}")
            signals, chosen = context[key]
            opt = {o["key"]: marks[f"candidate_{i}"] for i,o in enumerate(entries[key]["options"])}
            rows.append({"id": key, "subject": docs[key]["subject"], "signals": signals, "selected": chosen,
                         "correct": {p: marks[p] for p in ("native", "plurality", *POLICIES)},
                         "candidate_correct": opt, "any_correct": marks["plurality"] or any(opt.values())})
    if phase == "smoke":
        (stage / "validated.json").write_text(json.dumps({"items": len(rows), "pairs": sum(len(x) for x in logs.values())}) + "\n")
        print(f"Validated all binary probability receipts on {len(rows)} smoke items", flush=True)
    else:
        result = summarize(rows, logs)
        (stage / "scored.json").write_text(json.dumps(rows, ensure_ascii=False) + "\n")
        (stage / "scores.json").write_text(json.dumps(result, indent=2) + "\n")
        samples(rows, entries, docs, run)
        print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("phase", choices=("smoke", "full"))
    a = p.parse_args()
    main(a.run, a.phase)
