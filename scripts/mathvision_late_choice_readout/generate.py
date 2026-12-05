"""Force one official choice token from the source and an earlier calculation."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from vllm import SamplingParams
from vllm.sampling_params import RequestOutputKind

from base_worker import Worker
from prepare import ARMS


LETTERS = "ABCDE"
CONCURRENCY = 8
INSTRUCTION = """

A previous calculation for this problem is below. It may contain wrong diagram assignments or an incorrect value. Use the original image and question to interpret this calculation. If it does not agree with the numeric options, use the depicted relations to choose the supported option. Give just the option letter A, B, C, D, or E.
"""


class TerminalWorker(Worker):
    def __init__(self, path, rank, phase):
        super().__init__(path,rank,CONCURRENCY,phase)
        tokenizer = self.processor.tokenizer
        labels = [tokenizer.encode(" "+a,add_special_tokens=False) for a in LETTERS]
        if not all(len(t)==1 for t in labels) or len({t[0] for t in labels})!=len(LETTERS):
            raise ValueError("Expected exactly five distinct one-token options")
        self.labels = {t[0]:a for a,t in zip(LETTERS,labels,strict=True)}
        self.image_token = tokenizer.convert_tokens_to_ids("<|image_pad|>")
        self.params = SamplingParams(temperature=0.0,max_tokens=1,allowed_token_ids=list(self.labels),output_kind=RequestOutputKind.FINAL_ONLY)

    async def choose(self, image_input, prior, request):
        messages,images = image_input
        content = messages[0]["content"]
        text = content[-1]["text"] + INSTRUCTION + "\n<calculation>\n" + prior + "\n</calculation>"
        active = [{"role":"user","content":[*content[:-1],{"type":"text","text":text}]}]
        prompt = self.processor.apply_chat_template(active,tokenize=False,add_generation_prompt=True)+"\n</think>\n\nAnswer:"
        final = None
        async for result in self.engine.generate({"prompt":prompt,"multi_modal_data":{"image":images}},self.params,request):
            final = result
        if final is None or not final.finished or len(final.outputs)!=1:
            raise RuntimeError(f"Incomplete terminal answer {request}")
        tokens = final.outputs[0].token_ids
        if len(tokens)!=1 or tokens[0] not in self.labels:
            raise ValueError(f"Invalid forced option {request}")
        return {"letter":self.labels[tokens[0]],"tokens":len(tokens),"visual_tokens":final.prompt_token_ids.count(self.image_token),
                "prompt_tokens":len(final.prompt_token_ids)}


async def main(run, phase):
    rank,world = int(os.environ["SLURM_PROCID"]),int(os.environ["SLURM_NTASKS"])
    inputs = {x["id"]:x for x in json.loads((run/"inputs.json").read_text())}
    traces = json.loads((run/"traces.json").read_text())
    ids = json.loads((run/("smoke_ids.json" if phase=="smoke" else "eligible.json")).read_text())
    path = run/phase/f"rank-{rank}.jsonl"
    seen = set()
    if path.exists():
        for line in path.open():
            key = json.loads(line)["id"]
            if key in seen:
                raise ValueError(f"Duplicate readout {key}")
            seen.add(key)
    queue = asyncio.Queue()
    for key in ids[rank::world]:
        if key not in seen:
            queue.put_nowait(key)
    if not queue.qsize():
        return
    worker = TerminalWorker(run/phase,rank,phase)

    async def consume():
        while not queue.empty():
            key = queue.get_nowait()
            image_input = await asyncio.to_thread(worker.prepare_image,inputs[key])
            outputs = await asyncio.gather(*(worker.choose(image_input,traces[key][a]["trace"],f"late-option:{key}:{a}") for a in ARMS))
            with path.open("a") as stream:
                stream.write(json.dumps({"id":key,"arms":dict(zip(ARMS,outputs,strict=True))})+"\n")

    try:
        await asyncio.gather(*(consume() for _ in range(min(queue.qsize(),CONCURRENCY//len(ARMS)))))
    finally:
        worker.engine.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("phase",choices=("smoke","full"))
    args = parser.parse_args()
    asyncio.run(main(args.run,args.phase))
