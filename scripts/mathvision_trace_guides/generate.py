"""Fresh paired solves on the original and a size-matched tracing worksheet."""
import argparse
import asyncio
import json
import os
from pathlib import Path

from PIL import Image
from infer import RelationWorker

ARMS = ("plain","trace")
CAP = 40448
SEED = 839
CONCURRENCY = 24
PROMPT = """

The first image is the original. The second is a working copy. Decide which correspondence matters for the question. Trace a relevant stroke between its actual ends or align a mark with its row, column or tick, then read what is at that position on the original and use it in your calculation. If present, coloured guides follow selected straight portions of strokes. Colours can repeat, and a crossing or the end of a highlight need not be a junction. Blue margin numbers index visible grid cells starting at 1, or visible tick marks starting at 0. These are navigation aids; use the printed labels and colours of the original for their meaning. For questions that do not need a tracing step, solve normally. Follow the original answer format.
"""


async def main(run,phase):
    rank,world=int(os.environ["SLURM_PROCID"]),int(os.environ["SLURM_NTASKS"])
    features=json.loads((run/"features.json").read_text())
    inputs=json.loads((run/"inputs.json").read_text())
    if phase=="smoke":
        ids=set(json.loads((run/"smoke_ids.json").read_text()))
        inputs=[i for i in inputs if i["id"] in ids]
    output=run/phase/f"rank-{rank}.jsonl"
    seen=set()
    if output.exists():
        for line in output.open():
            record=json.loads(line)
            key=(record["id"],record["arm"])
            if key in seen:
                raise ValueError(key)
            seen.add(key)
    queue=asyncio.Queue()
    for item in inputs[rank::world]:
        arms=ARMS if any(features[item["id"]].values()) else ARMS[:1]
        tasks=[a for a in arms if (item["id"],a) not in seen]
        if tasks:
            queue.put_nowait((item,tasks))
    if not queue.qsize():
        return
    worker=RelationWorker(run/phase,rank,CONCURRENCY,phase)

    async def consume():
        while not queue.empty():
            item,arms=queue.get_nowait()
            ident=item["id"]
            original=await asyncio.to_thread(worker.prepare_image,item)

            async def solve(arm):
                with Image.open(run/"guides"/f"{ident}-{arm}.png") as sheet:
                    image=await asyncio.to_thread(worker.with_extra,original,sheet.convert("RGB"))
                result=await worker.request(image,PROMPT,f"ink:{ident}:{arm}",CAP,seed=SEED)
                with output.open("a") as handle:
                    handle.write(json.dumps({"id":ident,"arm":arm,"seed":SEED,**result},ensure_ascii=False)+"\n")
            await asyncio.gather(*(solve(a) for a in arms))

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(),CONCURRENCY//2))))
    finally:
        worker.engine.shutdown()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("phase",choices=["smoke","full"])
    args=p.parse_args()
    asyncio.run(main(args.run,args.phase))
