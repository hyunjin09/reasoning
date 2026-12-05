"""Evaluate delayed numerical option exposure on the full benchmark."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from candidates import answer_key, final_segment
from data import read_test
from generate import ARMS, CAP, SEED
from paired import family_index
from pool import records
from relation_score import grade, paired
from view_score import load_source_notes, vote
from values import map_answer


def prepare(run, parent):
    source = json.loads((parent / "prior_pool.json").read_text())
    additions = {
        row["id"]:final_segment(row["raw"])
        for row in records((parent/"full").glob("rank-*.jsonl"))
        if row["arm"] == "flat"
    }
    routed_ocr = set(json.loads((parent/"ocr.json").read_text()))
    eligible = json.loads((run/"declared_choices.json").read_text())
    if len(source) != 3040 or set(additions) != routed_ocr or not set(eligible) <= set(source) or len(eligible) < 16:
        raise ValueError("Invalid archived or current scalar-choice inputs")
    pool = {k:([*v,additions[k]] if k in additions else v) for k,v in source.items()}
    (run/"prior_pool.json").write_text(json.dumps(pool, ensure_ascii=False) + "\n")
    smoke = sorted(eligible, key=lambda k:sha256(f"scalar-choices-smoke-v1|{k}".encode()).digest())[:16]
    (run/"smoke_ids.json").write_text(json.dumps(smoke) + "\n")

def load(run, phase, ids):
    receipts = defaultdict(dict)
    for row in records((run/phase).glob("rank-*.jsonl")):
        key, arm = row["id"], row["arm"]
        if key not in ids or arm not in ARMS or arm in receipts[key]:
            raise ValueError(f"Unexpected or duplicate pair {key}/{arm}")
        if row["seed"] != SEED or row["cap"] != CAP or not 0 < row["tokens"] <= CAP:
            raise ValueError(f"Invalid matched sampling {key}/{arm}")
        receipts[key][arm] = row
    if set(receipts) != ids or any(set(r) != set(ARMS) for r in receipts.values()):
        raise ValueError("Missing paired generation")
    for k, group in receipts.items():
        o, m = [group[a] for a in ARMS]
        if not 0 < o["visual_tokens"] == m["visual_tokens"] or not o["prompt_tokens"] > m["prompt_tokens"]:
            raise ValueError(f"Image budget or intervention invalid for {k}")
    return receipts


def score(run, phase):
    stage = run / phase
    docs = read_test()
    pool = json.loads((run / "prior_pool.json").read_text())
    native = json.loads((run / "native.json").read_text())
    cases = json.loads((run / "declared_choices.json").read_text())
    eligible = set(cases)
    if len(docs) != 3040 or set(pool) != set(docs) or set(native) != set(docs) or not eligible <= set(docs):
        raise ValueError("Input or generation pool does not cover all test items")
    ids = set(json.loads((run/"smoke_ids.json").read_text())) if phase == "smoke" else eligible
    raw = load(run, phase, ids)
    keys = sorted(ids if phase=="smoke" else docs, key=int)
    mapped = {k:{a:map_answer(x[a]["raw"],cases[k]) for a in ARMS} for k,x in raw.items()}

    def payloads():
        for key in keys:
            finals = pool[key]
            baseline = finals[0]
            reference = vote(finals, baseline)
            fields = {"native":baseline, "reference":reference, **{f"historical_{i}":a for i,a in enumerate(finals)}}
            for arm in ARMS:
                alternate = mapped[key][arm][0] if key in raw else ""
                fields[f"{arm}_candidate"] = alternate
                fields[f"{arm}_route"] = alternate if answer_key(alternate) else reference
                fields[f"{arm}_pool"] = vote([*finals,alternate],baseline) if key in raw else reference
            yield docs[key], fields

    result = []
    with ProcessPoolExecutor(max_workers=8) as cp:
        for key, marks in zip(keys,cp.map(grade,payloads(),chunksize=24),strict=True):
            if marks["native"] != native[key]["correct"]:
                raise ValueError(f"Different native scores for {key}")
            flags = {k:v for k,v in marks.items() if not k.startswith("historical_")}
            flags["historical_any"] = any(v for k,v in marks.items() if k.startswith("historical_"))
            result.append({"id":key,"subject":docs[key]["subject"],"routed":key in raw,"correct":flags,"mapping":{a:mapped[key][a][1] for a in ARMS} if key in raw else {}})
    if phase == "smoke":
        if any(not any(x[a][0] for x in mapped.values()) for a in ARMS):
            raise ValueError("Scalar conversion inactive in technical smoke")
        (stage/"validated.json").write_text(json.dumps({"items":len(keys),"arms":list(ARMS)})+"\n")
        print(f"Smoke on {len(keys)} paired items passed the full load and grade path.",flush=True)
        return
    totals = {k:sum(x["correct"][k] for x in result) for k in result[0]["correct"]}
    if tuple(totals[k] for k in ("native","reference","historical_any")) != (1887,1991,2541):
        raise ValueError(f"Saved conditions no longer reproduce. {totals}")
    family = family_index()
    applied = [r for r in result if r["routed"]]
    metrics = {
        "n":len(result),"routed_n":len(applied),"correct":totals,
        "accuracy_pct":{k:100*v/len(result) for k,v in totals.items() if not k.endswith("_candidate")},
        "hidden_route_vs_visible_route":paired(result,"hidden_route","visible_route",family),
        "hidden_route_vs_reference":paired(result,"hidden_route","reference",family),
        "hidden_pool_vs_visible_pool":paired(result,"hidden_pool","visible_pool",family),
        "hidden_pool_vs_reference":paired(result,"hidden_pool","reference",family),
        "routed_correct":{k:sum(r["correct"][k] for r in applied) for k in applied[0]["correct"]},
        "routed_candidate_pair":paired(applied,"hidden_candidate","visible_candidate",family),
        "eligible_existing_errors":sum(not r["correct"]["reference"] for r in applied),
        "allow_nearest_items":sum(v["nearest"] for v in cases.values()),
        "answer_mapping":{a:dict(Counter(m[a][1] for m in mapped.values())) for a in ARMS},
        "output_tokens":{arm:sum(x[arm]["tokens"] for x in raw.values()) for arm in ARMS},
        "prompt_tokens":{arm:sum(x[arm]["prompt_tokens"] for x in raw.values()) for arm in ARMS},
        "missing_final":{arm:sum(not answer_key(final_segment(x[arm]["raw"])) for x in raw.values()) for arm in ARMS},
    }
    (stage/"scores.json").write_text(json.dumps(metrics,indent=2)+"\n")
    (stage/"scored.json").write_text(json.dumps(result)+"\n")
    inputs={x["id"]:x for x in json.loads((run/"inputs.json").read_text())}
    notes=load_source_notes()
    groups={
        "gains":lambda c:c["hidden_route"] and not c["visible_route"],
        "losses":lambda c:c["visible_route"] and not c["hidden_route"],
        "both_wrong":lambda c:not (c["visible_route"] or c["hidden_route"]),
        "scalar_audit":lambda c:True,
    }
    sampled={}
    for name, pred in groups.items():
        allowed=[r["id"] for r in applied if pred(r["correct"])]
        chosen=sorted(allowed,key=lambda k:sha256(f"scalar-choices-audit-v1|{name}|{k}".encode()).digest())[:12 if name=="scalar_audit" else 5]
        sampled[name]=[{
            "id":k,"image":inputs[k]["images"][0],"choices":cases[k], "mapped":mapped[k],"question":docs[k]["question"],
            "gold":docs[k]["answer"],"evidence":notes.get(k),"traces":{a:raw[k][a]["raw"][-4500:] for a in ARMS},
        } for k in chosen]
    (run/"output_analysis/case_sample.json").write_text(json.dumps(sampled,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(metrics,indent=2),flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("phase",choices=("prepare","smoke","full"))
    parser.add_argument("--parent",type=Path)
    a=parser.parse_args()
    if a.phase == "prepare":
        prepare(a.run,a.parent)
    else:
        score(a.run,a.phase)
