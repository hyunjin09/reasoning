"""Compare answer-only voting using direct and candidate-consequence checks."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from infer import RelationWorker
from method import CANDIDATE_NAMES, parse, schema


ARMS = ("direct", "consequence")
BUDGET = 1024
CONCURRENCY = 48
STATUS = {"type": "string", "enum": ["SUPPORT", "CONTRADICT", "UNRESOLVED"]}
TEXT = {"type": "string"}
CONTRACT = schema(
    source_fact=TEXT,
    check_1=TEXT,
    check_2=TEXT,
    status_1=STATUS,
    status_2=STATUS,
)
SHARED = """

The candidate values are possible final answers to the original problem. Candidate identifiers are separate from original multiple-choice letters. If a value is an original option letter, verify the content of that option. Use the original question and original pixels. Make each textual field one short concrete sentence. Use SUPPORT only when a demonstrated condition supports the value, CONTRADICT only when a condition disproves it, and UNRESOLVED for ambiguity or an unreadable premise. Keep hidden quantities and printed facts distinct. Never cite the ordering of the candidates as evidence.
"""
DIRECT = """
Independently solve this problem from the original question and figure. In source_fact state the decisive observed or calculated fact. In check_1 and check_2 state whether candidate_1 and candidate_2 agree with your solution and why. Give status_1 and status_2 in the same order.
"""
CONSEQUENCE = """
Find one condition that distinguishes the two candidate answers. Use a visible relation between named endpoints, a labeled measurement and its object, or a short test of the problem's defining rule. In source_fact record exactly what the figure or the stated rule establishes for that condition, with the region, objects, or calculation that makes it checkable. In check_1 and check_2 state what must hold if candidate_1 and candidate_2 were correct, and compare each with that condition. If relevant, count by rows/groups before summing, or specify the state transition at which a rule fails. Judge both candidates against the same source condition. Give status_1 and status_2 in the same order.
"""


def prompt(pair, arm):
    values = {tag: option["key"] for tag, option in zip(CANDIDATE_NAMES, pair, strict=True)}
    return "\n\n" + json.dumps(values, ensure_ascii=False) + SHARED + (DIRECT if arm == "direct" else CONSEQUENCE)


def supported(parsed, order):
    if parsed and all(parsed[k].strip() for k in ("source_fact", "check_1", "check_2")):
        statuses = [parsed["status_1"], parsed["status_2"]]
        if sorted(statuses) == ["CONTRADICT", "SUPPORT"]:
            return order[statuses.index("SUPPORT")]["key"]
    return None


async def compare(worker, original, item, arm):
    source = item["pair"]
    orders = (source, source[::-1])
    results = await asyncio.gather(*(
        worker.request(original, prompt(order, arm), f"{item['id']}:{arm}:{i}", BUDGET, CONTRACT)
        for i, order in enumerate(orders)
    ))
    calls = [{**row, "parsed": parse(row["raw"], CONTRACT)} for row in results]
    votes = [supported(row["parsed"], order) for row, order in zip(calls, orders, strict=True)]
    selection = votes[0] if votes[0] is not None and votes[0] == votes[1] else None
    return {"id": item["id"], "arm": arm, "calls": calls, "votes": votes, "selected_key": selection}


async def main(run, phase):
    rank = int(os.environ['SLURM_PROCID'])
    world = int(os.environ['SLURM_NTASKS'])
    inputs = {r['id']: r for r in json.loads((run / 'inputs.json').read_text())}
    pairs = [r for r in json.loads((run / 'pool.json').read_text()) if r['pair']]
    if phase == 'smoke':
        smoke = set(json.loads((run / 'smoke_ids.json').read_text()))
        pairs = [r for r in pairs if r['id'] in smoke]
    path = run / phase / f'rank-{rank}.jsonl'
    saved = set()
    if path.exists():
        with path.open() as handle:
            for line in handle:
                row = json.loads(line)
                key = row['id'], row['arm']
                if key in saved:
                    raise ValueError(f'Duplicate decision {key}')
                saved.add(key)
    queue = asyncio.Queue()
    for item in pairs[rank::world]:
        remaining = [a for a in ARMS if (item['id'], a) not in saved]
        if remaining:
            queue.put_nowait((item, remaining))
    if not queue.qsize():
        return
    worker = RelationWorker(run / phase, rank, CONCURRENCY, phase)

    async def consume():
        while not queue.empty():
            item, remaining = queue.get_nowait()
            image = await asyncio.to_thread(worker.prepare_image, inputs[item['id']])
            for row in await asyncio.gather(*(compare(worker, image, item, arm) for arm in remaining)):
                with path.open('a') as handle:
                    handle.write(json.dumps(row, ensure_ascii=False) + '\n')

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(), CONCURRENCY // (2 * len(ARMS))))))
    finally:
        worker.engine.shutdown()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('run', type=Path)
    p.add_argument('phase', choices=('smoke', 'full'))
    a = p.parse_args()
    asyncio.run(main(a.run, a.phase))
