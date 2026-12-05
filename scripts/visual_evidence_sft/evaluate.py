"""Single-sample free solving with the frozen local math scorer."""
import argparse
import asyncio
from collections import defaultdict
import os
from pathlib import Path
import re
import unicodedata

from records import ARMS, CHECKPOINT, ROOT, SEED, messages, strip_tex_delimiters
from common import digest, indexed, read_json, read_rows, write_json, write_rows

PROTOCOL_DIR = ROOT / "runs/mathvision_premise_20261122_v2"
VENDOR = PROTOCOL_DIR / "vendor/lmms-eval"
EVAL_ARMS = ("base", *ARMS)
MAX_TOKENS = 40960
BOUNDS = {"min_pixels": 602112, "max_pixels": 4014080}


def extract_box(text):
    _, sep, tail = text.rpartition(r"\boxed{")
    if not sep:
        return text.strip().removesuffix(".")
    depth = 1
    for i, char in enumerate(tail):
        depth += (char == "{") - (char == "}")
        if depth == 0:
            return tail[:i]
    return ""


def mathbook_exact(gold, answer):
    def normalize(text):
        text = unicodedata.normalize("NFKC", strip_tex_delimiters(text)).replace("−", "-")
        text = re.sub(r"\\(?:left|right|quad|qquad)(?![A-Za-z])", "", text)
        for token in (r"\,", r"\!", r"\;"):
            text = text.replace(token, "")
        text = text.replace(r"\dfrac", r"\frac").replace(r"\tfrac", r"\frac")
        return re.sub(r"\s+", "", text)
    return bool(actual := normalize(extract_box(answer))) and actual == normalize(gold)


def matches(row, answer, scorer):
    doc = row["doc"]
    if row["dataset"] == "mathbook" and mathbook_exact(doc["answer"], answer):
        return True
    return bool(scorer(doc, [answer])["mathvision_standard_eval"]["scores"][0])


def evaluation_rows(run, phase):
    if phase == "mathvision":
        import pyarrow.parquet as pq
        frozen = read_json(run / "frozen_data.json")
        path = Path(frozen["mathvision"])
        if digest(path) != frozen["mathvision_sha256"]:
            raise ValueError("Pinned MathVision parquet changed")
        official = indexed(pq.read_table(path, columns=["id", "question", "options", "answer"]).to_pylist())
        inputs = read_json(PROTOCOL_DIR / "inputs.json")
        if len(inputs) != 3040 or {row["id"] for row in inputs} != official.keys():
            raise ValueError("MathVision is missing official items")
        signatures = {}
        rows = []
        for item in inputs:
            images = [PROTOCOL_DIR / name for name in item["images"]]
            family = signatures.setdefault(images[0], digest(images[0]))
            rows.append({"id": item["id"], "dataset": "mathvision", "family": family,
                         "prompt": item["prompt"], "images": [str(path) for path in images], "doc": official[item["id"]]})
        return rows

    path = run / "candidates.jsonl"
    if digest(path) != read_json(run / "frozen_data.json")["candidates_sha256"]:
        raise ValueError("Frozen development data changed")
    candidates = [r for r in read_rows(path) if r["partition"] == "dev"]
    if phase == "gpu-smoke":
        candidates = [r for dataset in ("geometry3k", "mathbook")
                      for r in [v for v in candidates if v["dataset"] == dataset][:4]]
    rows = []
    for row in candidates:
        rows.append({"id": row["id"], "dataset": row["dataset"], "family": row["family"],
                     "prompt": messages(row)[0]["content"][1]["text"], "images": [str(ROOT / row["student_image"])],
                     "doc": {"id": row["id"], "question": row["question"], "answer": row["official_answer"],
                             "options": [x.split(". ", 1)[1] for x in row["choices"]]}})
    return rows


async def generate(run, phase):
    import torch
    from qwen_vl_utils import process_vision_info
    from transformers import AutoProcessor
    from vllm import AsyncEngineArgs, SamplingParams
    from vllm.lora.request import LoRARequest
    from vllm.sampling_params import RequestOutputKind
    from vllm.v1.engine.async_llm import AsyncLLM

    if torch.cuda.device_count() != 1 or "SLURM_JOB_ID" not in os.environ:
        raise RuntimeError("Use one Slurm task per accelerator")
    torch.set_num_threads(1)
    rank, size = int(os.environ["SLURM_PROCID"]), int(os.environ["SLURM_NTASKS"])
    path = run / "evaluation" / phase
    output = path / "predictions"
    queue = asyncio.Queue()
    adapters = {"base": None}
    checkpoint_phase = "gpu-smoke" if phase == "gpu-smoke" else "fit"
    for i, arm in enumerate(ARMS, 1):
        artifact = run / checkpoint_phase / arm
        weights = artifact / "adapter/adapter_model.safetensors"
        if digest(weights) != read_json(artifact / "complete.json")["adapter_sha256"]:
            raise ValueError(f"Unverified adapter: {arm}")
        adapters[arm] = LoRARequest(arm, i, str(weights.parent))
    for row in evaluation_rows(run, phase)[rank::size]:
        for arm in EVAL_ARMS:
            dest = output / arm / (row["id"] + ".json")
            if dest.exists():
                prior = read_json(dest)
                if prior["id"] != row["id"] or prior["arm"] != arm:
                    raise ValueError(f"Invalid evaluation receipt {dest}")
            else:
                queue.put_nowait((row, arm, dest))
    if queue.empty():
        return
    proc = AutoProcessor.from_pretrained(CHECKPOINT, local_files_only=True)
    parallel = 48 if phase != "gpu-smoke" else 4
    engine = AsyncLLM.from_engine_args(AsyncEngineArgs(
        model=str(CHECKPOINT), tensor_parallel_size=1, dtype="bfloat16", gpu_memory_utilization=.90,
        max_model_len=49152, max_num_seqs=parallel, max_num_batched_tokens=8192, limit_mm_per_prompt={"image": 10, "video": 0},
        seed=SEED, enable_lora=True, max_lora_rank=16, max_loras=3, enable_prefix_caching=True,
    ))
    sampling = SamplingParams(temperature=1., top_p=.95, top_k=20, seed=SEED,
                              max_tokens=MAX_TOKENS if phase != "gpu-smoke" else 1024,
                              output_kind=RequestOutputKind.FINAL_ONLY)

    def inputs(row):
        content = [{"type": "image", "image": name, **BOUNDS} for name in row["images"]]
        chat = [{"role": "user", "content": [*content, {"type": "text", "text": row["prompt"]}]}]
        rendered = proc.apply_chat_template(chat, tokenize=False, add_generation_prompt=True)
        images, _ = process_vision_info(chat, image_patch_size=proc.image_processor.patch_size)
        return {"prompt": rendered, "multi_modal_data": {"image": images}}

    async def worker():
        while not queue.empty():
            row, arm, dest = queue.get_nowait()
            final = None
            prompt = await asyncio.to_thread(inputs, row)
            async for final in engine.generate(prompt, sampling, f"{arm}:{row['id']}", lora_request=adapters[arm]):
                pass
            if final is None or not final.finished or len(final.outputs) != 1:
                raise RuntimeError(f"Unfinished evaluation: {arm} {row['id']}")
            reply = final.outputs[0]
            write_json(dest, {"id": row["id"], "arm": arm, "raw": reply.text,
                              "finish_reason": reply.finish_reason, "n_tokens": len(reply.token_ids),
                              "prompt_tokens": len(final.prompt_token_ids)})

    try:
        async with asyncio.TaskGroup() as group:
            for _ in range(parallel):
                group.create_task(worker())
    finally:
        engine.shutdown()


def grade(run, phase):
    import numpy as np
    from lmms_eval.tasks.mathvision.utils import mathvision_process_results

    folder = run / "evaluation" / phase
    rows = evaluation_rows(run, phase)
    marks = {}
    scores = []
    expected = {row["id"] for row in rows}
    for arm in EVAL_ARMS:
        receipts = indexed(read_json(p) for p in (folder / "predictions" / arm).glob("*.json"))
        if receipts.keys() != expected:
            raise ValueError(f"{arm}: expected {len(expected)} scored items, found {len(receipts)}")
        marks[arm] = {}
        for row in rows:
            record = receipts[row["id"]]
            if record["arm"] != arm:
                raise ValueError("Condition ID mismatch")
            answer = record["raw"].rpartition("</think>")[2].strip() if "</think>" in record["raw"] else ""
            correct = matches(row, answer, mathvision_process_results)
            marks[arm][row["id"]] = bool(correct)
            scores.append({"id": row["id"], "dataset": row["dataset"], "arm": arm, "correct": bool(correct),
                           "final": answer, "cap_hit": record["finish_reason"] == "length", "n_tokens": record["n_tokens"]})
    write_rows(folder / "scored.jsonl", scores)
    summary = {}
    for dataset in ["overall", *sorted({row["dataset"] for row in rows})]:
        subset = [row for row in rows if dataset == "overall" or dataset == row["dataset"]]
        stats = {}
        for arm in EVAL_ARMS:
            stats[arm] = {"n": len(subset), "correct": sum(marks[arm][row["id"]] for row in subset)}
            stats[arm]["accuracy_pct"] = 100 * stats[arm]["correct"] / len(subset)
        comparisons = {}
        for arm, ref in [(arm, "base") for arm in ARMS] + [("premise", "general"), ("support", "premise")]:
            gains = defaultdict(lambda: [0, 0])
            wins, losses = 0, 0
            for row in subset:
                current, earlier = marks[arm][row["id"]], marks[ref][row["id"]]
                wins += current and not earlier
                losses += earlier and not current
                gains[row["family"]][0] += current - earlier
                gains[row["family"]][1] += 1
            clusters = np.asarray(list(gains.values()))
            rng = np.random.default_rng(SEED)
            samples = []
            for _ in range(30):
                sampled = clusters[rng.integers(0, len(clusters), size=(100, len(clusters)))].sum(axis=1)
                samples.extend(100 * sampled[:, 0] / sampled[:, 1])
            comparisons[f"{arm}_minus_{ref}"] = {
                "recovered": wins, "regressed": losses, "delta_pp": 100 * (wins - losses) / len(subset),
                "image_family_ci_95_pp": np.quantile(samples, [.025, .975]).tolist(),
            }
        summary[dataset] = {"scores": stats, "comparisons": comparisons}
    write_json(folder / "results.json", summary)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("run", type=Path)
    cli.add_argument("phase", choices=("gpu-smoke", "dev", "mathvision"))
    cli.add_argument("action", choices=("generate", "grade"))
    args = cli.parse_args()
    if args.action == "grade":
        grade(args.run.resolve(), args.phase)
    else:
        asyncio.run(generate(args.run.resolve(), args.phase))
