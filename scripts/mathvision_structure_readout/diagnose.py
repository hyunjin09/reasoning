"""Summarize paired readout behavior and export a blinded source-audit sample."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from candidates import answer_key, final_segment
from data import read_test
from paired import family_index
from pool import records
from prompts import ARMS
from relation_score import paired
from score import load_receipts
from view_score import load_source_notes


def counts(rows):
    out = Counter(n=len(rows))
    for row in rows:
        c = row["correct"]
        for arm in ARMS:
            pool = c[f"{arm}_pool"]
            any_correct = c["prior_any"] or c[arm]
            out[arm] += c[arm]
            out[f"{arm}_pool"] += pool
            out[f"{arm}_prior_candidate_missing_now_new"] += not c["prior_any"] and c[arm]
            out[f"{arm}_selection_failure"] += any_correct and not pool
            out[f"{arm}_no_correct_candidate"] += not any_correct
            out[f"{arm}_read_cap"] += row["read"][arm]["capped"]
            out[f"{arm}_solver_no_recognized_final"] += not row["read"][arm]["solver_final"]
        out["new_wrong_even_with_both_readers"] += not (c["prior_any"] or c["generic"] or c["structure"])
    return dict(out)


def main(run, archived):
    out = run / "output_analysis"
    rows = json.loads((run / "full/scored.json").read_text())
    docs = read_test()
    prior = {r["id"]:r for r in records((archived / "items.jsonl",))}
    keys = {r["id"] for r in rows}
    if len(rows) != 3040 or set(docs) != keys or set(prior) != keys:
        raise ValueError("Invalid full test coverage")
    raw = load_receipts(run, "full", keys)
    groups = defaultdict(list)
    for r in rows:
        ident = r["id"]
        r["read"] = {arm:{"capped":rec["observed"]["finish_reason"] == "length",
                         "read_tokens":rec["observed"]["tokens"],
                         "solver_tokens":rec["solve"]["tokens"],
                         "solver_final":answer_key(final_segment(rec["solve"]["raw"]))}
                     for arm,rec in raw[ident].items()}
        groups["subject=" + r["subject"]].append(r)
        groups[f"known_structure={prior[ident]['structured']}"].append(r)
        groups["read_cap=" + ",".join(arm for arm in ARMS if r["read"][arm]["capped"])].append(r)
        for field, needed in (prior[ident]["evidence_types"] or {}).items():
            if needed is True:
                groups["requires=" + field].append(r)
    family = family_index()
    report = {"all":counts(rows), "paired_slices":{}}
    for label, group in sorted(groups.items()):
        entry = counts(group)
        if len(group) >= 20:
            entry["planned_policy_pair_within_slice"] = paired(group,"structure_pool","generic_pool",family)
        report["paired_slices"][label] = entry
    (out / "extended_diagnostics.json").write_text(json.dumps(report, indent=2) + "\n")
    with (out / "audited_items.jsonl").open("w") as stream:
        for r in rows:
            stream.write(json.dumps(r, ensure_ascii=False) + "\n")

    notes = load_source_notes()
    inputs = {x["id"]:x for x in json.loads((run / "inputs.json").read_text())}
    selected = json.loads((out / "source_audit_ids.json").read_text())
    source_only = []
    reread = []
    for label, ids in selected.items():
        for ident in ids:
            source_only.append({"id":ident, "structured":label == "true", "image":inputs[ident]["images"][0],
                                "question":docs[ident]["question"], "evidence":notes[ident],
                                "observations":{a:raw[ident][a]["observed"]["raw"] for a in ARMS}})
            reread.append({"id":ident,"solve_tails":{a:raw[ident][a]["solve"]["raw"][-6000:] for a in ARMS}})
    (out / "source_only_sample.json").write_text(json.dumps(source_only, indent=2, ensure_ascii=False) + "\n")
    (out / "source_sample_solver_traces.json").write_text(json.dumps(reread, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report["all"],indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("archived_audit",type=Path)
    args = parser.parse_args()
    main(args.run,args.archived_audit)
