"""Score the unchanged completed answer chosen by each policy."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np
from lmms_eval.tasks.mathvision.utils import mathvision_aggregate_results_eval, mathvision_process_results

from data import read_test
from paired import family_index

METRIC="mathvision_standard_eval"


def grade_job(payload):
    doc, entry, decision=payload
    base=entry["baseline"]
    options={c["id"]:c for c in entry["candidates"]}
    options[base["id"]]=base
    selected=options[decision["selected_id"]]
    support=Counter({c["id"]:c["support"] for c in entry["candidates"]})
    ranked=support.most_common()
    consensus=options[ranked[0][0]] if ranked and (len(ranked)==1 or ranked[0][1]>ranked[1][1]) else base
    variants={"baseline":base,"consensus":consensus,"verified_selection":selected}
    grades={arm:mathvision_process_results(doc,[c["final"]])[METRIC] for arm,c in variants.items()}
    return grades, {arm:c["id"] for arm,c in variants.items()}


def main(run, smoke):
    stage=run/("smoke" if smoke else "full")
    entries={}
    with (run/"candidates.jsonl").open() as handle:
        for line in handle:
            entry=json.loads(line)
            entries[entry["id"]]=entry
    responses={}
    for p in sorted(stage.glob("rank-*.jsonl")):
        with p.open() as handle:
            for line in handle:
                row=json.loads(line)
                key=row["id"]
                if key in responses:
                    raise ValueError(f"Duplicate item {key}")
                responses[key]=row
    gold=read_test()
    if smoke:
        if len(responses)!=32 or not any(all(r.get("votes",[])) and r.get("votes") for r in responses.values()):
            raise ValueError("Smoke did not exercise both judgements")
    elif set(responses)!=set(gold):
        raise ValueError(f"Missing test records: {len(responses)}")
    ids=sorted(responses,key=int)
    with ProcessPoolExecutor(max_workers=8) as pool:
        graded=list(pool.map(grade_job,((gold[k],entries[k],responses[k]) for k in ids),chunksize=24))
    families=family_index()
    results={}
    per_item=[]
    for key,(marks,ids_by_arm) in zip(ids,graded):
        row={arm:bool(mark["scores"][0]) for arm,mark in marks.items()}
        per_item.append({"id":key,"correct":row,"chosen":ids_by_arm,"decision":responses[key]["decision"]})
    for arm in ("baseline","consensus","verified_selection"):
        marks=[g[0][arm] for g in graded]
        base_change=[int(row["correct"][arm])-int(row["correct"]["baseline"]) for row in per_item]
        grouped=defaultdict(list)
        for key,d in zip(ids,base_change):
            grouped[families[key]].append(d)
        clusters=np.asarray([(sum(g),len(g)) for g in grouped.values()])
        rng=np.random.default_rng(42)
        resamples=clusters[rng.integers(len(clusters),size=(4000,len(clusters)),dtype=np.int32)].sum(axis=1)
        interval=np.percentile(100*resamples[:,0]/resamples[:,1],[2.5,97.5]).tolist()
        results[arm]={"n":len(marks),"correct":sum(m["scores"][0] for m in marks),
            "accuracy_pct":mathvision_aggregate_results_eval(marks),"diff_pp":100*sum(base_change)/len(marks),
            "ci95_pp":interval,"rescues":base_change.count(1),"regressions":base_change.count(-1),
            "was_switched":sum(r["chosen"][arm]!=r["chosen"]["baseline"] for r in per_item)}
    if not smoke and results["baseline"]["correct"]!=1887:
        raise ValueError("Native baseline does not replay")
    results["decisions"]=dict(Counter(r["decision"] for r in responses.values()))
    (stage/"scores.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    (stage/"scored.json").write_text(json.dumps(per_item,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(results,indent=2),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("--smoke",action="store_true")
    a=p.parse_args()
    main(a.run,a.smoke)
