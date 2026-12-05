"""Native Qwen Thinking SFT with completion-only labels and decoder-only LoRA."""
import argparse
from pathlib import Path

import torch
from PIL import Image
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import Dataset
from transformers import (
    AutoProcessor, Qwen3VLForConditionalGeneration, Trainer, TrainerCallback, TrainingArguments, set_seed,
)

from records import ARMS, CHECKPOINT, ROOT, SEED, messages, reasoning, target_answer
from common import digest, now, read_json, read_rows, write_json

VISION = {"shortest_edge": 602112, "longest_edge": 4014080}
MAX_LENGTH = 8192
TARGET = r"model\.language_model\.layers\.\d+\.(self_attn\.(q_proj|k_proj|v_proj|o_proj)|mlp\.(gate_proj|up_proj|down_proj))"
RANK = 16
ALPHA = 32
LORA_DROPOUT = .05
FIT_SETTINGS = {
    "learning_rate": 1e-4, "weight_decay": .01, "num_train_epochs": 1,
    "warmup_ratio": .05, "lr_scheduler_type": "cosine",
    "per_device_train_batch_size": 1, "gradient_accumulation_steps": 4, "max_grad_norm": 1.,
}


def processor():
    return AutoProcessor.from_pretrained(CHECKPOINT, local_files_only=True, size=VISION)


def templates(proc, row, arm):
    prompt = messages(row)
    prefix = proc.apply_chat_template(prompt, tokenize=False, add_generation_prompt=True)
    assistant = {"role": "assistant", "reasoning_content": reasoning(row, arm), "content": target_answer(row)}
    full = proc.apply_chat_template([*prompt, assistant], tokenize=False, add_generation_prompt=False)
    if not prefix.endswith("<think>\n") or not full.startswith(prefix):
        raise ValueError("Unexpected Qwen Thinking chat boundary")
    if full.count("<|image_pad|>") != 1 or full.count("</think>") != 1 or not full.endswith("<|im_end|>\n"):
        raise ValueError(f"Unsafe or malformed supervised chat: {row['id']}")
    return prefix, full


def encode(proc, row, arm):
    prefix, full = templates(proc, row, arm)
    with Image.open(ROOT / row["student_image"]) as image:
        inputs = proc(text=[full], images=[image.convert("RGB")], return_tensors="pt",
                      text_kwargs={"return_offsets_mapping": True, "add_special_tokens": False})
    tokens = inputs["input_ids"][0]
    grid = inputs["image_grid_thw"]
    vision_id = proc.tokenizer.convert_tokens_to_ids("<|image_pad|>")
    count = int(tokens.eq(vision_id).sum().item())
    if count == 0 or count != int(grid.prod().item()) // proc.image_processor.merge_size**2:
        raise ValueError(f"Visual grid and token count disagree: {row['id']}")
    offsets = inputs["offset_mapping"][0]
    # The processor expands a single placeholder into visual tokens before text tokenization.
    boundary = len(prefix) + (count - 1) * len("<|image_pad|>")
    end = proc.tokenizer.convert_tokens_to_ids("<|im_end|>")
    stop = int(tokens.eq(end).nonzero()[-1].item())
    labels = tokens.clone()
    labels[offsets[:, 0] < boundary] = -100
    labels[stop + 1 :] = -100
    selected = labels.ne(-100)
    if not selected[stop] or (selected & tokens.eq(vision_id)).any():
        raise ValueError(f"Invalid completion mask (image or EOS): {row['id']}")
    text = proc.tokenizer.decode(labels[selected], skip_special_tokens=False, clean_up_tokenization_spaces=False)
    if text != full[len(prefix) :].removesuffix("\n"):
        raise ValueError(f"Native mask lost or gained answer tokens: {row['id']}")
    if len(tokens) > MAX_LENGTH:
        raise ValueError(f"Sequence would truncate supervision: {row['id']} ({len(tokens)} tokens)")
    return {"input_ids": tokens, "labels": labels, "image_grid_thw": grid, "pixel_values": inputs["pixel_values"]}


def stack(items, pad_id):
    ids = pad_sequence([item["input_ids"] for item in items], batch_first=True, padding_value=pad_id)
    labels = pad_sequence([item["labels"] for item in items], batch_first=True, padding_value=-100)
    lengths = torch.tensor([len(item["input_ids"]) for item in items])
    return {"input_ids": ids, "labels": labels, "attention_mask": torch.arange(ids.shape[1]) < lengths[:, None],
            "pixel_values": torch.cat([item["pixel_values"] for item in items]),
            "image_grid_thw": torch.cat([item["image_grid_thw"] for item in items])}


class Samples(Dataset):
    def __init__(self, rows, proc, arm):
        self.rows = rows
        self.proc = proc
        self.arm = arm

    def __getitem__(self, index):
        return encode(self.proc, self.rows[index], self.arm)

    def __len__(self):
        return len(self.rows)


def independent_data(run, smoke):
    directory = run / ("smoke" if smoke else "answers")
    manifest = read_json(directory / "summary.json")
    data = directory / "reviewed.jsonl"
    if manifest["smoke"] != smoke or digest(data) != manifest["data_sha256"]:
        raise ValueError("Missing or invalid verified data manifest")
    rows = read_rows(data)
    if len(rows) != manifest["verified"] or not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Incomplete or duplicate training targets")
    if not smoke:
        dev_families = {r["family"] for r in read_rows(run / "candidates.jsonl") if r["partition"] == "dev"}
        if not dev_families or any(r["partition"] != "train" or r["family"] in dev_families for r in rows):
            raise ValueError("Independent dev families must be available and absent from training")
    return rows


class FirstGradients(TrainerCallback):
    def __init__(self, output):
        self.output = output

    def on_pre_optimizer_step(self, args, state, control, model, **kwargs):
        if state.global_step:
            return
        trained = [p for p in model.parameters() if p.requires_grad]
        gradient = [p.grad.detach().norm() for p in trained if p.grad is not None]
        if len(gradient) != len(trained):
            raise RuntimeError("Missing LoRA gradients")
        norm = torch.linalg.vector_norm(torch.stack(gradient)).item()
        if not (0 < norm < float("inf")):
            raise RuntimeError(f"LoRA gradients are invalid: {norm}")
        if args.process_index == 0:
            write_json(self.output / "first_gradients.json", {"adapter_gradient_norm": norm, "tensors": len(gradient)})


def adapt(device, dtype):
    import re
    from peft import LoraConfig, get_peft_model

    model = Qwen3VLForConditionalGeneration.from_pretrained(
        CHECKPOINT, local_files_only=True, dtype=dtype, attn_implementation="sdpa",
    ).to(device)
    names = [name for name, module in model.named_modules() if re.fullmatch(TARGET, name) and isinstance(module, torch.nn.Linear)]
    if len(names) != model.config.text_config.num_hidden_layers * 7:
        raise RuntimeError(f"LoRA target set is inconsistent with the decoder: {len(names)}")
    model.config.use_cache = False
    model.config.text_config.use_cache = False
    model = get_peft_model(model, LoraConfig(r=RANK, lora_alpha=ALPHA, lora_dropout=LORA_DROPOUT, target_modules=TARGET))
    trainable = {name: p for name, p in model.named_parameters() if p.requires_grad}
    if len(trainable) != 2 * len(names) or any(".language_model." not in k or ".lora_" not in k for k in trainable):
        raise RuntimeError("LoRA parameter scope escaped the language decoder")
    return model


def train(run, arm, phase, resume, smoke_id=None):
    smoke = phase == "cpu-smoke"
    output = run / phase / arm
    output.mkdir(parents=True, exist_ok=True)
    if (output / "complete.json").exists():
        raise ValueError(f"Already completed: {output}")
    if not smoke and not torch.cuda.is_available():
        raise RuntimeError("The GPU entry point needs a Slurm allocation")
    if not smoke and not (run / "launch.json").exists():
        raise RuntimeError("Missing frozen Slurm launch record")
    proc = processor()
    rows = independent_data(run, smoke)
    rows = [row for row in rows if row["partition"] == "train"] or (rows if smoke else [])
    if smoke_id:
        if not smoke:
            raise ValueError("Smoke item selection is only available for CPU checks")
        rows = [row for row in rows if row["id"] == smoke_id]
        if not rows:
            raise ValueError(f"CPU smoke item is absent: {smoke_id}")
    if phase != "fit":
        rows = rows[:16]
    settings = dict(FIT_SETTINGS)
    if phase != "fit":
        settings.update(gradient_accumulation_steps=1, warmup_ratio=0.)
    args = TrainingArguments(
        output_dir=str(output), seed=SEED, data_seed=SEED, use_cpu=smoke, bf16=True,
        max_steps=1 if phase != "fit" else -1, **settings,
        optim="adamw_torch" if smoke else "adamw_torch_fused", remove_unused_columns=False,
        gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False},
        ddp_find_unused_parameters=False, dataloader_num_workers=0 if smoke else 2,
        report_to=[], logging_steps=10 if phase == "fit" else 1,
        save_strategy="steps" if phase == "fit" else "no", save_steps=50, save_total_limit=3,
    )
    if not smoke and args.world_size != 8:
        raise RuntimeError(f"Expected 8 Slurm ranks; found {args.world_size}")
    set_seed(SEED)
    model = adapt(args.device, torch.bfloat16)
    if args.process_index == 0:
        write_json(output / "config.json", {"at": now(), "arm": arm, "phase": phase, "model": str(CHECKPOINT),
                                            "source_ids": [r["id"] for r in rows], "arguments": args.to_dict(),
                                            "trainable": sum(p.numel() for p in model.parameters() if p.requires_grad)})
    trainer = Trainer(model=model, args=args, train_dataset=Samples(rows, proc, arm),
                      data_collator=lambda items: stack(items, proc.tokenizer.pad_token_id),
                      callbacks=[FirstGradients(output)])
    outcome = trainer.train(resume_from_checkpoint=resume)
    trainer.save_model(str(output / "adapter"))
    if args.process_index == 0:
        saved = output / "adapter/adapter_model.safetensors"
        if not saved.exists():
            raise RuntimeError("Adapter save did not produce weights")
        if phase != "fit" and not (output / "first_gradients.json").exists():
            raise RuntimeError("No backward pass verified for this arm")
        from safetensors import safe_open
        with safe_open(saved, framework="pt", device="cpu") as reader:
            updated = any(reader.get_tensor(key).count_nonzero().item() for key in reader.keys() if ".lora_B." in key)
        if not updated:
            raise RuntimeError("Adapter weights stayed at their zero-initialized state")
        write_json(output / "complete.json", {"at": now(), "steps": outcome.global_step,
                                              "metrics": outcome.metrics, "adapter_sha256": digest(saved)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("phase", choices=("cpu-smoke", "gpu-smoke", "fit"))
    parser.add_argument("--resume")
    parser.add_argument("--smoke-id")
    args = parser.parse_args()
    train(args.run.resolve(), args.arm, args.phase, args.resume, args.smoke_id)
