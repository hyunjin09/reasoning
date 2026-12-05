"""Re-score terminal answers and their inherited policies on all 3,040 items."""

import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from data import read_test
from paired import family_index
from pool import records
from prepare import ARMS
from relation_score import grade,paired
from view_score import load_source_notes,vote


def boxed(letter):
    return f"\\boxed{{{letter}}}" if letter else ""


def load(run,phase,ids):
    raw = {}
    for line in records((run/phase).glob("rank-*.jsonl")):
        key,arms = line["id"],line["arms"]
        if key not in ids or key in raw or set(arms)!=set(ARMS):
            raise ValueError(f"Unexpected readout {key}")
        if any(x["tokens"]!=1 or x["letter"] not in tuple("ABCDE") for x in arms.values()):
            raise ValueError(f"Invalid readout for {key}")
        if not 0 < arms["visible"]["visual_tokens"] == arms["hidden"]["visual_tokens"]:
            raise ValueError(f"Unpaired image budget for {key}")
        raw[key] = arms
    if set(raw)!=ids:
        raise ValueError("Incomplete terminal attempts")
    return raw


def main(run,phase):
    docs=read_test()
    native=json.loads((run/"native.json").read_text())
    prior=json.loads((run/"prior_pool.json").read_text())
    traces=json.loads((run/"traces.json").read_text())
    ids=set(json.loads((run/("smoke_ids.json" if phase=="smoke" else "eligible.json")).read_text()))
    if set(native)!=set(prior) or set(prior)!=set(docs) or not set(traces)<=set(docs):
        raise ValueError("Mismatched full test inputs")
    raw=load(run,phase,ids)
    keys=sorted(ids if phase=="smoke" else docs,key=int)

    def work():
        for key in keys:
            history=prior[key]
            baseline=history[0]
            reference=vote(history,baseline)
            final={"native":baseline,"reference":reference}
            previous=traces.get(key,{})
            for arm in ARMS:
                spec=previous.get(arm,{})
                existing=spec.get("mapped","")
                extra=boxed(raw[key][arm]["letter"]) if key in raw else ""
                completed=existing or extra
                final[f"strict_{arm}"]=existing or reference
                final[f"strict_{arm}_pool"]=vote([*history,existing],baseline)
                final[f"{arm}_readout"]=completed or reference
                final[f"{arm}_pool"]=vote([*history,completed],baseline)
                final[f"{arm}_new_only"]=extra if extra and not existing else ""
            seen=previous.get("visible",{})
            final["visible_literal_only"]=seen.get("mapped") or boxed(seen.get("letter")) or reference
            yield docs[key],final

    rows=[]
    with ProcessPoolExecutor(max_workers=8) as pool:
        for key,correct in zip(keys,pool.map(grade,work(),chunksize=24),strict=True):
            if correct["native"]!=native[key]["correct"]:
                raise ValueError(f"Baseline differs at {key}")
            rows.append({"id":key,"routed":key in ids,"correct":correct})
    stage=run/phase
    if phase=="smoke":
        (stage/"validated.json").write_text(json.dumps({"items":len(keys),"receipts":len(raw),"arms":list(ARMS)})+"\n")
        print("Validated matched image tokens, all option tokens, and pinned LMMS-Eval on smoke.",flush=True)
        return
    correct={k:sum(r["correct"][k] for r in rows) for k in rows[0]["correct"]}
    fields=("native","reference","strict_visible","strict_hidden","strict_visible_pool","strict_hidden_pool")
    if tuple(correct[k] for k in fields)!=(1887,1991,1994,1994,1996,1991):
        raise ValueError(f"Previous scores changed {correct}")
    family=family_index()
    metrics={
        "n":len(rows),"routed_n":len(ids),"correct":correct,
        "accuracy_pct":{k:100*x/len(rows) for k,x in correct.items() if not k.endswith("new_only")},
        "hidden_readout_vs_visible_readout":paired(rows,"hidden_readout","visible_readout",family),
        "hidden_readout_vs_strict_hidden":paired(rows,"hidden_readout","strict_hidden",family),
        "visible_readout_vs_strict_visible":paired(rows,"visible_readout","strict_visible",family),
        "hidden_pool_vs_best_archive":paired(rows,"hidden_pool","strict_visible_pool",family),
        "visible_pool_vs_best_archive":paired(rows,"visible_pool","strict_visible_pool",family),
        "actually_used_readouts":{a:sum(not traces[k][a]["mapped"] for k in ids) for a in ARMS},
        "prompt_tokens":{a:sum(v[a]["prompt_tokens"] for v in raw.values()) for a in ARMS},
        "one_token_completions":2*len(raw),
    }
    (stage/"scores.json").write_text(json.dumps(metrics,indent=2)+"\n")
    (stage/"scored.json").write_text(json.dumps(rows)+"\n")
    notes=load_source_notes()
    inputs={r["id"]:r for r in json.loads((run/"inputs.json").read_text())}
    sample={}
    for name,pred in {
        "new_hidden_rescue":lambda c:c["hidden_readout"] and not c["strict_hidden"],
        "new_hidden_loss":lambda c:c["strict_hidden"] and not c["hidden_readout"],
        "still_both_wrong":lambda c:not(c["visible_readout"] or c["hidden_readout"]),
    }.items():
        ks=sorted((r["id"] for r in rows if r["id"] in ids and pred(r["correct"])),key=lambda key:sha256(f"late-choice-audit-v1|{name}|{key}".encode()).digest())[:6]
        sample[name]=[{"id":k,"image":inputs[k]["images"][0],"question":docs[k]["question"],"gold":docs[k]["answer"],
                       "evidence":notes.get(k),"options":docs[k]["options"],"history":traces[k],"readout":raw[k]} for k in ks]
    (run/"output_analysis/case_sample.json").write_text(json.dumps(sample,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(metrics,indent=2),flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("phase",choices=("smoke","full"))
    a=parser.parse_args()
    main(a.run,a.phase)
