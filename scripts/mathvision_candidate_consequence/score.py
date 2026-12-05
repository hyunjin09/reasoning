"""Evaluate every assigned item and preserve answer-choice failures for review."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from data import read_test
from paired import family_index
from relation_score import grade, paired
from verify import ARMS, BUDGET, supported


def source_annotations():
    root = Path("outputs/thinking_math_failure_audit/v1/shared/source_metadata")
    evidence = {}
    for path in sorted(root.glob("part-*.jsonl")):
        with path.open() as handle:
            for line in handle:
                row = json.loads(line)
                name = row["metadata_key"]
                if name.startswith("mv:") and name.endswith("::evidence"):
                    evidence[name.split(":")[1]] = row["source_metadata"]["prompt"].split("\n\n", 1)[0]
    return evidence


def load(run, phase, expected, entries):
    data = {}
    for path in sorted((run / phase).glob("rank-*.jsonl")):
        with path.open() as handle:
            for line in handle:
                row = json.loads(line)
                key = row["id"], row["arm"]
                if key in data or key not in expected:
                    raise ValueError(f"Unexpected or repeated decision {key}")
                options = entries[key[0]]["pair"]
                calls = row["calls"]
                if len(calls) != 2 or any(not 0 < x["visual_tokens"] <= x["prompt_tokens"] or not 0 < x["tokens"] <= x["cap"] or x["cap"] != BUDGET for x in calls):
                    raise ValueError(f"Invalid original-image or generation receipt {key}")
                votes = [supported(x["parsed"], order) for x, order in zip(calls, (options, options[::-1]), strict=True)]
                selected = votes[0] if votes[0] is not None and votes[0] == votes[1] else None
                if row["votes"] != votes or row["selected_key"] != selected:
                    raise ValueError(f"Verifier policy differs from saved decision {key}")
                data[key] = row
    if set(data) != expected:
        raise ValueError(f"Expected {len(expected)} verifier decisions, observed {len(data)}")
    return data


def group_samples(run, entries, rows, results, gold):
    source = source_annotations()
    picks = {}
    groups = (
        ("consequence_rescue", lambda x: not x["correct"]["plurality"] and x["correct"]["consequence"]),
        ("consequence_regression", lambda x: x["correct"]["plurality"] and not x["correct"]["consequence"]),
        ("correct_shortlist_missed", lambda x: x["shortlist_correct"] and not x["correct"]["consequence"]),
        ("consequence_better_than_direct", lambda x: x["correct"]["consequence"] and not x["correct"]["direct"]),
    )
    for label, filtered in groups:
        matched = [x for x in rows if filtered(x)]
        eligible = [x for x in matched if x["id"] in source and entries[x["id"]]["pair"]]
        chosen = sorted(eligible, key=lambda x: sha256(f"consequence-review-v1|{label}|{x['id']}".encode()).digest())[:5]
        cases = []
        for row in chosen:
            key = row["id"]
            cases.append({
                **row, "gold": gold[key]["answer"], "question": gold[key]["question"], "options": gold[key]["options"],
                "source_evidence": source[key], "entry": entries[key],
                "judgments": {arm: results[key, arm]["calls"] for arm in ARMS},
                "image": f"images/{key}_0.jpg",
            })
        picks[label] = {"total": len(matched), "annotated": len(eligible), "cases": cases}
    (run / "output_analysis" / "case_sample.json").write_text(json.dumps(picks, ensure_ascii=False, indent=2) + "\n")


def summarize(rows, results):
    summary = {
        "n": len(rows),
        "eligible_pairs": sum(x["has_pair"] for x in rows),
        "any_correct_in_pair_or_default": sum(x["shortlist_correct"] for x in rows),
    }
    native_correct = sum(x["correct"]["native"] for x in rows)
    if len(rows) != 3040 or native_correct != 1887 or sum(x["correct"]["plurality"] for x in rows) != 1957:
        raise ValueError("Stored native and pooled references failed to replay")
    families = family_index()
    for arm in ("native", "plurality", *ARMS):
        correct = sum(x["correct"][arm] for x in rows)
        values = {"n_correct": correct, "accuracy_pct": 100 * correct / len(rows)}
        if arm != "native":
            values["versus_native"] = paired(rows, arm, "native", families)
        if arm in ARMS:
            work = [result for (_, a), result in results.items() if a == arm]
            calls = [x for r in work for x in r["calls"]]
            values.update({
                "versus_plurality": paired(rows, arm, "plurality", families),
                "overrides": sum(x["selected"][arm] != x["selected"]["plurality"] for x in rows),
                "two_order_agreements": sum(r["selected_key"] is not None for r in work),
                "invalid_calls": sum(x["parsed"] is None for x in calls),
                "tokens": {k: sum(x[k] for x in calls) for k in ("tokens", "prompt_tokens", "visual_tokens")},
                "evaluated_decisions": len(work),
                "finish_reasons": dict(Counter(x["finish_reason"] for x in calls)),
            })
        summary[arm] = values
    summary["primary_consequence_vs_direct"] = paired(rows, "consequence", "direct", families)
    return summary


def main(run, phase):
    docs = read_test()
    original = json.loads((run / "native.json").read_text())
    entries = {x["id"]: x for x in json.loads((run / "pool.json").read_text())}
    ids = set(entries) if phase == "full" else set(json.loads((run / "smoke_ids.json").read_text()))
    if set(entries) != set(original) or set(entries) != set(docs):
        raise ValueError("Frozen pool and scorer inputs differ")
    expected = {(k, arm) for k in ids if entries[k]["pair"] for arm in ARMS}
    results = load(run, phase, expected, entries)
    if phase == "smoke" and any(not any(c["parsed"] for key, row in results.items() if key[1] == arm for c in row["calls"]) for arm in ARMS):
        raise ValueError("Technical smoke never produced valid structured output in an arm")

    keys = sorted(ids, key=int)
    receipt = {}

    def work():
        for key in keys:
            item = entries[key]
            options = {d["key"]: d["final"] for d in (item["default"], *item["pair"])}
            targets = {"native": original[key]["final"], "plurality": item["default"]["final"]}
            chosen = {"plurality": item["default"]["key"]}
            for arm in ARMS:
                outcome = results.get((key, arm), {}).get("selected_key")
                chosen[arm] = chosen["plurality"] if outcome is None else outcome
                targets[arm] = options[chosen[arm]]
            targets.update({f"check_{i}": v for i, v in enumerate(options.values())})
            receipt[key] = chosen
            yield docs[key], targets

    rows = []
    with ProcessPoolExecutor(max_workers=8) as pool:
        for key, marks in zip(keys, pool.map(grade, work(), chunksize=24), strict=True):
            if marks["native"] != original[key]["correct"]:
                raise ValueError(f"Original baseline score changed for {key}")
            rows.append({
                "id": key, "subject": docs[key]["subject"], "selected": receipt[key],
                "has_pair": bool(entries[key]["pair"]),
                "shortlist_correct": any(v for k, v in marks.items() if k.startswith("check_")),
                "correct": {k: v for k, v in marks.items() if not k.startswith("check_")},
            })
    stage = run / phase
    if phase == "smoke":
        (stage / "validated.json").write_text(json.dumps({"items": len(rows), "arms_per_item": len(ARMS)}) + "\n")
        print(f"Checked {len(rows)} technical smoke items without selecting from accuracy", flush=True)
    else:
        summary = summarize(rows, results)
        (stage / "scored.json").write_text(json.dumps(rows, ensure_ascii=False) + "\n")
        (stage / "scores.json").write_text(json.dumps(summary, indent=2) + "\n")
        group_samples(run, entries, rows, results, docs)
        print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("phase", choices=("smoke", "full"))
    a = p.parse_args()
    main(a.run, a.phase)
