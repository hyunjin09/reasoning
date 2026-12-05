"""Validate the sealed paired outputs and grade exact committed finals with lmms-eval."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

import numpy as np
from lmms_eval.tasks.mathvision.utils import mathvision_process_results

from candidates import final_segment
from data import read_test
from method import ARMS, CHALLENGER_SEED, CHOOSE_TOKENS, EXTRA_TOKENS
from paired import family_index


def grade(payload):
    doc, finals = payload
    distinct = list(dict.fromkeys(finals.values()))
    marks = mathvision_process_results(doc, distinct)["mathvision_standard_eval"]["scores"]
    scored = dict(zip(distinct, marks))
    return {key: bool(scored[final]) for key, final in finals.items()}


def paired(rows, policy, reference, families):
    cells = defaultdict(list)
    deltas = []
    for row in rows:
        delta = int(row["correct"][policy]) - int(row["correct"][reference])
        deltas.append(delta)
        cells[families[row["id"]]].append(delta)
    cluster = np.array([(sum(group), len(group)) for group in cells.values()])
    rng = np.random.default_rng(42)
    draws = rng.integers(len(cluster), size=(4000, len(cluster)), dtype=np.int32)
    sampled = cluster[draws].sum(axis=1)
    return {
        "difference_pp": 100 * sum(deltas) / len(rows),
        "family_ci95_pp": np.percentile(100 * sampled[:, 0] / sampled[:, 1], [2.5, 97.5]).tolist(),
        "families": len(cells), "rescues": deltas.count(1), "regressions": deltas.count(-1),
    }


def check(key, x):
    calls = x["calls"]
    challenge = x["challenge"]
    aux_tokens = sum(c["tokens"] for label, c in calls.items() if label != "choose")
    if challenge["cap"] != EXTRA_TOKENS - CHOOSE_TOKENS - aux_tokens:
        raise ValueError(f"Remainder budget differs on {key}")
    steps = [challenge, *calls.values()]
    if any(c["tokens"] > c["cap"] or not c["visual_tokens"] for c in steps):
        raise ValueError(f"Invalid output cap or missing original image on {key}")
    if x["generated_tokens"] != sum(c["tokens"] for c in steps) or x["generated_tokens"] > EXTRA_TOKENS:
        raise ValueError(f"Invalid generated token count on {key}")
    if final_segment(challenge["raw"]) != x["challenger_final"]:
        raise ValueError(f"Inconsistent committed final on {key}")
    if x["arm"] == "resample" and any(c in calls for c in ("plan", "read")):
        raise ValueError(f"Auxiliary observation entered the resampling control on {key}")
    if x["arm"] == "generic" and ("read" not in calls or "plan" in calls):
        raise ValueError(f"Unmatched general reobservation on {key}")
    if x["arm"] == "relation" and "plan" not in calls:
        raise ValueError(f"Missing relation planner on {key}")
    if x["selected"] not in ("native", "challenger") or x["seed"] != CHALLENGER_SEED:
        raise ValueError(f"Invalid selection or seed on {key}")
    native_first = sha256(f"comparison-order|{x['id']}".encode()).digest()[0] % 2 == 0
    if x["native_first"] != native_first:
        raise ValueError(f"Candidate-order mismatch on {key}")


def coverage(stage, ids):
    found = defaultdict(dict)
    for path in sorted(stage.glob("rank-*.jsonl")):
        with path.open() as handle:
            for line in handle:
                row = json.loads(line)
                key, arm = row["id"], row["arm"]
                if arm not in ARMS or arm in found[key]:
                    raise ValueError(f"Unexpected or repeated row {key}/{arm}")
                check((key, arm), row)
                found[key][arm] = row
    if set(found) != ids or any(set(arms) != set(ARMS) for arms in found.values()):
        raise ValueError(f"Expected three arms on {len(ids)} items; found {len(found)} IDs")
    for key, arms in found.items():
        gen = arms["generic"]["calls"]["read"]
        specified = arms["relation"]["calls"].get("read")
        if specified and gen["visual_tokens"] != specified["visual_tokens"]:
            raise ValueError(f"Unmatched reader visual tokens on {key}")
        if gen["visual_tokens"] <= arms["generic"]["challenge"]["visual_tokens"]:
            raise ValueError(f"The extra reader image is missing on {key}")
    return found


def summarize(rows, records, docs, families):
    n = len(rows)
    outcomes = {"native": {"correct": sum(r["correct"]["native"] for r in rows)}}
    for arm in ARMS:
        raw = [records[r["id"]][arm] for r in rows]
        control = f"{arm}_challenger"
        outcomes[arm] = {
            "correct": sum(r["correct"][arm] for r in rows),
            "challenger_correct": sum(r["correct"][control] for r in rows),
            "pair_correct_candidate": sum(r["correct"]["native"] or r["correct"][control] for r in rows),
            "novel_correct_candidates": sum(not r["correct"]["native"] and r["correct"][control] for r in rows),
            "no_challenger_final": sum(not x["challenger_final"] for x in raw),
            "solver_cap_hits": sum(r["challenge"]["finish_reason"] == "length" for r in raw),
            "decisions": dict(Counter(r["decision"] for r in raw)),
            "routing": dict(Counter(r["routing"] for r in raw)),
            "median_generated_tokens": median(r["generated_tokens"] for r in raw),
            "generated_tokens": sum(r["generated_tokens"] for r in raw),
            "prompt_tokens": sum(c["prompt_tokens"] for r in raw for c in (r["challenge"], *r["calls"].values())),
            "visual_tokens": sum(c["visual_tokens"] for r in raw for c in (r["challenge"], *r["calls"].values())),
            "any_judge_truncation": sum(bool(r["truncated_for_judge"]) for r in raw),
            "versus_native": paired(rows, arm, "native", families),
        }
    for values in outcomes.values():
        values["accuracy_pct"] = 100 * values["correct"] / n
    return {
        "n": n,
        "outcomes": outcomes,
        "primary_relation_vs_resample": paired(rows, "relation", "resample", families),
        "relation_vs_generic": paired(rows, "relation", "generic", families),
        "relation_challenger_vs_resample_challenger": paired(rows, "relation_challenger", "resample_challenger", families),
        "relation_challenger_vs_generic_challenger": paired(rows, "relation_challenger", "generic_challenger", families),
    }


def main(run, phase):
    docs = read_test()
    native = json.loads((run / "native.json").read_text())
    stage = run / phase
    ids = set(docs) if phase == "full" else set(json.loads((run / "smoke_ids.json").read_text()))
    records = coverage(stage, ids)
    if phase == "smoke":
        if not any(arms["relation"]["observations"] for arms in records.values()):
            raise ValueError("Technical smoke never completed any planned observation")
        if not any("choose" in row["calls"] for arms in records.values() for row in arms.values()):
            raise ValueError("Technical smoke never reached the common selector")
    ordered = sorted(ids, key=int)

    def payloads():
        for key in ordered:
            base = native[key]["final"]
            finals = {"native": base}
            for arm, row in records[key].items():
                finals[f"{arm}_challenger"] = row["challenger_final"]
                finals[arm] = row["challenger_final"] if row["selected"] == "challenger" else base
            yield docs[key], finals

    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = [
            {"id": key, "subject": docs[key]["subject"], "correct": marks}
            for key, marks in zip(ordered, pool.map(grade, payloads(), chunksize=24), strict=True)
        ]
    if any(r["correct"]["native"] != native[r["id"]]["correct"] for r in rows):
        raise ValueError("The pinned scorer failed to reproduce a native item")
    if phase == "smoke":
        # This gate verifies scorer compatibility and file coverage without displaying accuracy.
        (stage / "validated.json").write_text(json.dumps({"items": len(rows), "arms_per_item": len(ARMS)}) + "\n")
        print(f"Technical validation reproduced all {len(rows)} smoke baseline scores and checked all three arms", flush=True)
        return
    scores = summarize(rows, records, docs, family_index())
    (stage / "scored.json").write_text(json.dumps(rows, ensure_ascii=False) + "\n")
    (stage / "scores.json").write_text(json.dumps(scores, indent=2) + "\n")
    print(json.dumps(scores, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", choices=("smoke", "full"))
    args = parser.parse_args()
    main(args.run, args.phase)
