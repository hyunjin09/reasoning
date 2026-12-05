"""Check native template/labels throughout the training population and load representative tensors."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from PIL import Image

from records import ARMS, CHECKPOINT, REVISION, ROOT
from common import digest, now, read_json, write_json
from train import MAX_LENGTH, encode, independent_data, processor, templates

WEIGHTS_SHA256 = "d889ae8b5bffcfce115bc64e47601b1e90ce44b1d9f40ed78e620fd22417d888"


def verify(run, phase):
    from transformers.models.qwen2_vl.image_processing_qwen2_vl import smart_resize

    smoke = phase == "smoke"
    rows = independent_data(run, smoke)
    proc = processor()
    ip = proc.image_processor
    dimensions = {}
    total = defaultdict(int)
    longest = {arm: (0, None) for arm in ARMS}
    examples = {}
    for row in rows:
        path = ROOT / row["student_image"]
        if path not in dimensions:
            with Image.open(path) as image:
                width, height = image.size
            h, w = smart_resize(height=height, width=width, factor=ip.patch_size * ip.merge_size,
                                min_pixels=ip.size["shortest_edge"], max_pixels=ip.size["longest_edge"])
            dimensions[path] = h * w // (ip.patch_size * ip.merge_size)**2
        for arm in ARMS:
            prefix, full = templates(proc, row, arm)
            encoded = proc.tokenizer(full, add_special_tokens=False, return_offsets_mapping=True)
            expected_text = full[len(prefix) :].removesuffix("\n")
            selected = [token for token, (start, _) in zip(encoded.input_ids, encoded.offset_mapping)
                        if len(prefix) <= start < len(full) - 1]
            decoded = proc.tokenizer.decode(selected, skip_special_tokens=False, clean_up_tokenization_spaces=False)
            if decoded != expected_text:
                raise ValueError(f"Native mask mismatch for {row['id']} {arm}")
            length = len(encoded.input_ids) + dimensions[path] - 1
            if not selected:
                raise ValueError(f"Invalid supervised text: {row['id']}")
            if length > MAX_LENGTH:
                raise ValueError(f"Training cap too short: {row['id']}, {length} tokens")
            total[arm] += len(selected)
            if length > longest[arm][0]:
                longest[arm] = (length, row["id"])
                examples[arm] = row

    full_tensors = {}
    for arm in ARMS:
        row = examples[arm]
        actual = encode(proc, row, arm)
        if len(actual["input_ids"]) != longest[arm][0]:
            raise ValueError("Token count estimate differs from actual loader")
        full_tensors[arm] = {"id": row["id"], "pixel_tensor": list(actual["pixel_values"].shape),
                             "sequence_length": len(actual["input_ids"])}

    weights = CHECKPOINT / "model.safetensors"
    actual_hash = digest(weights)
    if actual_hash != WEIGHTS_SHA256:
        raise ValueError("Downloaded 2B checkpoint differs from its official weight hash")
    sub = run / ("smoke" if smoke else "answers")
    sources = {name: digest(Path(__file__).with_name(name)) for name in ("train.py", "records.py")}
    write_json(sub / "verified_loader.json", {"at": now(), "phase": phase, "rows": len(rows),
               "shared_data_sha256": digest(sub / "reviewed.jsonl"), "checkpoint_revision": REVISION,
               "checkpoint_sha256": actual_hash, "render_code_sha256": sources,
               "max_encoded_length": longest, "supervised_tokens": dict(total), "full_tensor_loads": full_tensors,
               "same_source_order_sha256": sha256("\n".join(row["id"] for row in rows).encode()).hexdigest()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", choices=("smoke", "full"))
    args = parser.parse_args()
    verify(args.run.resolve(), args.phase)
