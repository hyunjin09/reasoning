"""Solve routed items with flat or position-bound copies of the same OCR labels."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from infer import RelationWorker


ARMS = ("flat", "bound")
CAP = 40960
SEED = 743
CONCURRENCY = 8
PROMPT = "\n\nUse the original diagram's labels and problem constraints. Below are independently read OCR entries. Treat them as tentative observations and verify the meanings against the source before solving. Return the final answer in the original requested format."


def extra(record, arm):
    geometry = record["geometry"]
    diagram = "\n\nMeasured line geometry:\n" + geometry["description"] if geometry else ""
    basis = "\n\nOCR entries, alphabetically listed."
    mapping = " Positions (x,y) are image percentages from the upper left, with x rightward, y downward. Grid rows and columns start at 1. Tick indices start at 0." if arm == "bound" else ""
    return PROMPT + diagram + basis + mapping + "\n" + record[arm]


async def main(run, phase):
    rank, world = int(os.environ["SLURM_PROCID"]), int(os.environ["SLURM_NTASKS"])
    evidence = json.loads((run / "ocr.json").read_text())
    eligible = set(evidence) if phase=="full" else set(json.loads((run / "smoke_ids.json").read_text()))
    inputs = [x for x in json.loads((run / "inputs.json").read_text()) if x["id"] in eligible]
    file = run / phase / f"rank-{rank}.jsonl"
    saved = set()
    if file.exists():
        with file.open() as stream:
            for line in stream:
                row = json.loads(line)
                key = row["id"], row["arm"]
                if key in saved:
                    raise ValueError(f"Duplicate saved observation {key}")
                saved.add(key)
    queue = asyncio.Queue()
    for item in inputs[rank::world]:
        remaining = [arm for arm in ARMS if (item["id"],arm) not in saved]
        if remaining:
            queue.put_nowait((item,remaining))
    if not queue.qsize():
        return
    worker = RelationWorker(run/phase,rank,CONCURRENCY,phase)

    async def consume():
        while not queue.empty():
            item, remaining = queue.get_nowait()
            key = item["id"]
            picture = await asyncio.to_thread(worker.prepare_image,item)

            async def solve(arm):
                output = await worker.request(picture,extra(evidence[key],arm),f"ocr-bindings:{key}:{arm}",CAP,seed=SEED)
                row = {"id":key,"arm":arm,"seed":SEED,**output}
                with file.open("a") as stream:
                    stream.write(json.dumps(row,ensure_ascii=False) + "\n")

            await asyncio.gather(*(solve(arm) for arm in remaining))

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(),CONCURRENCY//len(ARMS)))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("phase",choices=("smoke","full"))
    a = parser.parse_args()
    asyncio.run(main(a.run,a.phase))
