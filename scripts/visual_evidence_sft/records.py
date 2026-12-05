"""Freeze shared items and render only the requested training supervision."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import random
import re
from pathlib import Path
import sys
import unicodedata

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "visual_evidence_preference"))
from common import ROOT, SOURCE as LABEL_DELIVERY, canonical, digest, indexed, now, read_rows, write_json, write_rows

ARMS = ("general", "premise", "support")
SEED = 42
CHECKPOINT = Path("/data/research/models/Qwen3-VL-2B-Thinking")
REVISION = "33e0ad94c327808ebc7d3bbc97e78e600f1eeecd"
DIAGNOSTIC = ROOT / "runs/visual_evidence_preference_20261203_v4"
SOURCE = DIAGNOSTIC / "source.jsonl"
SOURCE_PROMPT = r"Solve the problem. Put your final answer in \boxed{}."


def normalized_question(question):
    text = unicodedata.normalize("NFKC", question).casefold()
    return " ".join(re.findall(r"[\w]+|[<>+=−-]", text.replace("<image>", "")))


def unsafe(text):
    return any(x in text for x in ("<think>", "</think>", "<|", "\x00", "\r"))


def target_answer(row):
    answer = row["official_answer"].strip()
    if row["choices"]:
        if answer not in [choice.split(".", 1)[0] for choice in row["choices"]]:
            raise ValueError(f"Invalid choice key: {answer}")
    else:
        answer = strip_tex_delimiters(answer)
    if not answer or unsafe(answer) or "\n" in answer or r"\boxed" in answer:
        raise ValueError("Unsupported gold format")
    depth = 0
    for char in answer:
        depth += (char == "{") - (char == "}")
        if depth < 0:
            raise ValueError("Unbalanced answer braces")
    if depth:
        raise ValueError("Unbalanced answer braces")
    return r"\boxed{" + answer + "}"


def strip_tex_delimiters(text):
    dollars = r"(?<!\\)\$"
    if len(re.findall(dollars, text)) % 2 == 0:
        text = re.sub(dollars, "", text)
    else:
        text = re.sub(dollars, lambda _: r"\$", text)
    for delimiter in (r"\(", r"\)", r"\[", r"\]"):
        text = text.replace(delimiter, "")
    return text.strip()


def messages(row):
    text = "\n".join([row["question"], *row["choices"], "", SOURCE_PROMPT])
    if unsafe(text):
        raise ValueError(f"Chat marker in original text: {row['id']}")
    return [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": text}]}]


def reasoning(row, arm):
    if arm not in ARMS:
        raise ValueError(arm)
    parts = []
    if arm != "general":
        parts.append(row["visual_premise"])
    if arm == "support":
        parts.append(row["visual_support"])
    parts.append(row["math"])
    if any(not text.strip() or unsafe(text) or r"\boxed" in text for text in parts):
        raise ValueError(f"Invalid completion block ({arm})")
    return "\n\n".join(parts)


def family_splits(rows, dev_fraction, seed):
    """Combine original hashes, prepared-file hashes, and normalized image pixels transitively."""
    families = {}
    by_asset = {}

    def find(key):
        while families[key] != key:
            key = families[key]
        return key

    for row in sorted(rows, key=lambda item: item["id"]):
        key = row["id"]
        families[key] = key
        for asset in {row["image_sha256"], row["student_image_sha256"], row["pixels"]}:
            other = by_asset.setdefault(asset, key)
            a, b = sorted((find(key), find(other)))
            families[b] = a

    groups = defaultdict(list)
    for row in sorted(rows, key=lambda item: item["id"]):
        groups[find(row["id"])].append(row)
    by_dataset = defaultdict(list)
    for key, group in sorted(groups.items()):
        by_dataset[group[0]["dataset"]].append(key)

    assignments = {}
    for dataset, keys in sorted(by_dataset.items()):
        random.Random(f"{seed}:{dataset}").shuffle(keys)
        target = round(dev_fraction * sum(len(groups[key]) for key in keys))
        count = 0
        for key in keys:
            partition = "dev" if count < target else "train"
            for row in groups[key]:
                assignments[row["id"]] = (key, partition)
            if partition == "dev":
                count += len(groups[key])
    return assignments


@lru_cache(maxsize=None)
def pixels(path):
    with Image.open(ROOT / path) as image:
        reduced = image.convert("RGB").resize((192, 192), Image.Resampling.LANCZOS)
        return sha256(reduced.tobytes()).hexdigest()


def freeze(run):
    import pyarrow.parquet as pq

    target = run / "candidates.jsonl"
    if target.exists():
        raise ValueError("The SFT population is already frozen")
    benchmark, = Path("/data/research/datasets/MathLLMs___MathVision").glob("*/test.parquet")
    footprint = {normalized_question(row["question"]): row["id"]
                 for row in pq.read_table(benchmark, columns=["id", "question"]).to_pylist()}
    rows = sorted(read_rows(SOURCE), key=lambda row: row["id"])
    simple_path = LABEL_DELIVERY / "training/premise.en.jsonl"
    support_path = LABEL_DELIVERY / "training/premise_support.en.jsonl"
    simple = indexed(read_rows(simple_path))
    support = indexed(read_rows(support_path))
    if simple.keys() != support.keys():
        raise ValueError("Evidence deliveries disagree on IDs")
    support_rows = [row for row in rows if row["id"] in support and support[row["id"]] != simple[row["id"]]]
    if len(support_rows) != 4003:
        raise ValueError("Unexpected number of independently verified supports")
    coverage = []
    candidates = []
    seen = {}
    for row in support_rows:
        text = support[row["id"]]["messages"][1]["content"][0]["text"]
        if row["decision"] != "accepted" or text != " ".join((row["visual_premise"], row["visual_support"])):
            raise ValueError(f"Vetted support does not match source: {row['id']}")
        key = normalized_question(row["question"])
        status = None
        if row["mathvision_matching_image"]:
            status = "MathVision image match"
        elif key in footprint and len(key.split()) >= 12 and len(key) >= 60:
            status = "distinctive exact MathVision question match"
        else:
            try:
                target_answer(row)
                messages(row)
            except ValueError:
                status = "unsupported source format"
        if status:
            coverage.append({"id": row["id"], "dataset": row["dataset"], "status": status})
            continue
        row["pixels"] = pixels(row["review_view"])
        exact = (row["pixels"], key, tuple(canonical(x) for x in row["choices"]))
        same = seen.setdefault(exact, [])
        same.append(row)

    for duplicates in seen.values():
        conflicting = len({canonical(row["official_answer"]) for row in duplicates}) > 1
        for index, row in enumerate(duplicates):
            if conflicting or index:
                status = "conflicting duplicate key" if conflicting else "duplicate image and question"
                coverage.append({"id": row["id"], "dataset": row["dataset"], "status": status})
            else:
                candidates.append(row)
    partitions = family_splits(candidates, .10, SEED)
    for row in candidates:
        row["family"], row["partition"] = partitions[row["id"]]
        coverage.append({"id": row["id"], "dataset": row["dataset"], "status": row["partition"]})
    write_rows(target, sorted(candidates, key=lambda row: row["id"]))
    write_rows(run / "source_coverage.jsonl", sorted(coverage, key=lambda row: row["id"]))
    summary = {"at": now(), "source": str(SOURCE), "source_sha256": digest(SOURCE), "mathvision": str(benchmark),
               "label_exports": {str(path): digest(path) for path in (simple_path, support_path)},
               "mathvision_sha256": digest(benchmark), "candidates_sha256": digest(target),
               "by_dataset": {dataset: Counter(row["status"] for row in coverage if row["dataset"] == dataset)
                              for dataset in ("geometry3k", "mathbook")}}
    write_json(run / "frozen_data.json", summary)
    print(summary, flush=True)
