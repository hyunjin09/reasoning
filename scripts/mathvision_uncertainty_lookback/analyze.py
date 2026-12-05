"""Grade with the pinned lmms-eval scorer and preserve paired transition evidence."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path
from statistics import median

import numpy as np
from lmms_eval.tasks.mathvision.utils import mathvision_process_results, mathvision_aggregate_results_eval

from data import read_test

ARMS = ("baseline", "lookback")
METRIC = "mathvision_standard_eval"


def score(payload):
    doc, pair = payload
    marks = []
    for r in pair:
        raw = r["raw"]
        final = raw.rsplit("</think>", 1)[1].strip() if "</think>" in raw else ""
        mark = mathvision_process_results(doc, [final])[METRIC]
        marks.append((mark, bool(final)))
    return marks


def family_index():
    families = {}
    for path in Path("outputs/thinking_math_failure_audit/v1/shared/all_thinking_records").glob("part-*.csv"):
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                if row["dataset"] == "MATH-Vision" and row["condition"] == "image" and row["replicate"] == "0":
                    families[row["item_id"]] = row["family_id"]
    return families


def summarize(pairs, scored, families):
    amounts = defaultdict(list)
    transitions = Counter()
    by_pause = defaultdict(Counter)
    groups = defaultdict(list)
    for pair, marks in zip(pairs, scored):
        base, revised = pair
        key = base["id"]
        before, after = (int(m[0]["scores"][0]) for m in marks)
        n = len(revised["events"])
        label = ("rescue" if after else "regression") if before != after else "same_correct" if before else "same_wrong"
        transitions[n, label]+=1
        if n:
            by_pause[revised["events"][0]["pause"].casefold()][label]+=1
        groups[families[key]].append(after-before)
        for arm, raw, (mark, committed) in zip(ARMS, pair, marks):
            amounts[arm].append((mark, raw["tokens"], committed, raw["finish_reason"], raw["new_tokens"]))
    cluster = np.asarray([(sum(x),len(x)) for x in groups.values()])
    rng=np.random.default_rng(42)
    sample=rng.integers(len(cluster),size=(4000,len(cluster)),dtype=np.int32)
    sums=cluster[sample].sum(axis=1)
    interval=np.percentile(100*sums[:,0]/sums[:,1],[2.5,97.5]).tolist()
    result = {
        arm: {
            "accuracy_pct":mathvision_aggregate_results_eval([r[0] for r in rows]),
            "n":len(rows),
            "correct":sum(r[0]["scores"][0] for r in rows),
            "no_final":sum(not r[2] for r in rows),
            "cap_hits":sum(r[3]=="length" for r in rows),
            "tokens":sum(r[1] for r in rows),
            "median_tokens":median(r[1] for r in rows),
            "physically_generated_tokens":sum(r[4] for r in rows),
        } for arm,rows in amounts.items()
    }
    result["difference_pp"]=100*(result["lookback"]["correct"]-result["baseline"]["correct"])/len(pairs)
    result["family_ci95_pp"]=interval
    result["families"]=len(cluster)
    result["triggered"]=sum(n for (events,_),n in transitions.items() if events)
    result["transitions"]=[[k,l,v] for (k,l),v in sorted(transitions.items())]
    result["first_pause"]=dict(sorted(by_pause.items()))
    return result


def main(run, smoke, workers):
    stage=run/("smoke" if smoke else "full")
    pairs=[]
    seen=set()
    for p in sorted(stage.glob("rank-*.jsonl")):
        with p.open() as f:
            for line in f:
                pair=json.loads(line)
                base,revised=pair
                key=base["id"]
                if base["arm"]!="baseline" or revised["arm"]!="lookback" or key!=revised["id"] or key in seen:
                    raise ValueError(f"Broken pairing at {key}")
                seen.add(key)
                events=revised["events"]
                if not events:
                    if base["ids"]!=revised["ids"] or base["raw"]!=revised["raw"]:
                        raise ValueError(f"Unexpected divergence in no-trigger case {key}")
                elif base["ids"][:events[0]["at"]]!=revised["ids"][:events[0]["at"]]:
                    raise ValueError(f"Pretrigger token mismatch {key}")
                pairs.append(pair)
    gold=read_test()
    expected=set(gold)
    if smoke:
        expected={r["id"] for r in json.loads((run/"inputs.json").read_text())[:32]}
    if seen!=expected:
        raise ValueError(f"Missing or unexpected IDs in {stage}: {len(seen)} != {len(expected)}")
    if smoke and not any(p[1]["events"] for p in pairs):
        raise ValueError("Smoke never injected lookback")
    pairs.sort(key=lambda p:int(p[0]["id"]))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        graded=list(pool.map(score, ((gold[p[0]["id"]],p) for p in pairs),chunksize=24))
    families=family_index()
    summary=summarize(pairs,graded,families)
    (stage/"scores.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    output=[]
    for pair,marks in zip(pairs,graded):
        base,revised=pair
        doc=gold[base["id"]]
        output.append({"id":base["id"],"subject":doc["subject"],"gold":doc["answer"],
            "baseline_correct":marks[0][0]["scores"][0],"lookback_correct":marks[1][0]["scores"][0],
            "baseline_final":marks[0][0]["response"][0],"lookback_final":marks[1][0]["response"][0],
            "events":revised["events"],"baseline_tokens":base["tokens"],"lookback_tokens":revised["tokens"]})
    (stage/"scored.json").write_text(json.dumps(output,ensure_ascii=False))
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--workers",type=int,default=8)
    a=p.parse_args()
    main(a.run,a.smoke,a.workers)
