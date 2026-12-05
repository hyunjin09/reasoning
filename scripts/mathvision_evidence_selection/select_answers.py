"""Read the original image independently and conservatively select a saved answer."""
import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path

from base_worker import Worker

READ_SCHEMA = {
    "type":"object",
    "properties":{"fact1":{"type":"string"}, "fact2":{"type":"string"}, "unclear":{"type":"string"}},
    "required":["fact1","fact2","unclear"], "additionalProperties":False,
}
READ = """
Ignore the answer formatting above for this observation task.
Read the original image independently before seeing any candidate answers.
Record up to two task-critical observations in JSON fields fact1 and fact2.
For each, identify the entities and a physical reference in the visible diagram.
Favor an explicit incidence, position, printed value, or connection over a broad description.
Use an empty string when appropriate. Use unclear to record a fact the figure does not settle.
Do not compute or give the final answer. Keep each observation to one concise sentence.
"""


def judge_schema(labels):
    return {
        "type":"object",
        "properties":{
            "choice":{"type":"string","enum":[*labels,"NONE"]},
            "refuted":{"type":"string","enum":[*labels,"NONE"]},
            "basis":{"type":"string","enum":["visual","math","none"]},
            "witness":{"type":"string"},
        },
        "required":["choice","refuted","basis","witness"],"additionalProperties":False,
    }


def parse(raw, fields):
    try:
        row = json.loads(raw)
    except ValueError:
        return {}
    return row if isinstance(row,dict) and set(row)==set(fields) else {}


def compact(final):
    return final if len(final)<=1450 else final[:400]+"\n…\n"+final[-1050:]


def candidate_label(index):
    return f"candidate_{index+1}"


def prompt_candidates(order, evidence):
    entries = []
    for idx,c in enumerate(order):
        tag=candidate_label(idx)
        entries.append(f"Candidate {tag}\nFinal value: {c['answer']}\nReasoning: {compact(c['final'])}")
    facts = json.dumps(evidence, ensure_ascii=False)
    return f"""
Ignore the answer formatting above for this verification task.
Verify the candidate solutions using the original problem, the original pixels,
and the independent observations below. The observations may be imperfect, so check
their claims against the image. Order carries no information.

Independent observations: {facts}
Candidate solutions:
{chr(10).join(entries)}

Return JSON with candidate identifiers (candidate_1, candidate_2, and so on).
The identifiers are distinct from the problem's original answer letters.
choice is one defensible candidate, or NONE when uncertain.
refuted is one different candidate with a demonstrably false final answer,
or NONE if you have no decisive reason. Never choose and refute the same candidate.
basis is visual for a named diagram relation, math for explicit deduction,
or none. witness is a short sentence with at most eighteen words identifying
the contradiction. Do not generate a new answer.
"""


def read_judgment(raw, order):
    labels={candidate_label(i):c["id"] for i,c in enumerate(order)}
    j=parse(raw,("choice","refuted","basis","witness"))
    if (
        not j or (j["choice"]!="NONE" and j["choice"] not in labels)
        or not isinstance(j["witness"],str) or (j["refuted"]!="NONE" and j["refuted"] not in labels)
        or j["basis"] not in ("visual","math","none")
    ):
        return {}
    j["choice"]=labels.get(j["choice"])
    j["refuted"]=labels.get(j["refuted"])
    if j["choice"] is not None and j["choice"] == j["refuted"]:
        return {}
    return j


def decide(base, candidates, votes, evidence):
    if len(votes)!=2 or not all(votes):
        return base["id"],"invalid_judgment"
    first, second=votes
    chosen=first["choice"]
    if chosen is None or chosen!=second["choice"]:
        return base["id"],"no_agreement"
    if chosen==base["id"]:
        return base["id"],"baseline_supported"
    for vote in votes:
        if vote["basis"]=="none" or not vote["witness"].strip():
            return base["id"],"no_witness"
        if vote["basis"]=="visual" and not any(evidence.get(k,"").strip() for k in ("fact1","fact2")):
            return base["id"],"no_independent_visual_fact"
        if base["answer"] and base["id"] != vote["refuted"]:
            return base["id"],"baseline_not_refuted"
    if chosen not in {c["id"] for c in candidates}:
        raise ValueError("Judge choice does not identify a candidate")
    return chosen,"switched"


async def verify(worker, entry):
    key=entry["id"]
    base=entry["baseline"]
    candidates=entry["candidates"]
    result={"id":key,"selected_id":base["id"],"decision":"no_distinct_candidate"}
    if all(c["id"]==base["id"] for c in candidates):
        return result
    image=await asyncio.to_thread(worker.prepare_image,entry)
    read=await worker.generate(image,READ,f"{key}:facts",640,auxiliary=True,schema=READ_SCHEMA)
    evidence=parse(read["raw"], READ_SCHEMA["required"])
    order=sorted(candidates,key=lambda c:sha256(f"42/{key}/{c['id']}".encode()).digest())
    labels=[candidate_label(i) for i in range(len(order))]
    result.update({"facts":evidence,"fact_raw":read["raw"],"order":[c["id"] for c in order]})
    both=(order, list(reversed(order)))
    raw=await asyncio.gather(*[
        worker.generate(image,prompt_candidates(o,evidence),f"{key}:judge:{i}",1024,
                        auxiliary=True,schema=judge_schema(labels))
        for i,o in enumerate(both)
    ])
    votes=[read_judgment(r["raw"],o) for r,o in zip(raw,both)]
    chosen,reason=decide(base,candidates,votes,evidence)
    return {**result,"selected_id":chosen,"decision":reason,"votes":votes,"judge_raw":[r["raw"] for r in raw],
            "generated_tokens":read["tokens"]+sum(r["tokens"] for r in raw)}


async def main():
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("--smoke",action="store_true")
    args=p.parse_args()
    rank=int(os.environ["SLURM_PROCID"])
    size=int(os.environ["SLURM_NTASKS"])
    with (args.run/"candidates.jsonl").open() as f:
        entries=[json.loads(line) for line in f]
    local=entries[rank::size]
    if args.smoke:
        eligible=[i for i in local if any(c["id"]!="0" for c in i["candidates"])]
        safe=[i for i in local if all(c["id"]=="0" for c in i["candidates"])]
        local=eligible[:3]+safe[:1]
    out=args.run/("smoke" if args.smoke else "full")
    path=out/f"rank-{rank}.jsonl"
    if path.exists():
        with path.open() as f:
            saved={json.loads(line)["id"] for line in f}
        local=[i for i in local if i["id"] not in saved]
    worker=Worker(out, rank, 40, "evidence_selection")
    queue=asyncio.Queue()
    for entry in local:
        queue.put_nowait(entry)

    async def consume():
        while not queue.empty():
            result=await verify(worker,queue.get_nowait())
            with path.open("a") as f:
                f.write(json.dumps(result,ensure_ascii=False)+"\n")

    try:
        async with asyncio.TaskGroup() as group:
            for _ in range(min(20,queue.qsize())):
                group.create_task(consume())
    finally:
        worker.engine.shutdown()


if __name__=="__main__":
    asyncio.run(main())
