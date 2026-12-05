"""Compare identical numeric answer prompts with early or delayed scalar options."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from infer import RelationWorker


ARMS = ("visible", "hidden")
CAP = 40960
SEED = 997
CONCURRENCY = 8


async def main(run, phase):
    rank, world = int(os.environ["SLURM_PROCID"]), int(os.environ["SLURM_NTASKS"])
    choices = json.loads((run/"declared_choices.json").read_text())
    all_ids = set(choices)
    ids = all_ids if phase == "full" else set(json.loads((run/"smoke_ids.json").read_text()))
    inputs = [x for x in json.loads((run/"inputs.json").read_text()) if x["id"] in ids]
    file = run/phase/f"rank-{rank}.jsonl"
    seen = set()
    if file.exists():
        for line in file.read_text().splitlines():
            row = json.loads(line)
            key = row["id"], row["arm"]
            if key in seen:
                raise ValueError(f"Duplicate saved output {key}")
            seen.add(key)
    queue = asyncio.Queue()
    for item in inputs[rank::world]:
        pending = [arm for arm in ARMS if (item["id"],arm) not in seen]
        if pending:
            queue.put_nowait((item,pending))
    if not queue.qsize():
        return
    worker = RelationWorker(run/phase,rank,CONCURRENCY,phase)

    async def consume():
        while not queue.empty():
            item, pending = queue.get_nowait()
            ident = item["id"]
            messages, images = await asyncio.to_thread(worker.prepare_image,item)

            async def solve(arm):
                content = [*messages[0]["content"][:-1],{"type":"text","text":choices[ident][arm]}]
                image_input = ([{"role":"user","content":content}],images)
                row = await worker.request(image_input,"",f"delayed-scalar-choices:{ident}:{arm}",CAP,seed=SEED)
                with file.open("a") as stream:
                    stream.write(json.dumps({"id":ident,"arm":arm,"seed":SEED,**row},ensure_ascii=False)+"\n")

            await asyncio.gather(*(solve(arm) for arm in pending))

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(),CONCURRENCY//len(ARMS)))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("phase",choices=("smoke","full"))
    args = parser.parse_args()
    asyncio.run(main(args.run,args.phase))
