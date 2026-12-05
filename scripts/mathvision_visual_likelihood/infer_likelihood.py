"""Extract matched image/text, counterbalanced next-token judgment likelihoods."""

import argparse
import asyncio
import json
import math
import os
from pathlib import Path

from vllm import SamplingParams
from vllm.sampling_params import RequestOutputKind

from base_worker import Worker
from policy import VIEWS


CONCURRENCY = 48


class LikelihoodWorker(Worker):
    def __init__(self, path, rank, phase):
        super().__init__(path, rank, CONCURRENCY, phase)
        tokenizer = self.processor.tokenizer
        pair = [tokenizer.encode(" " + letter, add_special_tokens=False) for letter in "AB"]
        if any(len(ids) != 1 for ids in pair) or pair[0] == pair[1]:
            raise ValueError("Binary verdict labels must be two distinct single tokens")
        self.ids = [p[0] for p in pair]
        self.image_token = tokenizer.convert_tokens_to_ids("<|image_pad|>")
        self.params = SamplingParams(temperature=0.0, max_tokens=1, logprobs=2, allowed_token_ids=self.ids,
                                     output_kind=RequestOutputKind.FINAL_ONLY)

    async def likelihood(self, original, option, request, view, reverse):
        messages, images = original
        content = messages[0]["content"]
        correct, incorrect = ("B", "A") if reverse else ("A", "B")
        solution = option["final"]
        if len(solution) > 3400:
            solution = solution[:1000] + "\n[... ]\n" + solution[-2400:]
        text = content[-1]["text"] + f"\n\nCandidate solution:\n{solution}\n\nEvaluate whether the candidate's final answer is correct for the problem. Check the formula and the assignment of any value to its object or position. {correct} means the final answer is correct. {incorrect} means the final answer is incorrect. Give exactly one of these two labels."
        active = [{"role": "user", "content": [*(content[:-1] if view == "original" else []), {"type": "text", "text": text}]}]
        prompt = self.processor.apply_chat_template(active, tokenize=False, add_generation_prompt=True) + "\n</think>\n\nVerdict:"
        query = {"prompt": prompt}
        if view == "original":
            query["multi_modal_data"] = {"image": images}
        completion = None
        async for r in self.engine.generate(query, self.params, request):
            completion = r
        if completion is None or not completion.finished or len(completion.outputs) != 1:
            raise RuntimeError(f"No verdict for {request}")
        output = completion.outputs[0]
        if len(output.token_ids) != 1 or output.token_ids[0] not in self.ids or not output.logprobs:
            raise ValueError(f"Binary verdict generation failed for {request}")
        observed = output.logprobs[0]
        logp = {x: float(observed[t].logprob) for x, t in zip("AB", self.ids, strict=True)}
        if any(not math.isfinite(x) for x in logp.values()) or abs(sum(math.exp(x) for x in logp.values()) - 1) > 1e-4:
            raise ValueError(f"Verdict probabilities were not normalized for {request}: {logp}")
        images_n = completion.prompt_token_ids.count(self.image_token)
        if bool(images_n) != (view == "original"):
            raise ValueError(f"Visual tokens do not match view for {request}")
        return {"reverse": reverse, "logp": logp, "log_odds": logp[correct] - logp[incorrect],
                "visual_tokens": images_n, "prompt_tokens": len(completion.prompt_token_ids)}


async def main(run, phase):
    rank, world = int(os.environ["SLURM_PROCID"]), int(os.environ["SLURM_NTASKS"])
    inputs = {x["id"]: x for x in json.loads((run / "inputs.json").read_text())}
    pool = [x for x in json.loads((run / "pool.json").read_text()) if x["options"]]
    if phase == "smoke":
        ids = set(json.loads((run / "smoke_ids.json").read_text()))
        pool = [x for x in pool if x["id"] in ids]
    path = run / phase / f"rank-{rank}.jsonl"
    done = set()
    if path.exists():
        with path.open() as handle:
            for line in handle:
                k = json.loads(line)["id"]
                if k in done:
                    raise ValueError(f"Repeated likelihood receipt for {k}")
                done.add(k)
    queue = asyncio.Queue()
    for item in pool[rank::world]:
        if item["id"] not in done:
            queue.put_nowait(item)
    if not queue.qsize():
        return
    worker = LikelihoodWorker(run / phase, rank, phase)

    async def consume():
        while not queue.empty():
            item = queue.get_nowait()
            key = item["id"]
            original = await asyncio.to_thread(worker.prepare_image, inputs[key])
            requests = [(i, opt, view, reverse) for i, opt in enumerate(item["options"]) for view in VIEWS for reverse in (False, True)]
            judgments = await asyncio.gather(*(worker.likelihood(original, opt, f"{key}:{i}:{view}:{reverse}", view, reverse)
                                               for i, opt, view, reverse in requests))
            scored = {x["key"]: {view: [] for view in VIEWS} for x in item["options"]}
            for (_, opt, view, _), judgement in zip(requests, judgments, strict=True):
                scored[opt["key"]][view].append(judgement)
            with path.open("a") as handle:
                handle.write(json.dumps({"id": key, "candidates": scored}, ensure_ascii=False) + "\n")

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(), 8))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("phase", choices=("smoke", "full"))
    a = p.parse_args()
    asyncio.run(main(a.run, a.phase))
