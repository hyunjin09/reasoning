"""Generate one MathVision shard with a single data-parallel vLLM replica."""
import argparse
import asyncio
import json
import os
from pathlib import Path

import torch
from transformers import AutoProcessor
from vllm import AsyncEngineArgs, SamplingParams
from vllm.sampling_params import RequestOutputKind
from vllm.v1.engine.async_llm import AsyncLLM

from data import MODEL, SIZE
from qwen_vl_utils import process_vision_info

BASE_TOKENS = 40960
SEED = 42
VISION_BOUNDS = {"min_pixels": 602112, "max_pixels": 4014080}


def read_records(path):
    if not path.exists():
        return {}
    records = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(raw)
        key = (record["id"], record["arm"])
        if key in records:
            raise ValueError(f"Duplicate result {key} in {path}")
        records[key] = record
    return records


class Worker:
    def __init__(self, root, rank, concurrency, phase):
        self.root = root
        self.input_root = root.parent
        self.rank = rank
        self.concurrency = concurrency
        self.phase = phase
        torch.set_num_threads(1)
        if torch.cuda.device_count() != 1:
            raise RuntimeError("Each Slurm rank must see exactly one GPU")
        print(f"Rank {rank} GPU {torch.cuda.get_device_name(0)}", flush=True)
        self.processor = AutoProcessor.from_pretrained(MODEL, trust_remote_code=True)
        self.engine = AsyncLLM.from_engine_args(
            AsyncEngineArgs(
                model=str(MODEL),
                trust_remote_code=True,
                tensor_parallel_size=1,
                dtype="bfloat16",
                gpu_memory_utilization=0.90,
                max_model_len=49152,
                max_num_seqs=concurrency,
                max_num_batched_tokens=8192,
                enable_prefix_caching=True,
                limit_mm_per_prompt={"image": 10, "video": 0},
                seed=SEED,
            )
        )

    def prepare_image(self, item):
        messages = [{
            "role": "user",
            "content": [
                {"type": "image", "image": str(self.input_root / path), **VISION_BOUNDS}
                for path in item["images"]
            ] + [{"type": "text", "text": item["prompt"]}],
        }]
        images, _ = process_vision_info(messages, image_patch_size=self.processor.image_processor.patch_size)
        return messages, images

    async def generate(self, image_input, suffix, request_id, max_tokens, auxiliary=False, schema=None):
        from vllm.sampling_params import StructuredOutputsParams

        messages, images = image_input
        content = messages[0]["content"]
        active_messages = messages if not suffix else [{
            "role": "user",
            "content": content[:-1] + [{"type": "text", "text": content[-1]["text"] + suffix}],
        }]
        prompt = self.processor.apply_chat_template(active_messages, tokenize=False, add_generation_prompt=True)
        if auxiliary:
            prompt += "\n</think>\n\n"
        params = SamplingParams(
            temperature=0.0 if auxiliary else 1.0,
            top_p=1.0 if auxiliary else 0.95,
            top_k=-1 if auxiliary else 20,
            max_tokens=max_tokens,
            stop_token_ids=[],
            repetition_penalty=1.0,
            presence_penalty=0.0,
            seed=SEED,
            output_kind=RequestOutputKind.FINAL_ONLY,
            structured_outputs=StructuredOutputsParams(json=schema) if schema else None,
        )
        output = None
        async for output in self.engine.generate({"prompt": prompt, "multi_modal_data": {"image": images}}, params, request_id):
            pass
        if output is None or len(output.outputs) != 1 or not output.finished:
            raise RuntimeError(f"Missing final output for {request_id}")
        result = output.outputs[0]
        return {
            "raw": result.text,
            "tokens": len(result.token_ids),
            "finish_reason": result.finish_reason,
            "prompt_tokens": len(output.prompt_token_ids),
            "prefix": self.processor.tokenizer.decode(result.token_ids[:512], skip_special_tokens=False),
        }

    async def baseline(self, entry, image_input):
        response = await self.generate(image_input, "", f"{entry['id']}:baseline", BASE_TOKENS)
        return {"id": entry["id"], "arm": "baseline", **response}

    async def run(self, entries):
        outfile = self.root / f"{self.phase}-{self.rank}.jsonl"
        records = read_records(outfile)
        if self.phase == "methods":
            from method import run_methods
            baseline = read_records(self.root / f"baseline-{self.rank}.jsonl")
        lock = asyncio.Lock()
        queue = asyncio.Queue()
        for entry in entries:
            needed = ["baseline"] if self.phase == "baseline" else ["lookback", "single", "compare"]
            if any((entry["id"], arm) not in records for arm in needed):
                queue.put_nowait(entry)

        async def consume():
            while not queue.empty():
                entry = queue.get_nowait()
                image_input = await asyncio.to_thread(self.prepare_image, entry)
                if self.phase == "baseline":
                    outputs = [await self.baseline(entry, image_input)]
                else:
                    old = baseline[(entry["id"], "baseline")]
                    missing = [arm for arm in ["lookback", "single", "compare"] if (entry["id"], arm) not in records]
                    outputs = await run_methods(self, entry, image_input, old, missing)
                # Persist every completed item before admitting another.
                async with lock:
                    with outfile.open("a", encoding="utf-8") as handle:
                        for output in outputs:
                            handle.write(json.dumps(output, ensure_ascii=False) + "\n")
                queue.task_done()

        async with asyncio.TaskGroup() as group:
            # Method futures operate three arms concurrently per item.
            slots = self.concurrency if self.phase == "baseline" else self.concurrency // 3
            for _ in range(min(slots, queue.qsize())):
                group.create_task(consume())


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("phase", choices=["baseline", "methods"])
    parser.add_argument("--concurrency", type=int, default=48)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    data = json.loads((args.root.parent / "inputs.json").read_text())
    if len(data) != SIZE:
        raise ValueError("Wrong MathVision cardinality")
    rank = int(os.environ["SLURM_PROCID"])
    size = int(os.environ["SLURM_NTASKS"])
    entries = data[rank::size]
    if args.smoke:
        entries = entries[:1] if args.phase == "baseline" else entries[:4]
    worker = Worker(args.root, rank, args.concurrency, args.phase)
    try:
        await worker.run(entries)
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
