"""Compare one-vote fixed-historical-pool policies on the full official scorer."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from candidates import answer_key, final_segment
from data import read_test
from expression import execute
from generate import CAP
from paired import family_index
from pool import collect, records, shortlist
from relation_score import grade, paired


def prepare(run):
    data = collect(Path("runs/mathvision_premise_20261122_v2"), Path("runs/mathvision_uncertainty_lookback_20261122"),
                   Path("runs/mathvision_relation_reading_20261123"))
    ids = {x["id"] for x in json.loads((run / "inputs.json").read_text())}
    if len(ids) != 3040 or ids != set(data) or any("fresh_resample" not in by_source for by_source in data.values()):
        raise ValueError("Missing comparison candidate")
    (run / "pool.json").write_text(json.dumps(data, ensure_ascii=False) + "\n")
    smoke = sorted(ids, key=lambda k: sha256(f"executable-smoke-v1|{k}".encode()).digest())[:24]
    (run / "smoke_ids.json").write_text(json.dumps(smoke) + "\n")


def route(key, source, challenge, option_count):
    raw = final_segment(challenge["raw"])
    proposed, execution = execute(raw, option_count)
    resolved = "\\boxed{" + execution["answer"] + "}" if execution["status"] == "computed" else proposed
    group = {k: v for k, v in source.items() if k != "fresh_resample"}
    finals = {
        "native": source["native"], "pooled_without_vote": shortlist(key, group)["default"]["final"],
        "resample": shortlist(key, source)["default"]["final"],
        "program_proposal": shortlist(key, {**group, "fresh_resample": proposed})["default"]["final"],
        "program_execution": shortlist(key, {**group, "fresh_resample": resolved})["default"]["final"],
        "resample_candidate": source["fresh_resample"], "proposal_candidate": proposed, "executed_candidate": resolved,
    }
    return finals, execution


def evidence_notes():
    root = Path("outputs/thinking_math_failure_audit/v1/shared/source_metadata")
    notes = {}
    for row in records(root.glob("part-*.jsonl")):
        name = row["metadata_key"]
        if name.startswith("mv:") and name.endswith("::evidence"):
            notes[name.split(":")[1]] = row["source_metadata"]["prompt"].split("\n\n", 1)[0]
    return notes


def export_cases(run, rows, outcomes, docs, raw):
    notes = evidence_notes()
    groups = {
        "compute_rescues_candidate": lambda c: not c["proposal_candidate"] and c["executed_candidate"],
        "compute_hurts_candidate": lambda c: c["proposal_candidate"] and not c["executed_candidate"],
        "computed_and_wrong": lambda c: not c["executed_candidate"],
        "consensus_rescue": lambda c: not c["resample"] and c["program_execution"],
        "consensus_regression": lambda c: c["resample"] and not c["program_execution"],
    }
    sample = {}
    for name, pred in groups.items():
        relevant = [r for r in rows if r["id"] in notes and pred(r["correct"]) and
                    (name != "computed_and_wrong" or r["execution"]["status"]=="computed")]
        chosen = sorted(relevant, key=lambda x: sha256(f"executable-v1|{name}|{x['id']}".encode()).digest())[:5]
        sample[name] = [{
            **r, "question": docs[r["id"]]["question"], "options": docs[r["id"]]["options"], "gold": docs[r["id"]]["answer"],
            "source_evidence": notes[r["id"]], "finals": outcomes[r["id"]],
            "original_challenger_excerpt": raw[r["id"]]["raw"][-6000:],
            "image": f"images/{r['id']}_0.jpg",
        } for r in chosen]
    (run / "output_analysis/case_sample.json").write_text(json.dumps(sample, ensure_ascii=False, indent=2) + "\n")


def main(run, phase):
    if phase == "prepare":
        prepare(run)
        return
    stage = run / phase
    docs = read_test()
    native = json.loads((run / "native.json").read_text())
    sources = json.loads((run / "pool.json").read_text())
    expected = set(docs) if phase == "full" else set(json.loads((run / "smoke_ids.json").read_text()))
    raw = {}
    for row in records(stage.glob("rank-*.jsonl")):
        k = row["id"]
        if k in raw or row["cap"] != CAP or not 0 < row["tokens"] <= CAP or not 0 < row["visual_tokens"] <= row["prompt_tokens"]:
            raise ValueError(f"Invalid or repeated generation receipt for {k}")
        raw[k] = row
    if set(raw) != expected or set(sources) != set(docs):
        raise ValueError("Incorrect evaluation coverage")
    keys = sorted(expected, key=int)
    outcomes, audit = {}, {}

    def work():
        for key in keys:
            final, receipt = route(key, sources[key], raw[key], len(docs[key]["options"]))
            outcomes[key] = final
            audit[key] = receipt
            yield docs[key], final

    rows = []
    with ProcessPoolExecutor(max_workers=8) as pool:
        for key, marks in zip(keys, pool.map(grade, work(), chunksize=24), strict=True):
            if marks["native"] != native[key]["correct"]:
                raise ValueError(f"Native scorer differs for {key}")
            rows.append({"id": key, "subject": docs[key]["subject"], "execution": audit[key], "correct": marks})
    if phase == "smoke":
        hits = sum(r["execution"]["status"]=="computed" for r in rows)
        if not hits:
            raise ValueError("No executable calculation in the technical smoke")
        (stage / "validated.json").write_text(json.dumps({"items": len(rows), "computed": hits}) + "\n")
        print(f"Validated {len(rows)} technical cases and {hits} valid artifacts", flush=True)
        return

    totals = {arm: sum(r["correct"][arm] for r in rows) for arm in rows[0]["correct"]}
    if totals["native"] != 1887 or totals["resample"] != 1957:
        raise ValueError(f"Frozen exact score failed to replay: {totals}")
    family = family_index()
    result = {"n": len(rows), "correct": totals, "accuracy_pct": {arm: 100*n/len(rows) for arm,n in totals.items()},
              "execution_status": dict(Counter(r["execution"]["status"] for r in rows)),
              "invalid_reasons": dict(Counter(r["execution"].get("reason") for r in rows if r["execution"]["status"]=="invalid")),
              "program_versus_resample": paired(rows,"program_execution","resample",family),
              "execution_versus_proposal": paired(rows,"program_execution","program_proposal",family),
              "executed_candidate_versus_proposed_candidate": paired(rows,"executed_candidate","proposal_candidate",family),
              "program_versus_native": paired(rows,"program_execution","native",family),
              "no_committed_program_final": sum(not final_segment(x["raw"]) for x in raw.values()),
              "total_tokens": sum(r["tokens"] for r in raw.values())}
    (stage / "scored.json").write_text(json.dumps(rows, ensure_ascii=False) + "\n")
    (stage / "scores.json").write_text(json.dumps(result, indent=2) + "\n")
    export_cases(run, rows, outcomes, docs, raw)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("phase", choices=("prepare", "smoke", "full"))
    a = p.parse_args()
    main(a.run, a.phase)
