import argparse
from pathlib import Path
import random

from transformers import AutoProcessor

from label import DATA_COUNTS, EVIDENCE_TASK, file_sha, inventory_path, read_json, read_rows


def verify(output, mode):
    directory = output / ("training" if mode == "full" else "smoke")
    inventory = {row["id"]: row for row in read_rows(inventory_path(output, mode == "smoke"))}
    audit = {row["id"]: row for row in read_rows(directory / "audit.jsonl")}
    summary = read_json(directory / "summary.json")
    first = read_rows(directory / "premise.en.jsonl")
    second = read_rows(directory / "premise_support.en.jsonl")
    accepted = {key for key, row in audit.items() if row["decision"] == "accepted"}
    assert len(audit) == summary["all_rows"]
    assert len(first) == len(second) == len(accepted) == summary["accepted"] > 0
    assert {row["id"] for row in first} == accepted
    if mode == "full":
        assert audit.keys() == inventory.keys() and len(audit) == sum(DATA_COUNTS.values())
    checked_images = set()
    for plain, supported in zip(first, second, strict=True):
        key = plain["id"]
        assert key == supported["id"]
        source = inventory[key]
        receipt = audit[key]
        image = source["student_image"]
        assert not source["mathvision_matching_image"]
        view = plain["messages"][0]
        assert view == supported["messages"][0]
        assert view["role"] == "user"
        assert view["content"][0] == {"type": "image", "image": image}
        assert view["content"][1]["text"] == (
            "\n".join([source["question"], *source["choices"]]) + "\n\n" + EVIDENCE_TASK
        )
        if image not in checked_images:
            assert file_sha(Path(image)) == source["student_image_sha256"]
            checked_images.add(image)
        assert Path(source["image"]).is_file()
        premise = receipt["label"]["visual_premise"].strip()
        support = receipt["label"]["visual_support"].strip()
        expected = premise
        if receipt["review"]["support_quality"] == "adds_cue" and support:
            expected += " " + support
        for row, target in ((plain, premise), (supported, expected)):
            assert set(row) == {"id", "messages"}
            assert row["messages"][1] == {"role": "assistant", "content": [{"type": "text", "text": target}]}

    processor = AutoProcessor.from_pretrained(
        "/data/research/models/Qwen3-VL-4B-Thinking", local_files_only=True,
    )
    for row in first + second:
        messages = row["messages"]
        text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
        assert text.count("<|image_pad|>") == 1
        assert "<think>\n\n</think>" in text
        assert text.endswith(messages[1]["content"][0]["text"] + "<|im_end|>\n")
    rng = random.Random(61)
    sample = rng.sample(first, min(len(first), 3)) + rng.sample(second, min(len(second), 3))
    for row in sample:
        tensors = processor.apply_chat_template(
            row["messages"], tokenize=True, return_dict=True, return_tensors="pt",
            add_generation_prompt=False,
        )
        assert tensors["image_grid_thw"].shape == (1, 3)
        assert tensors["pixel_values"].shape[0] > 0
        assert tensors["input_ids"].shape[0] == 1
    print(f"Verified {len(audit)} adjudicated IDs, {len(first)} paired exports, "
          f"{len(checked_images)} student images, and {len(sample)} Qwen multimodal tensor loads.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("mode", choices=("smoke", "full"))
    args = parser.parse_args()
    verify(args.out, args.mode)
