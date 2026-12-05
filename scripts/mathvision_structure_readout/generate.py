"""Run two independent evidence reads followed by matched regular solves."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from infer import RelationWorker
from prompts import ARMS, READ_CAP, READ_SUFFIX, SOLVE_CAP, SOLVE_SEED, solve_suffix


CONCURRENCY = 8


async def main(run, phase):
    rank, world = int(os.environ["SLURM_PROCID"]), int(os.environ["SLURM_NTASKS"])
    items = json.loads((run / "inputs.json").read_text())
    if phase == "smoke":
        smoke = set(json.loads((run / "smoke_ids.json").read_text()))
        items = [x for x in items if x["id"] in smoke]
    file = run / phase / f"rank-{rank}.jsonl"
    seen = set()
    if file.exists():
        with file.open() as stream:
            for line in stream:
                row = json.loads(line)
                key = row["id"], row["arm"]
                if key in seen:
                    raise ValueError(f"Duplicate saved result {key}")
                seen.add(key)
    queue = asyncio.Queue()
    for item in items[rank::world]:
        pending = [arm for arm in ARMS if (item["id"], arm) not in seen]
        if pending:
            queue.put_nowait((item, pending))
    if not queue.qsize():
        return
    worker = RelationWorker(run / phase, rank, CONCURRENCY, phase)

    async def consume():
        while not queue.empty():
            item, pending = queue.get_nowait()
            image = await asyncio.to_thread(worker.prepare_image, item)

            async def solve(arm):
                ident = item["id"]
                prefix = f"structure-readout:{ident}:{arm}"
                observed = await worker.generate(image, READ_SUFFIX[arm], prefix + ":read", READ_CAP, auxiliary=True)
                final = await worker.request(image, solve_suffix(observed["raw"]), prefix + ":solve", SOLVE_CAP, seed=SOLVE_SEED)
                row = {"id": ident, "arm": arm, "read_cap": READ_CAP, "seed": SOLVE_SEED, "observed": observed, "solve": final}
                with file.open("a") as stream:
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")

            await asyncio.gather(*(solve(arm) for arm in pending))

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(), CONCURRENCY // len(ARMS)))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", choices=("smoke", "full"))
    args = parser.parse_args()
    asyncio.run(main(args.run, args.phase))
