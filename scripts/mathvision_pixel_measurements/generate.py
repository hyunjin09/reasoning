"""Solve the same routed items with and without the measured visual geometry."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from infer import RelationWorker


ARMS = ("original", "measured")
CAP = 40960
SEED = 419
CONCURRENCY = 8
PROMPT = "\n\nCheck task-critical diagram positions in the original image. Use its labels and problem constraints to solve, and return the final answer in the original requested format."
MEASUREMENT = "\n\nAn independent image measurement is below. Use it to check grid boundaries or tick spacing when applicable. The measurements do not identify the meaning of labels or symbols. Match each label and physical quantity to the source picture before calculating.\n"


async def main(run, phase):
    rank, world = int(os.environ["SLURM_PROCID"]), int(os.environ["SLURM_NTASKS"])
    measures = json.loads((run / "measurements.json").read_text())
    eligible = set(measures) if phase == "full" else set(json.loads((run / "smoke_ids.json").read_text()))
    inputs = [x for x in json.loads((run / "inputs.json").read_text()) if x["id"] in eligible]
    file = run / phase / f"rank-{rank}.jsonl"
    saved = set()
    if file.exists():
        with file.open() as stream:
            for line in stream:
                row = json.loads(line)
                key = row["id"], row["arm"]
                if key in saved:
                    raise ValueError(f"Duplicate saved key {key}")
                saved.add(key)
    queue = asyncio.Queue()
    for item in inputs[rank::world]:
        remaining = [arm for arm in ARMS if (item["id"], arm) not in saved]
        if remaining:
            queue.put_nowait((item, remaining))
    if not queue.qsize():
        return
    worker = RelationWorker(run / phase, rank, CONCURRENCY, phase)

    async def consume():
        while not queue.empty():
            item, remaining = queue.get_nowait()
            ident = item["id"]
            picture = await asyncio.to_thread(worker.prepare_image, item)

            async def solve(arm):
                suffix = PROMPT + (MEASUREMENT + measures[ident]["description"] if arm == "measured" else "")
                output = await worker.request(picture, suffix, f"pixel-measurement:{ident}:{arm}", CAP, seed=SEED)
                record = {"id":ident, "arm":arm, "seed":SEED, **output}
                with file.open("a") as stream:
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")

            await asyncio.gather(*(solve(a) for a in remaining))

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(), CONCURRENCY // len(ARMS)))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", choices=("smoke", "full"))
    a = parser.parse_args()
    asyncio.run(main(a.run,a.phase))
