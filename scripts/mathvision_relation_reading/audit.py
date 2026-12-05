"""Audit all paired outputs and export fixed source-checkable case samples."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from candidates import answer_key
from data import read_test
from method import ARMS, parse_targets
from score import coverage


def source_annotations():
    root = Path("outputs/thinking_math_failure_audit/v1/shared/source_metadata")
    result = {}
    for p in sorted(root.glob("part-*.jsonl")):
        with p.open() as handle:
            for line in handle:
                row = json.loads(line)
                name = row["metadata_key"]
                if name.startswith("mv:") and name.endswith("::evidence"):
                    result[name.split(":")[1]] = row["source_metadata"]
    return result


def tabulate(rows):
    totals = {"n": len(rows), "native_correct": sum(x["correct"]["native"] for x in rows)}
    for arm in ARMS:
        totals.update({
            f"{arm}_final_correct": sum(x["correct"][arm] for x in rows),
            f"{arm}_candidate_correct": sum(x["correct"][f"{arm}_challenger"] for x in rows),
            f"{arm}_correct_in_pair": sum(x["correct"]["native"] or x["correct"][f"{arm}_challenger"] for x in rows),
            f"{arm}_rescue": sum(x["correct"][arm] and not x["correct"]["native"] for x in rows),
            f"{arm}_regression": sum(not x["correct"][arm] and x["correct"]["native"] for x in rows),
        })
    return totals


def strata(rows, annotation):
    by_group = defaultdict(list)
    for row in rows:
        by_group["subject", row["subject"]].append(row)
        item = annotation.get(row["id"])
        if item is not None:
            by_group["structured", str(item["has_structured_atom"])].append(row)
            subfacts = sum((r.get("structured_subfact_count") or 0) for r in item["atom_metadata"] if r["atom_type"] == "structured_layout")
            size = "none" if subfacts == 0 else "1-4" if subfacts < 5 else "5-9" if subfacts < 10 else "10-19" if subfacts < 20 else "20+"
            by_group["structure_size", size].append(row)
            for flag, present in item.get("evidence_types", {}).items():
                if present is True:
                    by_group["evidence_type", flag].append(row)
    return [{"dimension": dim, "group": value, **tabulate(group)} for (dim, value), group in sorted(by_group.items())]


def read_stats(raw, rows):
    plans = Counter()
    views = Counter()
    length = defaultdict(list)
    reader = Counter()
    votes = Counter()
    out = {}
    for item in rows:
        key, correct = item["id"], item["correct"]
        record = raw[key]
        linked = {}
        for arm, row in record.items():
            generated = row["challenge"]
            gate = row["calls"].get("choose")
            alternate_correct = correct[f"{arm}_challenger"]
            read = row["calls"].get("read")
            if read:
                reader[arm, read["parsed"] is not None, bool(row["observations"]), read["finish_reason"]] += 1
            votes[arm, row["decision"], correct["native"], alternate_correct] += 1
            length[arm, alternate_correct, bool(row["challenger_final"])].append(generated["tokens"])
            linked[arm] = {
                "decision": row["decision"], "routing": row["routing"], "choice": row["selected"],
                "accepted": row["selected"] == "challenger", "committed": bool(row["challenger_final"]),
                "candidate_key": answer_key(row["challenger_final"]), "observation_present": bool(row["observations"]),
                "judge_valid": gate["parsed"] is not None if gate else None, "judge_cut": row["truncated_for_judge"],
                "generated_tokens": row["generated_tokens"],
            }
        rel = record["relation"]
        plan = rel["calls"]["plan"]["parsed"]
        requests, scopes = parse_targets(plan)
        plans[plan is not None, len(requests), rel["routing"]] += 1
        if scopes:
            local = sum(first != "WHOLE" and (first, last) != ("A1", "D4") for first, last in scopes)
            views[len(scopes), local, bool(rel["observations"])] += 1
        out[key] = {**item, "arms": linked, "structured": len(requests), "scopes": scopes}
    return out, {
        "plan_output": [[*key, value] for key, value in sorted(plans.items())],
        "regions": [[*key, value] for key, value in sorted(views.items())],
        "reader_output": [[*key, value] for key, value in sorted(reader.items())],
        "selector_transitions": [[*key, value] for key, value in sorted(votes.items())],
        "alternative_median_tokens": [[*key, len(values), median(values)] for key, values in sorted(length.items())],
    }


def diagnostic_groups(items):
    groups = defaultdict(list)
    for item in items.values():
        c = item["correct"]
        if c["relation"] and not (c["resample"] or c["generic"]):
            groups["task_specific_final_rescue"].append(item)
        if not c["relation"] and (c["resample"] or c["generic"]):
            groups["controls_beat_relation_final"].append(item)
        if not c["native"] and c["relation_challenger"] and not c["relation"]:
            groups["correct_challenger_not_adopted"].append(item)
        if not any(c[f"{a}_challenger"] for a in ARMS) and not c["native"]:
            groups["all_four_candidates_wrong"].append(item)
        if c["native"] and not c["relation"]:
            groups["native_correct_overridden"].append(item)
        if not c["native"] and c["relation_challenger"] and not (c["generic_challenger"] or c["resample_challenger"]):
            groups["task_specific_correct_candidate"].append(item)
    return groups


def sample_cases(groups, annotations, raw, docs, native, inputs):
    result = {}
    for name, group in sorted(groups.items()):
        available = [r for r in group if r["id"] in annotations]
        chosen = sorted(available, key=lambda r: sha256(f"relation-output-audit-v1|{name}|{r['id']}".encode()).digest())[:4]
        cases = []
        for row in chosen:
            key = row["id"]
            arms = {}
            for arm, entry in raw[key].items():
                arms[arm] = {k: v for k, v in entry.items() if k != "challenge"}
                arms[arm]["reasoning_excerpts"] = [entry["challenge"]["raw"][:3500], entry["challenge"]["raw"][-6000:]]
            cases.append({
                "id": key, "status": row, "question": docs[key]["question"], "options": docs[key]["options"],
                "gold": docs[key]["answer"], "source_evidence": annotations[key]["prompt"].split("\n\n", 1)[0],
                "images": inputs[key]["images"], "native_final": native[key]["final"], "records": arms,
            })
        result[name] = {"n": len(group), "annotated": len(available), "cases": cases}
    return result


def main(run):
    stage = run / "full"
    out = run / "output_analysis"
    out.mkdir(exist_ok=True)
    docs = read_test()
    inputs = {row["id"]: row for row in json.loads((run / "inputs.json").read_text())}
    native = json.loads((run / "native.json").read_text())
    rows = json.loads((stage / "scored.json").read_text())
    if len(rows) != len(docs) or {row["id"] for row in rows} != set(docs):
        raise ValueError("Missing scored rows")
    raw = coverage(stage, set(docs))
    annotation = source_annotations()
    items, summary = read_stats(raw, rows)
    breakdowns = strata(rows, annotation)
    groups = diagnostic_groups(items)
    samples = sample_cases(groups, annotation, raw, docs, native, inputs)
    summary.update({"overall": tabulate(rows), "diagnostic_groups": {name: len(group) for name, group in groups.items()}})
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    (out / "case_sample.json").write_text(json.dumps(samples, ensure_ascii=False, indent=2) + "\n")
    with (out / "items.jsonl").open("w") as handle:
        for row in items.values():
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (out / "strata.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(breakdowns[0]))
        writer.writeheader()
        writer.writerows(breakdowns)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    main(parser.parse_args().run)
