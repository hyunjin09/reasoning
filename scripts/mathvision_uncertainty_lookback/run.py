"""Run paired MathVision test requests on a single allocated GPU."""
import argparse
import asyncio
import json
import os
from pathlib import Path

import torch
from qwen_vl_utils import process_vision_info
from transformers import AutoProcessor
from vllm import AsyncEngineArgs, SamplingParams
from vllm.sampling_params import RequestOutputKind
from vllm.v1.engine.async_llm import AsyncLLM

from controller import MAX_TOKENS, Vocabulary, first_event, verify_trace
from data import MODEL, SIZE

CONCURRENCY = 40
SEED = 42


class Worker:
    def __init__(self, run):
        self.run = run
        torch.set_num_threads(1)
        if torch.cuda.device_count() != 1:
            raise RuntimeError("Each rank must be bound to exactly one GPU")
        self.processor = AutoProcessor.from_pretrained(MODEL)
        self.tokenizer = self.processor.tokenizer
        self.vocab = Vocabulary(self.tokenizer)
        self.engine = AsyncLLM.from_engine_args(AsyncEngineArgs(
            model=str(MODEL),
            dtype="bfloat16",
            max_model_len=40960,
            max_num_seqs=CONCURRENCY,
            max_num_batched_tokens=8192,
            gpu_memory_utilization=0.90,
            enable_prefix_caching=True,
            limit_mm_per_prompt={"image": 10, "video": 0},
            logits_processors=["inject:LookbackInjector"],
            async_scheduling=False,
            seed=SEED,
        ))

    def prepare(self, item):
        content = [
            {"type":"image", "image":str(self.run / path), "min_pixels":3136, "max_pixels":1048576}
            for path in item["images"]
        ] + [{"type":"text","text":item["prompt"]}]
        messages = [{"role":"user","content":content}]
        images, _ = process_vision_info(messages, image_patch_size=self.processor.image_processor.patch_size)
        prompt = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        if not prompt.endswith("<think>\n"):
            raise ValueError("Qwen Thinking template is missing the thinking preamble")
        return self.tokenizer.encode(prompt, add_special_tokens=False), images

    async def generate(self, key, arm, ids, images, prefix=(), anchor=None):
        sampling = SamplingParams(
            temperature=0.0, top_p=0.95, top_k=-1, repetition_penalty=1.05,
            max_tokens=MAX_TOKENS-len(prefix), seed=SEED,
            output_kind=RequestOutputKind.FINAL_ONLY,
            extra_args={"lookback":anchor} if anchor else None,
        )
        prompt = {"prompt_token_ids":ids + list(prefix), "multi_modal_data":{"image":images}}
        output = None
        async for output in self.engine.generate(prompt, sampling, f"{key}:{arm}"):
            pass
        if output is None or not output.finished or len(output.outputs) != 1:
            raise RuntimeError(f"Incomplete generation for {key}/{arm}")
        result = output.outputs[0]
        output_ids = list(prefix) + list(result.token_ids)
        return {
            "id":key, "arm":arm, "ids":output_ids,
            "raw":self.tokenizer.decode(output_ids, skip_special_tokens=True),
            "tokens":len(output_ids), "finish_reason":result.finish_reason,
            "prompt_tokens":len(output.prompt_token_ids)-len(prefix),
            "new_tokens":len(result.token_ids),
        }

    async def pair(self, item, old=None):
        key = item["id"]
        ids, images = await asyncio.to_thread(self.prepare, item)
        if old is None:
            old = await self.generate(key, "baseline", ids, images)
        first = first_event(old["ids"], self.vocab, key)
        if first is None:
            return old, {**old, "arm":"lookback", "events":[], "source":"baseline", "new_tokens":0}
        prefix = old["ids"][:first["at"]] + first["inserted_ids"]
        anchor = {"item":key, "pos":len(prefix), "last":first["at"]}
        new = await self.generate(key, "lookback", ids, images, prefix, anchor)
        if new["prompt_tokens"] != old["prompt_tokens"]:
            raise ValueError(f"Visual/text prompt size changed for {key}")
        events = verify_trace(new["ids"], self.vocab, key)
        if not events or events[0] != first:
            raise ValueError(f"First lookback mismatch for {key}")
        return old, {**new, "events":events, "source":"continued"}

    async def shard(self, entries, path):
        completed = {}
        if path.exists():
            with path.open() as file:
                for line in file:
                    row = json.loads(line)
                    key = row[0]["id"]
                    if key in completed:
                        raise ValueError(f"Duplicate {key}")
                    completed[key] = True
        queue = asyncio.Queue()
        for entry in entries:
            if entry["id"] not in completed:
                queue.put_nowait(entry)
        async def consume():
            while not queue.empty():
                entry = queue.get_nowait()
                pair = await self.pair(entry)
                with path.open("a") as handle:
                    handle.write(json.dumps(pair, ensure_ascii=False)+"\n")
        async with asyncio.TaskGroup() as group:
            for _ in range(min(CONCURRENCY,queue.qsize())):
                group.create_task(consume())


async def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--smoke", action="store_true")
    cfg=parser.parse_args()
    rank=int(os.environ["SLURM_PROCID"])
    size=int(os.environ["SLURM_NTASKS"])
    inputs=json.loads((cfg.run/"inputs.json").read_text())
    if len(inputs)!=SIZE or len({v["id"] for v in inputs})!=SIZE:
        raise ValueError("Invalid MathVision test input set")
    shard=inputs[rank::size]
    if cfg.smoke:
        shard=shard[:4]
    worker=Worker(cfg.run)
    try:
        await worker.shard(shard, cfg.run/("smoke" if cfg.smoke else "full")/f"rank-{rank}.jsonl")
    finally:
        worker.engine.shutdown()


if __name__=="__main__":
    asyncio.run(main())
