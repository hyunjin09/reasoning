"""Generate one MathVision candidate with an optional executable reasoning artifact."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from infer import RelationWorker


CAP = 40448
CONCURRENCY = 48
PROMPT = r"""

Solve the original problem from the original diagram and text. For a calculation, count or finite configuration that can be expressed exactly, keep the source observations explicit first: name each entity or arrangement that supplies a number, mark which values are given versus read from the picture, and preserve their ordering, endpoints or positions. Derive the requested answer from those observations and the problem's rules. Avoid guessing hidden information from a label on another object.

If the solution admits a short executable calculation or enumeration, include one optional artifact in your final response before the answer. Its exact format is <calc>{"facts":{"a":5,"b":7},"origins":{"a":"given width","b":"given height"},"expression":"a*b"}</calc>. Write plain JSON between those tags. Use this illustration for format only. Facts are numbers, short strings or lists; every fact key has a brief origin. The expression directly computes the requested result from the stated facts, without a guessed answer as an input. Use Python arithmetic, comparison, indexing and finite comprehensions, with functions abs, sqrt, gcd, lcm, comb, sum, min, max, len, round, sorted, range, distinct, enumerate, zip, unique_count, combinations, permutations, product, option, polygon_area and constant pi. The option function converts a computed zero-based option index into its letter. For multiple-choice problems the artifact returns the selected letter; for open-ended problems it returns one number. Omit the artifact when the reasoning requires unsupported operations or an uncertain input. Always finish with the original requested boxed answer.
"""


async def main(run, phase):
    rank = int(os.environ["SLURM_PROCID"])
    world = int(os.environ["SLURM_NTASKS"])
    inputs = json.loads((run / "inputs.json").read_text())
    if phase == "smoke":
        ids = set(json.loads((run / "smoke_ids.json").read_text()))
        inputs = [x for x in inputs if x["id"] in ids]
    path = run / phase / f"rank-{rank}.jsonl"
    saved = set()
    if path.exists():
        with path.open() as handle:
            for line in handle:
                row = json.loads(line)
                ident = row["id"]
                if ident in saved:
                    raise ValueError(f"Duplicate saved item {ident}")
                saved.add(ident)
    queue = asyncio.Queue()
    for entry in inputs[rank::world]:
        if entry["id"] not in saved:
            queue.put_nowait(entry)
    if not queue.qsize():
        return
    worker = RelationWorker(run / phase, rank, CONCURRENCY, phase)

    async def consume():
        while not queue.empty():
            item = queue.get_nowait()
            image = await asyncio.to_thread(worker.prepare_image, item)
            raw = await worker.request(image, PROMPT, f"executable:{item['id']}", CAP)
            with path.open("a") as handle:
                handle.write(json.dumps({"id": item["id"], **raw}, ensure_ascii=False) + "\n")

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(), CONCURRENCY))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("phase", choices=("smoke", "full"))
    a = p.parse_args()
    asyncio.run(main(a.run, a.phase))
