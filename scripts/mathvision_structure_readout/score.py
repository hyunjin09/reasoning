"""Score the frozen generic and structured readout conditions on all items."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from candidates import answer_key, final_segment
from data import read_test
from paired import family_index
from pool import SOURCE_ORDER, records
from prompts import ARMS, READ_CAP, SOLVE_CAP, SOLVE_SEED
from relation_score import grade, paired
from view_score import load_source_notes, vote


def prepare(run, views):
    from view_score import load

    source = json.loads((views / "prior_pool.json").read_text())
    inputs = json.loads((run / "inputs.json").read_text())
    ids = {x["id"] for x in inputs}
    if len(ids) != 3040 or set(source) != ids:
        raise ValueError("Incomplete source inputs")
    added = load(views / "full", ids)
    pool = {}
    for item in inputs:
        key = item["id"]
        prior = source[key]
        pool[key] = [prior[arm] for arm in SOURCE_ORDER if arm in prior]
        pool[key].extend(final_segment(added[key][arm]["raw"]) for arm in ("local_x", "local_y"))
    (run / "prior_pool.json").write_text(json.dumps(pool, ensure_ascii=False) + "\n")
    smoke = sorted(ids, key=lambda k: sha256(f"structure-readout-smoke-v1|{k}".encode()).digest())[:24]
    (run / "smoke_ids.json").write_text(json.dumps(smoke) + "\n")


def load_receipts(run, phase, ids):
    items = defaultdict(dict)
    for row in records((run / phase).glob("rank-*.jsonl")):
        key, arm = row["id"], row["arm"]
        if key not in ids or arm not in ARMS or arm in items[key]:
            raise ValueError(f"Duplicate or unexpected receipt {key}/{arm}")
        if row["read_cap"] != READ_CAP or row["solve"]["cap"] != SOLVE_CAP or row["seed"] != SOLVE_SEED:
            raise ValueError(f"Allocation mismatch {key}/{arm}")
        if not 0 <= row["observed"]["tokens"] <= READ_CAP or not 0 < row["solve"]["tokens"] <= SOLVE_CAP:
            raise ValueError(f"Invalid token accounting {key}/{arm}")
        items[key][arm] = row
    if set(items) != ids or any(set(x) != set(ARMS) for x in items.values()):
        raise ValueError("Incomplete paired outputs")
    for key, group in items.items():
        sizes = {x["solve"]["visual_tokens"] for x in group.values()}
        if len(sizes) != 1 or min(sizes) <= 0:
            raise ValueError(f"Visual budgets differ {key}")
    return items


def export_samples(run, rows, docs, inputs, records_by_item):
    notes = load_source_notes()
    cases = {
        "structure_pool_gain": lambda r: r["structure_pool"] and not r["generic_pool"],
        "structure_pool_loss": lambda r: r["generic_pool"] and not r["structure_pool"],
        "structure_unique_new_candidate": lambda r: r["structure"] and not (r["generic"] or r["prior_any"]),
        "generic_unique_new_candidate": lambda r: r["generic"] and not (r["structure"] or r["prior_any"]),
        "neither_condition_has_correct_candidate": lambda r: not any(r[k] for k in ("generic", "structure", "prior_any")),
    }
    selected = {}
    for name, criterion in cases.items():
        keys = [r["id"] for r in rows if r["id"] in notes and criterion(r["correct"])]
        keys.sort(key=lambda key: sha256(f"structure-readout-audit-v1|{name}|{key}".encode()).digest())
        selected[name] = [{
            "id": k, "question": docs[k]["question"], "gold": docs[k]["answer"],
            "image": inputs[k]["images"][0], "evidence": notes[k],
            "observations": {a:x["observed"]["raw"] for a,x in records_by_item[k].items()},
            "solve_tail": {a:x["solve"]["raw"][-5200:] for a,x in records_by_item[k].items()},
        } for k in keys[:5]]
    (run / "output_analysis/case_sample.json").write_text(json.dumps(selected, indent=2, ensure_ascii=False) + "\n")


def score(run, phase):
    docs = read_test()
    inputs = {x["id"]: x for x in json.loads((run / "inputs.json").read_text())}
    prior = json.loads((run / "prior_pool.json").read_text())
    native = json.loads((run / "native.json").read_text())
    ids = set(docs) if phase == "full" else set(json.loads((run / "smoke_ids.json").read_text()))
    if set(inputs) != set(docs) or set(prior) != set(docs) or set(native) != set(docs):
        raise ValueError("Unpaired historical pool and MathVision split")
    observed = load_receipts(run, phase, ids)
    keys = sorted(ids, key=int)

    def payloads():
        for key in keys:
            source = prior[key]
            baseline = source[0]
            new = {arm:final_segment(observed[key][arm]["solve"]["raw"]) for arm in ARMS}
            yield docs[key], {"native":baseline, "prior_pool":vote(source, baseline), **new,
                             **{f"{arm}_pool":vote([*source, answer], baseline) for arm,answer in new.items()},
                             **{f"source_{i}":response for i,response in enumerate(source)}}

    rows = []
    with ProcessPoolExecutor(max_workers=8) as pool:
        for key, flags in zip(keys, pool.map(grade, payloads(), chunksize=24), strict=True):
            if flags["native"] != native[key]["correct"]:
                raise ValueError(f"Archived native grade differs at {key}")
            metrics = {k:v for k,v in flags.items() if not k.startswith("source_")}
            metrics["prior_any"] = any(v for k,v in flags.items() if k.startswith("source_"))
            rows.append({"id":key, "subject":docs[key]["subject"], "correct":metrics})
    stage = run / phase
    if phase == "smoke":
        variants = sum(a["generic"]["observed"]["raw"] != a["structure"]["observed"]["raw"] for a in observed.values())
        if not variants or any(not any(a[arm]["observed"]["raw"].strip() for a in observed.values()) for arm in ARMS):
            raise ValueError("Readout was inactive during smoke")
        (stage / "validated.json").write_text(json.dumps({"items":len(ids), "readouts_differ":variants}) + "\n")
        print(f"Paired technical gate passed on {len(ids)} items. Reader outputs differ on {variants}.", flush=True)
        return
    totals = {key:sum(r["correct"][key] for r in rows) for key in rows[0]["correct"]}
    if len(rows) != 3040 or tuple(totals[k] for k in ("native", "prior_pool", "prior_any")) != (1887, 1984, 2500):
        raise ValueError(f"Archived score mismatch {totals}")
    family = family_index()
    metrics = {
        "n":len(rows), "correct":totals, "accuracy_pct":{k:100*v/len(rows) for k,v in totals.items()},
        "structure_pool_vs_generic_pool":paired(rows, "structure_pool", "generic_pool", family),
        "structure_vs_generic":paired(rows, "structure", "generic", family),
        "structure_pool_vs_prior":paired(rows, "structure_pool", "prior_pool", family),
        "structure_pool_vs_native":paired(rows, "structure_pool", "native", family),
        "coverage_given_prior_absent":dict(Counter(f"generic={r['correct']['generic']},structure={r['correct']['structure']}" for r in rows if not r["correct"]["prior_any"])),
        "selectable_errors":{a:sum(not r["correct"][f"{a}_pool"] and (r["correct"][a] or r["correct"]["prior_any"]) for r in rows) for a in ARMS},
        "generation_meta":{},
    }
    for arm in ARMS:
        arm_rows = [o[arm] for o in observed.values()]
        metrics["generation_meta"][arm] = {
            "read_tokens":sum(r["observed"]["tokens"] for r in arm_rows),
            "read_length_end":sum(r["observed"]["finish_reason"] == "length" for r in arm_rows),
            "read_empty":sum(not r["observed"]["raw"].strip() for r in arm_rows),
            "solve_tokens":sum(r["solve"]["tokens"] for r in arm_rows),
            "solve_tokens_quantiles":np.percentile([r["solve"]["tokens"] for r in arm_rows], [10,50,90,99]).tolist(),
            "solve_unrecognized":sum(not answer_key(final_segment(r["solve"]["raw"])) for r in arm_rows),
        }
    (stage / "scores.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (stage / "scored.json").write_text(json.dumps(rows, ensure_ascii=False) + "\n")
    export_samples(run, rows, docs, inputs, observed)
    print(json.dumps(metrics, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", choices=("smoke", "full", "prepare"))
    parser.add_argument("--prior-views", type=Path)
    args = parser.parse_args()
    if args.phase == "prepare":
        prepare(args.run, args.prior_views)
    else:
        score(args.run, args.phase)
