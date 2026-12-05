"""Freeze prior traces and select a gold-free route for terminal choice readout."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from candidates import answer_key, final_segment
from pool import records
from values import map_answer


ARMS = ("visible", "hidden")


def excerpt(raw):
    think, end, final = raw.partition("</think>")
    if len(think) > 3700:
        think = think[:1550] + "\n[... omitted deliberation ...]\n" + think[-2150:]
    return think.strip() + ("\nPrevious numeric conclusion:\n" + final.strip()[-1300:] if end else "")


def prepare(run, source):
    cases = json.loads((source/"declared_choices.json").read_text())
    results = {key:{} for key in cases}
    for row in records((source/"full").glob("rank-*.jsonl")):
        key,arm = row["id"],row["arm"]
        if arm not in ARMS or arm in results[key]:
            raise ValueError(f"Unexpected or duplicate solved case {key}/{arm}")
        mapped,status = map_answer(row["raw"],cases[key])
        direct = answer_key(final_segment(row["raw"]))
        results[key][arm] = {"mapped":mapped,"status":status,"letter":direct if direct in tuple("ABCDE") else None,
                             "trace":excerpt(row["raw"])}
    if len(results)!=542 or any(set(v)!=set(ARMS) for v in results.values()):
        raise ValueError("Incomplete saved parent traces")
    selected = [k for k,v in results.items() if any(not v[a]["mapped"] for a in ARMS)]
    if len(selected)!=240:
        raise ValueError(f"Frozen gate changed, got {len(selected)} items")
    (run/"traces.json").write_text(json.dumps(results,ensure_ascii=False)+"\n")
    (run/"eligible.json").write_text(json.dumps(selected)+"\n")
    smoke = sorted(selected,key=lambda k:sha256(f"late-choice-smoke-v1|{k}".encode()).digest())[:16]
    (run/"smoke_ids.json").write_text(json.dumps(smoke)+"\n")
    print(f"Freeze {len(results)} trace pairs, with {len(selected)} late-readout pairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("source",type=Path)
    a = parser.parse_args()
    prepare(a.run,a.source)
