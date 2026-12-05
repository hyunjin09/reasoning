"""Identify distinct completed answers without reading evaluation labels."""
import argparse
import json
from pathlib import Path
import re


def final_segment(raw):
    return raw.rsplit("</think>", 1)[1].strip() if "</think>" in raw else ""


def answer_key(final):
    start = final.rfind(r"\boxed{")
    if start >= 0:
        start += len(r"\boxed{")
        depth = 1
        for end in range(start, len(final)):
            depth += (final[end] == "{") - (final[end] == "}")
            if depth == 0:
                value = final[start:end]
                break
        else:
            return None
    else:
        # Keep explicit short standalone or marked finals. Never infer an answer from a derivation.
        last = final.splitlines()[-1].strip() if final.strip() else ""
        match = re.fullmatch(r"(?:final answer\s*:\s*)?([A-E]|-?\d+(?:\.\d+)?)\s*[.]?", last, re.I)
        if not match:
            return None
        value = match.group(1)
    canon = "".join(value.split()).strip("$").replace("−", "-").replace(r"\dfrac",r"\frac").replace(r"\tfrac",r"\frac")
    return canon.upper() if re.fullmatch(r"[a-eA-E]", canon) else canon or None


def candidate(final, source, index):
    key = answer_key(final)
    return {"answer":key,"final":final,"source":source,"id":str(index)}


def make(input_root, premise, ugl):
    items = {r["id"]:r for r in json.loads((premise/"inputs.json").read_text())}
    proposals = {key:{} for key in items}
    for path in sorted((premise/"full").glob("baseline-*.jsonl")):
        with path.open() as handle:
            for line in handle:
                row = json.loads(line)
                proposals[row["id"]]["native"] = final_segment(row["raw"])
    for path in sorted((premise/"full").glob("methods-*.jsonl")):
        with path.open() as handle:
            for line in handle:
                row = json.loads(line)
                if row.get("source") == "new":
                    proposals[row["id"]][row["arm"]] = final_segment(row["raw"])
    for path in sorted((ugl/"full").glob("rank-*.jsonl")):
        with path.open() as handle:
            for line in handle:
                greedy, revised = json.loads(line)
                proposals[greedy["id"]]["paper_greedy"] = final_segment(greedy["raw"])
                if revised["events"]:
                    proposals[revised["id"]]["paper_lookback"] = final_segment(revised["raw"])
    order = ("native","lookback","single","compare","paper_greedy","paper_lookback")
    out=[]
    for key,item in items.items():
        by_source=proposals[key]
        if not {"native","paper_greedy"} <= set(by_source):
            raise ValueError(f"Required generation missing for item {key}")
        grouped={}
        base=candidate(by_source["native"],"native",0)
        native_group=base["answer"]
        if native_group:
            grouped[native_group]={**base,"support":1,"sources":["native"]}
        for source in order[1:]:
            if source not in by_source:
                continue
            alt=candidate(by_source[source],source,len(grouped)+1)
            value=alt["answer"]
            if not value:
                continue
            if value in grouped:
                grouped[value]["support"]+=1
                grouped[value]["sources"].append(source)
            else:
                grouped[value]={**alt,"support":1,"sources":[source]}
        groups=list(grouped.values())
        if len({c["id"] for c in groups})!=len(groups):
            raise ValueError(f"Candidate identities collide for {key}")
        out.append({**item,"baseline":base,"candidates":groups})
    (input_root/"candidates.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in out))
    print(f"Prepared {len(out)} full-test items. {sum(any(c['id']!='0' for c in i['candidates']) for i in out)} have a distinct candidate.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("premise",type=Path)
    p.add_argument("ugl",type=Path)
    a=p.parse_args()
    make(a.out,a.premise,a.ugl)
