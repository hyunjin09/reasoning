"""Generate two geometrical crops and two seed-matched full-view controls."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from PIL import Image

from infer import RelationWorker
from rendering import ARMS, CAP, SEEDS, STATEMENT, render


CONCURRENCY = 48


async def main(run, phase):
    rank, world = int(os.environ["SLURM_PROCID"]), int(os.environ["SLURM_NTASKS"])
    inputs = json.loads((run / "inputs.json").read_text())
    if phase == "smoke":
        smoke = set(json.loads((run / "smoke_ids.json").read_text()))
        inputs = [x for x in inputs if x["id"] in smoke]
    file = run / phase / f"rank-{rank}.jsonl"
    seen = set()
    if file.exists():
        with file.open() as handle:
            for line in handle:
                row = json.loads(line)
                k = row["id"], row["arm"]
                if k in seen:
                    raise ValueError(f"Duplicate saved result {k}")
                seen.add(k)
    queue = asyncio.Queue()
    for item in inputs[rank::world]:
        remaining = [arm for arm in ARMS if (item["id"], arm) not in seen]
        if remaining:
            queue.put_nowait((item, remaining))
    if not queue.qsize():
        return
    worker = RelationWorker(run / phase, rank, CONCURRENCY, phase)

    def prepare_views(item, arms):
        original = worker.prepare_image(item)
        types = {arm[-1] if arm.startswith("local_") else "all" for arm in arms}
        with Image.open(run / item["images"][0]) as source:
            rgb = source.convert("RGB")
            views = {axis: render(rgb, axis) for axis in types}
        return {axis: (worker.with_extra(original, sheet), boxes) for axis, (sheet, boxes) in views.items()}

    async def consume():
        while not queue.empty():
            item, arms = queue.get_nowait()
            views = await asyncio.to_thread(prepare_views, item, arms)

            async def generate(arm):
                image, boxes = views[arm[-1] if arm.startswith("local_") else "all"]
                ident = item["id"]
                r = await worker.request(image, STATEMENT, f"unmarked:{ident}:{arm}", CAP, seed=SEEDS[arm])
                with file.open("a") as handle:
                    handle.write(json.dumps({"id": ident,"arm": arm,"seed": SEEDS[arm],"boxes": boxes,**r}, ensure_ascii=False)+"\n")

            await asyncio.gather(*(generate(arm) for arm in arms))

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(), CONCURRENCY//len(ARMS)))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("phase",choices=("smoke","full"))
    a=p.parse_args()
    asyncio.run(main(a.run,a.phase))
