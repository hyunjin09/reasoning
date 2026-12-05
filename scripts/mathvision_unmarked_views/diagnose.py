"""Audit every saved MathVision generation without new inference."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np

from candidates import answer_key, final_segment
from paired import family_index
from pool import records
from relation_score import paired
from rendering import ARMS
from score import load


def item_metrics(rows):
    result = Counter()
    for row in rows:
        mark = row["correct"]
        local, global_ = row["new_correct_local"], row["new_correct_global"]
        result["items"] += 1
        result["prior_correct"] += mark["prior_pool"]
        result["local_pool_correct"] += mark["local_pool"]
        result["global_pool_correct"] += mark["global_pool"]
        result["local_pool_only"] += mark["local_pool"] and not mark["global_pool"]
        result["global_pool_only"] += mark["global_pool"] and not mark["local_pool"]
        result["both_pools_wrong"] += not (mark["local_pool"] or mark["global_pool"])
        result["local_pool_wrong_with_available_answer"] += not mark["local_pool"] and (mark["prior_any"] or local)
        result["global_pool_wrong_with_available_answer"] += not mark["global_pool"] and (mark["prior_any"] or global_)
        result["local_pool_wrong_without_available_answer"] += not (mark["local_pool"] or mark["prior_any"] or local)
        result["global_pool_wrong_without_available_answer"] += not (mark["global_pool"] or mark["prior_any"] or global_)
        result["new_correct_in_both_arms"] += not mark["prior_any"] and local and global_
        result["new_correct_only_with_local"] += not mark["prior_any"] and local and not global_
        result["new_correct_only_with_global"] += not mark["prior_any"] and global_ and not local
        result["still_no_correct_candidate"] += not (mark["prior_any"] or local or global_)
        for suffix in ("local", "global"):
            result[f"{suffix}_correct_when_native_wrong"] += not mark["native"] and row[f"new_correct_{suffix}"]
            result[f"{suffix}_pool_rescues_native"] += not mark["native"] and mark[f"{suffix}_pool"]
            result[f"{suffix}_pool_regresses_native"] += mark["native"] and not mark[f"{suffix}_pool"]
    return dict(result)


def main(run, audit):
    rows = json.loads((run / "full/scored.json").read_text())
    ids = {row["id"] for row in rows}
    if len(rows) != 3040 or len(ids) != 3040:
        raise ValueError("Incomplete full scores")
    receipts = load(run / "full", ids)
    prior = {r["id"]: r for r in records((audit / "items.jsonl",))}
    if set(prior) != ids:
        raise ValueError("Full set does not match archived analysis")
    families = family_index()
    handoff = run / "resume_03" / "handoff.json"
    repaired = set(json.loads(handoff.read_text())["missing"]) if handoff.exists() else set()
    slices = defaultdict(list)
    for row in rows:
        key, mark = row["id"], row["correct"]
        row["new_correct_local"] = mark["local_x"] or mark["local_y"]
        row["new_correct_global"] = mark["global_1"] or mark["global_2"]
        row["generations"] = {}
        for arm, receipt in receipts[key].items():
            final = final_segment(receipt["raw"])
            row["generations"][arm] = {
                "finish_reason": receipt["finish_reason"], "tokens": receipt["tokens"],
                "after_think": bool(final), "answer_key": answer_key(final), "boxes": receipt["boxes"],
            }
        slices["subject=" + row["subject"]].append(row)
        if repaired:
            slices[f"bounded_recovery={key in repaired}"].append(row)
        for field in ("structured", "type"):
            slices[f"{field}={prior[key][field]}"].append(row)
        for field, needed in (prior[key].get("evidence_types") or {}).items():
            if needed is True:
                slices[f"requires={field}"].append(row)

    output = {"full": item_metrics(rows), "arms": {}, "paired_slices": {}}
    for arm in ARMS:
        generations = [r["generations"][arm] for r in rows]
        output["arms"][arm] = {
            "finish_reasons": dict(Counter(g["finish_reason"] for g in generations)),
            "no_after_think": sum(not g["after_think"] for g in generations),
            "unrecognized_candidate": sum(g["answer_key"] is None for g in generations),
            "token_quantiles_10_50_90_99": np.percentile([g["tokens"] for g in generations], [10, 50, 90, 99]).tolist(),
        }
    for label, relevant in sorted(slices.items()):
        output["paired_slices"][label] = item_metrics(relevant)
        if len(relevant) >= 20:
            output["paired_slices"][label]["local_pool_vs_global_pool"] = paired(relevant, "local_pool", "global_pool", families)
    out = run / "output_analysis"
    (out / "extended_diagnostics.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    with (out / "audited_items.jsonl").open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps(output["full"], indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("audit", type=Path)
    a = p.parse_args()
    main(a.run, a.audit)
