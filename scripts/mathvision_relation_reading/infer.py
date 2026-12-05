"""Run paired MathVision inference on a Slurm GPU replica."""

import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path

from PIL import Image
from qwen_vl_utils import fetch_image
from vllm import SamplingParams
from vllm.sampling_params import RequestOutputKind, StructuredOutputsParams

from base_worker import Worker
from candidates import answer_key, final_segment
from method import (
    ARMS, CANDIDATE_NAMES, CHALLENGER_SEED, CHOOSE_SCHEMA, CHOOSE_TOKENS, EXTRA_TOKENS, PLAN_PROMPT,
    PLAN_SCHEMA, PLAN_TOKENS, READ_PROMPT, READ_SCHEMA, READ_TOKENS,
    RELATION_INSTRUCTIONS, SOLVE_CONTEXT, choose_prompt, guide, observations,
    parse, parse_targets, views,
)

CONCURRENCY = 48
SUMMARY_TOKENS = 2048


class RelationWorker(Worker):
    def with_extra(self, original, extra):
        messages, images = original
        entry = {"type": "image", "image": extra, "min_pixels": 331776, "max_pixels": 663552}
        patch_size = self.processor.image_processor.patch_size
        extra_image = fetch_image(entry, image_patch_size=patch_size)
        content = messages[0]["content"]
        return [{"role": "user", "content": [*content[:-1], entry, content[-1]]}], [*images, extra_image]

    async def request(self, image_input, suffix, request_id, cap, contract=None):
        messages, images = image_input
        content = messages[0]["content"]
        active = [{"role": "user", "content": [*content[:-1], {"type": "text", "text": content[-1]["text"] + suffix}]}]
        prompt = self.processor.apply_chat_template(active, tokenize=False, add_generation_prompt=True)
        auxiliary = contract is not None
        if auxiliary:
            prompt += "\n</think>\n\n"
        params = SamplingParams(
            temperature=0.0 if auxiliary else 1.0,
            top_p=1.0 if auxiliary else 0.95,
            top_k=-1 if auxiliary else 20,
            max_tokens=cap,
            repetition_penalty=1.0,
            presence_penalty=0.0,
            seed=CHALLENGER_SEED,
            output_kind=RequestOutputKind.FINAL_ONLY,
            structured_outputs=StructuredOutputsParams(json=contract) if auxiliary else None,
        )
        final = None
        async for result in self.engine.generate({"prompt": prompt, "multi_modal_data": {"image": images}}, params, request_id):
            final = result
        if final is None or len(final.outputs) != 1 or not final.finished:
            raise RuntimeError(f"Incomplete engine request {request_id}")
        output = final.outputs[0]
        image_token = self.processor.tokenizer.convert_tokens_to_ids("<|image_pad|>")
        return {
            "raw": output.text,
            "tokens": len(output.token_ids),
            "cap": cap,
            "finish_reason": output.finish_reason,
            "prompt_tokens": len(final.prompt_token_ids),
            "visual_tokens": final.prompt_token_ids.count(image_token),
        }

    def compact(self, final):
        tokenizer = self.processor.tokenizer
        ids = tokenizer.encode(final, add_special_tokens=False, verbose=False)
        if len(ids) <= SUMMARY_TOKENS:
            return final, False
        first = tokenizer.decode(ids[:512])
        last = tokenizer.decode(ids[-1536:])
        return f"{first}\n[... ]\n{last}", True


async def choose(worker, original, native, challenge, request_id, first):
    if not challenge:
        return "native", "challenger_uncommitted", None, None
    if not native:
        return "challenger", "native_uncommitted", None, None
    native_key, challenge_key = answer_key(native), answer_key(challenge)
    if native_key is not None and native_key == challenge_key:
        return "native", "same_answer", None, None
    native_label, challenger_label = CANDIDATE_NAMES if first else CANDIDATE_NAMES[::-1]
    native_brief, challenge_brief = await asyncio.to_thread(lambda: (worker.compact(native), worker.compact(challenge)))
    summarized = {native_label: native_brief, challenger_label: challenge_brief}
    brief = {tag: pair[0] for tag, pair in summarized.items()}
    truncated = [tag for tag, pair in summarized.items() if pair[1]]
    call = await worker.request(original, choose_prompt(brief), f"{request_id}:choose", CHOOSE_TOKENS, CHOOSE_SCHEMA)
    verdict = parse(call["raw"], CHOOSE_SCHEMA)
    if verdict and verdict["choice"] == challenger_label and verdict["refuted"] == native_label and verdict["witness"].strip():
        return "challenger", "refuted_native", {**call, "parsed": verdict}, truncated
    reason = "invalid_judgment" if verdict is None else "retain_native"
    return "native", reason, {**call, "parsed": verdict}, truncated


async def run_arm(worker, entry, original, source, native, arm):
    key = entry["id"]
    request_id = f"{key}:{arm}"
    observed = {}
    calls = {}
    locations = None
    routing = "resampled"
    if arm == "generic":
        sheet, locations = await asyncio.to_thread(views, source, [])
        reader = worker.with_extra(original, sheet)
        cap = PLAN_TOKENS + READ_TOKENS
        call = await worker.request(reader, READ_PROMPT, f"{request_id}:read", cap, READ_SCHEMA)
        read = parse(call["raw"], READ_SCHEMA)
        observed = observations(read)
        calls["read"] = {**call, "parsed": read}
        routing = "generic_read" if observed else "generic_missing_observations"
    elif arm == "relation":
        marked = await asyncio.to_thread(guide, source)
        planner = worker.with_extra(original, marked)
        call = await worker.request(planner, PLAN_PROMPT, f"{request_id}:plan", PLAN_TOKENS, PLAN_SCHEMA)
        plan = parse(call["raw"], PLAN_SCHEMA)
        calls["plan"] = {**call, "parsed": plan}
        requests, scopes = parse_targets(plan)
        routing = "invalid_plan" if plan is None else "no_visual_request"
        if requests:
            sheet, locations = await asyncio.to_thread(views, source, scopes)
            reader = worker.with_extra(original, sheet)
            scope_text = ", ".join(f"view {i}: {a} through {b}" for i, (a, b) in enumerate((p["scope"] for p in locations), 1))
            suffix = READ_PROMPT + RELATION_INSTRUCTIONS + scope_text + "\n" + json.dumps(dict(requests), ensure_ascii=False)
            read_call = await worker.request(reader, suffix, f"{request_id}:read", READ_TOKENS, READ_SCHEMA)
            read = parse(read_call["raw"], READ_SCHEMA)
            observed = observations(read)
            calls["read"] = {**read_call, "parsed": read}
            routing = "relation_read" if observed else "relation_missing_observations"
    call_cost = sum(call["tokens"] for call in calls.values())
    suffix = SOLVE_CONTEXT + json.dumps(observed, ensure_ascii=False) if observed else ""
    cap = EXTRA_TOKENS - CHOOSE_TOKENS - call_cost
    solve = await worker.request(original, suffix, f"{request_id}:solve", cap)
    challenge = final_segment(solve["raw"])
    native_first = sha256(f"comparison-order|{key}".encode()).digest()[0] % 2 == 0
    selected, reason, judgement, truncated = await choose(worker, original, native, challenge, request_id, native_first)
    if judgement is not None:
        calls["choose"] = judgement
    total = solve["tokens"] + sum(call["tokens"] for call in calls.values())
    if total > EXTRA_TOKENS:
        raise ValueError(f"Token allowance exceeded for {request_id}")
    return {
        "id": key, "arm": arm, "seed": CHALLENGER_SEED,
        "routing": routing, "locations": locations, "observations": observed,
        "calls": calls, "challenge": solve, "challenger_final": challenge,
        "selected": selected, "decision": reason, "native_first": native_first,
        "truncated_for_judge": truncated, "generated_tokens": total,
    }


async def main(run, phase):
    rank = int(os.environ["SLURM_PROCID"])
    size = int(os.environ["SLURM_NTASKS"])
    entries = json.loads((run / "inputs.json").read_text())
    native = json.loads((run / "native.json").read_text())
    if phase == "smoke":
        smoke_ids = set(json.loads((run / "smoke_ids.json").read_text()))
        entries = [entry for entry in entries if entry["id"] in smoke_ids]
    local = entries[rank::size]
    out = run / phase / f"rank-{rank}.jsonl"
    finished = set()
    if out.exists():
        with out.open() as handle:
            for line in handle:
                row = json.loads(line)
                key = (row["id"], row["arm"])
                if key in finished:
                    raise ValueError(f"Duplicate saved row {key}")
                finished.add(key)
    queue = asyncio.Queue()
    for entry in local:
        arms = [arm for arm in ARMS if (entry["id"], arm) not in finished]
        if arms:
            queue.put_nowait((entry, arms))
    if queue.empty():
        print(f"Rank {rank} completed all assigned requests earlier", flush=True)
        return
    worker = RelationWorker(run / phase, rank, CONCURRENCY, phase)

    def load_images(entry):
        original = worker.prepare_image(entry)
        with Image.open(run / entry["images"][0]) as image:
            source = image.convert("RGB")
        return original, source

    async def consume():
        while not queue.empty():
            entry, arms = queue.get_nowait()
            original, source = await asyncio.to_thread(load_images, entry)
            base = native[entry["id"]]["final"]

            async def persist(arm):
                row = await run_arm(worker, entry, original, source, base, arm)
                with out.open("a") as handle:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")

            async with asyncio.TaskGroup() as group:
                for arm in arms:
                    group.create_task(persist(arm))

    try:
        async with asyncio.TaskGroup() as group:
            for _ in range(min(CONCURRENCY // len(ARMS), queue.qsize())):
                group.create_task(consume())
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", choices=("smoke", "full"))
    args = parser.parse_args()
    asyncio.run(main(args.run, args.phase))
