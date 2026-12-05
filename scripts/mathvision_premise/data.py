"""Prepare the canonical Qwen inputs and matching lmms-eval test labels."""
import ast
import base64
import csv
import hashlib
import io
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image

DATA = Path("/data/research/datasets/MathLLMs___MathVision/2837ddb3f13abaf6b3997c12d80753e5470bd46a")
MODEL = Path("/data/research/models/Qwen3-VL-4B-Thinking")
SIZE = 3040


def read_test():
    rows = pq.read_table(DATA / "test.parquet", columns=["id", "question", "answer", "options", "subject"]).to_pylist()
    indexed = {row["id"]: row for row in rows}
    if len(rows) != SIZE or set(indexed) != {str(i) for i in range(1, SIZE + 1)}:
        raise ValueError("Unexpected full MathVision test IDs")
    return indexed


def prepare(output):
    import json

    tsv = DATA / "MathVision.tsv"
    if hashlib.md5(tsv.read_bytes()).hexdigest() != "93f6de14f7916e598aa1b7165589831e":
        raise ValueError("Canonical MathVision TSV hash mismatch")
    if hashlib.sha256((DATA / "test.parquet").read_bytes()).hexdigest() != "bcb3078a77bd6ee0e4e22135d53b9a48604fcd1b62dec69e279e812ba4dd7d37":
        raise ValueError("MathVision test parquet hash mismatch")
    gold = read_test()
    csv.field_size_limit(50_000_000)
    with tsv.open(newline="") as handle:
        entries = {r["index"]: r for r in csv.DictReader(handle, delimiter="\t")}
    if set(entries) != set(gold):
        raise ValueError("TSV and lmms-eval test IDs differ")
    output.mkdir(parents=True, exist_ok=True)
    images = output / "images"
    images.mkdir(exist_ok=True)
    items = []
    label_differences = []
    for key, row in entries.items():
        if ast.literal_eval(row["choices"]) != gold[key]["options"]:
            raise ValueError(f"Choice mismatch for item {key}")
        if row["answer"].strip() != gold[key]["answer"].strip():
            label_differences.append(key)
        source = entries.get(row["image"], row)["image"]
        encoded = ast.literal_eval(source) if source.startswith("[") else [source]
        paths = []
        for index, blob in enumerate(encoded):
            raw = base64.b64decode(blob)
            with Image.open(io.BytesIO(raw)) as image:
                name = f"{key}_{index}.jpg"
                image.convert("RGB").save(images / name)
                paths.append(f"images/{name}")
        items.append({"id": key, "prompt": row["question"], "images": paths})
    (output / "inputs.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    (output / "label_differences.json").write_text(json.dumps(label_differences), encoding="utf-8")


if __name__ == "__main__":
    import sys

    prepare(Path(sys.argv[1]))
