"""Grade equal-visual-budget candidate generation and pooled answer policies."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from candidates import answer_key, final_segment
from data import read_test
from paired import family_index
from pool import SOURCE_ORDER, records
from relation_score import grade, paired
from rendering import ARMS, CAP, SEEDS


def vote(finals, native):
    counts, exact = Counter(), {}
    for final in finals:
        if key := answer_key(final):
            counts[key] += 1
            exact.setdefault(key, final)
    best = counts.most_common(2)
    if len(best) == 1 or len(best) == 2 and best[0][1] != best[1][1]:
        return exact[best[0][0]]
    return native


def load(stage, ids):
    by_id = defaultdict(dict)
    for row in records(stage.glob("rank-*.jsonl")):
        key, arm = row["id"], row["arm"]
        if key not in ids or arm not in ARMS or arm in by_id[key]:
            raise ValueError(f"Unexpected or repeated view receipt {key}/{arm}")
        if row["seed"] != SEEDS[arm] or row["cap"] != CAP or not 0 < row["tokens"]<=CAP or not 0 < row["visual_tokens"]<=row["prompt_tokens"]:
            raise ValueError(f"Invalid sampling/visual record {key}/{arm}")
        by_id[key][arm] = row
    if set(by_id) != ids or any(set(r) != set(ARMS) for r in by_id.values()):
        raise ValueError("Missing generation view rows")
    for k, r in by_id.items():
        if len({x["visual_tokens"] for x in r.values()}) != 1:
            raise ValueError(f"Visual token budgets differ on {k}")
        if r["global_1"]["boxes"] != r["global_2"]["boxes"] or r["global_1"]["boxes"][0] != r["global_1"]["boxes"][1]:
            raise ValueError(f"Unexpected full view controls on {k}")
    return by_id


def load_source_notes():
    evidence = {}
    root = Path("outputs/thinking_math_failure_audit/v1/shared/source_metadata")
    for r in records(root.glob("part-*.jsonl")):
        key = r["metadata_key"]
        if key.startswith("mv:") and key.endswith("::evidence"):
            evidence[key.split(":")[1]] = r["source_metadata"]["prompt"].split("\n\n", 1)[0]
    return evidence


def samples(run, rows, docs, inputs, receipts):
    notes = load_source_notes()
    groups = {
        "local_policy_win": lambda c: c["local_pool"] and not c["global_pool"],
        "local_policy_loss": lambda c: c["global_pool"] and not c["local_pool"],
        "local_new_coverage": lambda c: (c["local_x"] or c["local_y"]) and not (c["prior_any"] or c["global_1"] or c["global_2"]),
        "all_views_and_prior_wrong": lambda c: not any(c[a] for a in ARMS) and not c["prior_any"],
    }
    selected = {}
    for group,predicate in groups.items():
        valid = [r for r in rows if r["id"] in notes and predicate(r["correct"])]
        first = sorted(valid,key=lambda r: sha256(f"unmarked-views-v1|{group}|{r['id']}".encode()).digest())[:5]
        selected[group] = [{
            **r, "evidence": notes[r["id"]], "question": docs[r["id"]]["question"], "gold": docs[r["id"]]["answer"],
            "views": {a:{"boxes":q["boxes"],"excerpt":q["raw"][-5000:]} for a,q in receipts[r["id"]].items()},
            "image": inputs[r["id"]]["images"][0],
        } for r in first]
    (run/"output_analysis/case_sample.json").write_text(json.dumps(selected,indent=2,ensure_ascii=False)+"\n")


def main(run,phase):
    docs = read_test()
    inputs = {x["id"]: x for x in json.loads((run/"inputs.json").read_text())}
    sources = json.loads((run/"prior_pool.json").read_text())
    original = json.loads((run/"native.json").read_text())
    ids = set(docs) if phase=="full" else set(json.loads((run/"smoke_ids.json").read_text()))
    if set(docs) != set(inputs) or set(docs) != set(sources) or set(docs) != set(original):
        raise ValueError("Frozen pool does not match dataset")
    stage = run/phase
    receipts = load(stage, ids)
    keys = sorted(ids,key=int)

    def work():
        for k in keys:
            preceding = sources[k]
            prior = [preceding[a] for a in SOURCE_ORDER if a in preceding]
            current = {a:final_segment(receipts[k][a]["raw"]) for a in ARMS}
            native = preceding["native"]
            yield docs[k], {"native":native, "prior_pool":vote(prior,native), **current,
                            "global_pool":vote([*prior,current["global_1"],current["global_2"]],native),
                            "local_pool":vote([*prior,current["local_x"],current["local_y"]],native),
                            **{f"prior_{i}": f for i,f in enumerate(prior)}}

    rows = []
    with ProcessPoolExecutor(max_workers=8) as process:
        for k, marks in zip(keys,process.map(grade,work(),chunksize=24),strict=True):
            if marks["native"] != original[k]["correct"]:
                raise ValueError(f"Stored baseline differs at {k}")
            mark = {a:marks[a] for a in ("native","prior_pool","global_pool","local_pool",*ARMS)}
            mark["prior_any"] = any(j for a,j in marks.items() if a.startswith("prior_") and a != "prior_pool")
            rows.append({"id":k,"subject":docs[k]["subject"],"correct":mark})
    if phase=="smoke":
        if not any(r["local_x"]["boxes"] != r["local_y"]["boxes"] for r in receipts.values()):
            raise ValueError("No active pair of distinct unmarked crop views")
        (stage/"validated.json").write_text(json.dumps({"items":len(rows),"arms":list(ARMS)})+"\n")
        print(f"Validated equal visual tokens and seed pairs on all {len(rows)} technical items",flush=True)
        return
    total = {a:sum(r["correct"][a] for r in rows) for a in rows[0]["correct"]}
    if len(rows)!=3040 or total["native"]!=1887 or total["prior_pool"]!=1957 or total["prior_any"]!=2458:
        raise ValueError(f"Historical pool did not reproduce: {total}")
    family=family_index()
    metrics={
        "n":len(rows), "correct":total, "accuracy_pct":{a:100*v/len(rows) for a,v in total.items()},
        "local_vs_global":paired(rows,"local_pool","global_pool",family),
        "local_vs_prior":paired(rows,"local_pool","prior_pool",family),
        "local_vs_native":paired(rows,"local_pool","native",family),
        "seed_271_local_vs_global":paired(rows,"local_x","global_1",family),
        "seed_389_local_vs_global":paired(rows,"local_y","global_2",family),
        "new_coverage":dict(Counter(("both" if (r["correct"]["local_x"] or r["correct"]["local_y"]) and (r["correct"]["global_1"] or r["correct"]["global_2"]) else
                                      "local_only" if (r["correct"]["local_x"] or r["correct"]["local_y"]) else
                                      "global_only" if (r["correct"]["global_1"] or r["correct"]["global_2"]) else "none")
                                     for r in rows if not r["correct"]["prior_any"])),
        "generated_tokens":{a:sum(r[a]["tokens"] for r in receipts.values()) for a in ARMS},
        "visual_tokens":{a:sum(r[a]["visual_tokens"] for r in receipts.values()) for a in ARMS},
        "missing_final":{a:sum(not final_segment(r[a]["raw"]) for r in receipts.values()) for a in ARMS},
    }
    (stage/"scores.json").write_text(json.dumps(metrics,indent=2)+"\n")
    (stage/"scored.json").write_text(json.dumps(rows,ensure_ascii=False)+"\n")
    samples(run,rows,docs,inputs,receipts)
    print(json.dumps(metrics,indent=2),flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("phase",choices=("smoke","full"))
    a=p.parse_args()
    main(a.run,a.phase)
