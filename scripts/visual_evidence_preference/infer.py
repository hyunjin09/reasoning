"""Frozen Qwen tri-condition diagnostic. One Slurm worker per GPU."""
import argparse
import asyncio
from hashlib import sha256
import os
from pathlib import Path

from common import MODEL_DIR, ROOT, read_json, write_json

VISION_BOUNDS = {"min_pixels": 602112,"max_pixels":4014080}
FREE_CAP = 40960
SEED = 42
IN_FLIGHT = 48


def evidence_key(id_, request):
    return id_, request["arm"], request["pair_id"]


def artifact(run, id_, request):
    key = "|".join(evidence_key(id_,request))
    return run/"gpu"/f"{sha256(key.encode()).hexdigest()}.json"


def prompt_id(request):
    return sha256(request["text"].encode()).hexdigest()


def read_or_expect(run, item, request):
    path = artifact(run,item["id"],request)
    if not path.exists():
        return None
    row = read_json(path)
    if (row["id"],row["arm"],row["pair_id"]) != evidence_key(item["id"],request):
        raise ValueError(f"Unexpected response key in {path}")
    if row["prompt_sha256"] != prompt_id(request):
        raise ValueError(f"Request changed on resume: {path}")
    arm = request["arm"]
    if arm=="text_only":
        if row["visual_tokens"]!=0:
            raise ValueError(f"Text-only response used image tokens: {path}")
    elif row["visual_tokens"] <= 0:
        raise ValueError(f"Visual response lacked image tokens: {path}")
    if arm!="free" and (row["choice"] not in ("A","B") or row["n_tokens"]!=1):
        raise ValueError(f"Invalid constrained preference answer: {path}")
    return row


def worklist(run, phase):
    items = read_json(run/"diagnostics/requests.json")
    if phase=="smoke":
        keys = set(read_json(run/"diagnostics/smoke_ids.json"))
        items = [i for i in items if i["id"] in keys]
        if len(items)!=16:
            raise ValueError("Smoke must cover sixteen previously frozen IDs")
    return items


async def infer(run, phase):
    import torch
    from transformers import AutoProcessor
    from qwen_vl_utils import process_vision_info
    from vllm import AsyncEngineArgs, SamplingParams
    from vllm.sampling_params import RequestOutputKind
    from vllm.v1.engine.async_llm import AsyncLLM

    rank = int(os.environ["SLURM_PROCID"])
    size = int(os.environ["SLURM_NTASKS"])
    if torch.cuda.device_count()!=1:
        raise RuntimeError("Each Slurm task requires exactly one visible GPU")
    torch.set_num_threads(1)
    items = worklist(run,phase)[rank::size]
    todo = [(i,a) for i in items for a in i["requests"] if read_or_expect(run,i,a) is None]
    if not todo:
        print(f"Rank {rank}: complete checkpoint, no remaining generations",flush=True)
        return
    processor = AutoProcessor.from_pretrained(MODEL_DIR,trust_remote_code=True)
    tokenizer = processor.tokenizer
    vision_pad = tokenizer.convert_tokens_to_ids("<|image_pad|>")
    letters = {}
    for letter in "AB":
        encoded = tokenizer.encode(letter,add_special_tokens=False)
        if len(encoded)!=1 or tokenizer.decode(encoded)!=letter:
            raise RuntimeError(f"{letter} does not roundtrip as a single token")
        letters[encoded[0]]=letter
    engine = AsyncLLM.from_engine_args(AsyncEngineArgs(
        model=str(MODEL_DIR),trust_remote_code=True,tensor_parallel_size=1,dtype="bfloat16",
        gpu_memory_utilization=.90,max_model_len=49152,max_num_seqs=IN_FLIGHT,max_num_batched_tokens=8192,
        enable_prefix_caching=True,limit_mm_per_prompt={"image":1,"video":0},seed=SEED,
    ))
    free_sampling = SamplingParams(
        temperature=1.,top_k=20,top_p=.95,max_tokens=FREE_CAP,seed=SEED,
        output_kind=RequestOutputKind.FINAL_ONLY,
    )
    choice_sampling = SamplingParams(
        temperature=0.,max_tokens=1,allowed_token_ids=list(letters),logprobs=2,seed=SEED,
        output_kind=RequestOutputKind.FINAL_ONLY,
    )
    queue = asyncio.Queue()
    for job in todo:
        queue.put_nowait(job)
    count = 0

    def prepare(item, request):
        visual = request["arm"]!="text_only"
        parts = [{"type":"text","text":request["text"]}]
        if visual:
            image_path = str(ROOT/item["student_image"])
            parts.insert(0,{"type":"image","image":image_path,**VISION_BOUNDS})
        messages = [{"role":"user","content":parts}]
        prompt = processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        payload = {"prompt":prompt}
        if visual:
            images,_ = process_vision_info(messages,image_patch_size=processor.image_processor.patch_size)
            payload["multi_modal_data"]={"image":images}
        return payload

    async def consume():
        nonlocal count
        while not queue.empty():
            item,request = queue.get_nowait()
            free = request["arm"]=="free"
            payload=await asyncio.to_thread(prepare,item,request)
            if not free:
                if not payload["prompt"].rstrip().endswith("<think>"):
                    raise ValueError("Thinking prefix changed; preference readout cannot close it safely")
                payload["prompt"] += "\n</think>\n\n"
            key = "|".join(evidence_key(item["id"],request))
            end = None
            async for reply in engine.generate(payload, free_sampling if free else choice_sampling, key):
                end = reply
            if end is None or not end.finished or len(end.outputs)!=1:
                raise RuntimeError(f"Unfinished request {key}")
            generation = end.outputs[0]
            tokens = generation.token_ids
            choice = None if free else letters[tokens[0]] if len(tokens)==1 else None
            score = None if free or not generation.logprobs else {
                letters[t]:v.logprob for t,v in generation.logprobs[0].items() if t in letters
            }
            out = {"id":item["id"],"arm":request["arm"],"pair_id":request["pair_id"],"prompt_sha256":prompt_id(request),
                   "raw":generation.text,"choice":choice,"n_tokens":len(tokens),"finish_reason":generation.finish_reason,
                   "prompt_tokens":len(end.prompt_token_ids),"visual_tokens":end.prompt_token_ids.count(vision_pad),
                   "choice_logprobs":score,"seed":SEED}
            write_json(artifact(run,item["id"],request),out)
            read_or_expect(run,item,request)
            count += 1
            if count % 20 == 0:
                print(f"rank={rank} phase={phase} newly_completed={count}/{len(todo)}",flush=True)
    try:
        async with asyncio.TaskGroup() as group:
            for _ in range(min(IN_FLIGHT,len(todo))):
                group.create_task(consume())
        print(f"rank={rank} phase={phase} verified_new={count}",flush=True)
    finally:
        engine.shutdown()


def verify(run,phase):
    from collections import Counter
    items = worklist(run,phase)
    counts=Counter()
    for row in items:
        for request in row["requests"]:
            saved = read_or_expect(run,row,request)
            if not saved:
                raise ValueError(f"Missing request {evidence_key(row['id'],request)}")
            counts[saved["arm"]]+=1
    if phase=="smoke" and (counts["free"]!=16 or counts["with_image"]<4):
        raise ValueError(f"Insufficient smoke arm coverage: {counts}")
    if counts["with_image"]!=counts["text_only"]:
        raise ValueError("Matched comparison arms lost rows")
    if phase=="full" and len(list((run/"gpu").glob("*.json")))!=sum(counts.values()):
        raise ValueError("GPU receipts contain extra requests under the frozen plan")
    write_json(run/f"diagnostics/{phase}_receipt.json",{"items":len(items),"arms":counts})
    print(f"Verified {len(items)} diagnostic IDs, arms {dict(counts)}",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("phase",choices=("smoke","full"))
    p.add_argument("--verify",action="store_true")
    a=p.parse_args()
    if a.verify: verify(a.run,a.phase)
    else: asyncio.run(infer(a.run,a.phase))
