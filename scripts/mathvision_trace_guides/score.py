"""Grade every test item and estimate paired source-family uncertainty."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from candidates import answer_key, final_segment
from data import read_test
from paired import family_index
from pool import records
from relation_score import grade, paired
from view_score import vote


def evaluate(run,phase):
    docs=read_test()
    ids=set(docs) if phase=="full" else set(json.loads((run/"smoke_ids.json").read_text()))
    pool=json.loads((run/"prior_pool.json").read_text())
    native=json.loads((run/"native.json").read_text())
    features=json.loads((run/"features.json").read_text())
    assert len(docs)==3040 and set(docs)==set(pool)==set(native)==set(features)
    rows=defaultdict(dict)
    for r in records((run/phase).glob("rank-*.jsonl")):
        k,a=r["id"],r["arm"]
        if k not in ids or a in rows[k] or a not in ("trace","plain"):
            raise ValueError((k,a))
        assert r["seed"]==839 and r["cap"]==40448 and 0<r["tokens"]<=r["cap"] and r["visual_tokens"]>0
        rows[k][a]=r
    assert set(rows)==ids
    for k,pair in rows.items():
        changed=any(features[k].values())
        assert set(pair)==({"plain","trace"} if changed else {"plain"})
        if changed:
            assert all(pair["plain"][f]==pair["trace"][f] for f in ("prompt_tokens","visual_tokens"))
        else:
            pair["trace"]=pair["plain"]

    keys=sorted(ids,key=int)
    def work():
        for k in keys:
            previous=pool[k]
            first=previous[0]
            new={a:final_segment(r["raw"]) for a,r in rows[k].items()}
            fields={"native":first,"previous":vote(previous,first),**new}
            fields.update({a+"_pool":vote([*previous,c],first) for a,c in new.items()})
            yield docs[k],fields

    scored=[]
    with ProcessPoolExecutor(max_workers=8) as workers:
        for k,marks in zip(keys,workers.map(grade,work(),chunksize=16),strict=True):
            assert marks["native"]==native[k]["correct"]
            kind=next((x for x,v in features[k].items() if v),"identity")
            scored.append({"id":k,"type":kind,"subject":docs[k]["subject"],"correct":marks})
    if phase=="smoke":
        assert {"segments","ruler"} <= {s["type"] for s in scored}
        (run/"smoke/validated.json").write_text(json.dumps({"n":len(scored),"physical":sum(1+(any(features[k].values())) for k in keys)}))
        return
    totals={a:sum(s["correct"][a] for s in scored) for a in scored[0]["correct"]}
    assert totals["previous"]==1996 and totals["native"]==1887
    family=family_index()
    contrasts=[("trace_pool","plain_pool"),("trace","plain"),("trace_pool","previous"),("trace_pool","native")]
    report={"n":len(keys),"correct":totals,"comparisons":{f"{a}-{b}":paired(scored,a,b,family) for a,b in contrasts},"by_type":{}}
    for kind in sorted({s["type"] for s in scored}):
        subset=[s for s in scored if s["type"]==kind]
        report["by_type"][kind]={"n":len(subset),**{a:sum(s["correct"][a] for s in subset) for a in totals}}
    report["physical_calls"]=sum(1+bool(any(features[k].values())) for k in keys)
    report["logical_output_tokens"]={a:sum(rows[k][a]["tokens"] for k in keys) for a in ("plain","trace")}
    report["missing_final"]={a:sum(not final_segment(rows[k][a]["raw"]) for k in keys) for a in ("plain","trace")}
    (run/"full/scored.json").write_text(json.dumps(scored))
    (run/"full/scores.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("phase",choices=["smoke","full"])
    a=p.parse_args()
    evaluate(a.run,a.phase)
