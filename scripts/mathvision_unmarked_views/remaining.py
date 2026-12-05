"""Redistribute unfinished items while preserving every archived generation byte."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from rendering import ARMS, CAP, SEEDS


def read_rows(path):
    with path.open("rb") as stream:
        for line in stream:
            if not line.endswith(b"\n"):
                raise ValueError(f"Truncated receipt in {path}")
            data = json.loads(line)
            arm = data["arm"]
            if data["seed"] != SEEDS[arm] or data["cap"] != CAP:
                raise ValueError(f"Changed decoding settings in {path}")
            yield (data["id"], arm), line


def signature(path):
    with path.open("rb") as stream:
        return sha256_file(stream)


def sha256_file(stream):
    hasher = sha256()
    for block in iter(lambda: stream.read(2**20), b""):
        hasher.update(block)
    return hasher.hexdigest()


def prepare(run, recovery):
    inputs = json.loads((run / "inputs.json").read_text())
    expected = {x["id"] for x in inputs}
    seen = defaultdict(dict)
    original = {}
    for path in sorted((run / "full").glob("rank-*.jsonl")):
        original[path.name] = signature(path)
        for (item, arm), line in read_rows(path):
            if item not in expected or arm in seen[item]:
                raise ValueError(f"Unknown or duplicate archived receipt: {item}/{arm}")
            seen[item][arm] = line
    remaining = {x["id"]: [arm for arm in ARMS if arm not in seen[x["id"]]] for x in inputs if len(seen[x["id"]]) < len(ARMS)}
    if not remaining:
        raise ValueError("No unfinished items remain")
    # Reduce per-device skew by assigning the items with the most missing arms first.
    subset = sorted((x for x in inputs if x["id"] in remaining), key=lambda x: -len(remaining[x["id"]]))
    staged = recovery / "staged"
    (staged / "full").mkdir(parents=True, exist_ok=False)
    (staged / "images").symlink_to((run / "images").resolve(), target_is_directory=True)
    (staged / "inputs.json").write_text(json.dumps(subset, ensure_ascii=False) + "\n")
    for rank in range(8):
        with (staged / "full" / f"rank-{rank}.jsonl").open("wb") as stream:
            for item in subset[rank::8]:
                for raw in seen[item["id"]].values():
                    stream.write(raw)
    manifest = {
        "original_sha256": original,
        "staged_initial_sha256": {p.name:signature(p) for p in (staged / "full").glob("rank-*.jsonl")},
        "missing": remaining,
        "received": sum(map(len, seen.values())),
        "remaining": sum(map(len, remaining.values())),
        "active_items": len(subset),
        "input_sha256": signature(staged / "inputs.json"),
    }
    (recovery / "handoff.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Staged {manifest['remaining']} missing generations for {manifest['active_items']} items, after {manifest['received']} archived generations.")


def publish(run, recovery):
    manifest = json.loads((recovery / "handoff.json").read_text())
    for name, checksum in manifest["original_sha256"].items():
        if signature(run / "full" / name) != checksum:
            raise ValueError(f"Archived receipt changed: {name}")
    staged = recovery / "staged"
    ordered = json.loads((staged / "inputs.json").read_text())
    expected = {(item, arm) for item, arms in manifest["missing"].items() for arm in arms}
    chunks = []
    observed = set()
    for rank in range(8):
        assigned = {x["id"] for x in ordered[rank::8]}
        paths = staged / "full" / f"rank-{rank}.jsonl"
        previous = sha256()
        new = {}
        for key, line in read_rows(paths):
            if key[0] not in assigned:
                raise ValueError(f"Receipt saved under wrong rank: {key}")
            if key in expected:
                if key in observed:
                    raise ValueError(f"Duplicate new receipt: {key}")
                observed.add(key)
                new[key] = line
            else:
                previous.update(line)
        if previous.hexdigest() != manifest["staged_initial_sha256"][paths.name]:
            raise ValueError(f"The staged prior outputs changed: {paths}")
        chunks.append(b"".join(new.values()))
    if observed != expected:
        raise ValueError(f"Missing {len(expected - observed)} recovery receipts")
    for rank, chunk in enumerate(chunks):
        output = run / "full" / f"rank-recovery-{rank}.jsonl"
        if output.exists():
            if output.read_bytes() != chunk:
                raise ValueError(f"Existing publication differs: {output}")
        else:
            temp = output.with_suffix(".tmp")
            temp.write_bytes(chunk)
            temp.replace(output)
    (recovery / "published.json").write_text(json.dumps({"preserved":manifest["received"], "appended":len(observed)}) + "\n")
    print(f"Preserved {manifest['received']} archived outputs. Published {len(observed)} unique extra outputs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("prepare", "publish"))
    parser.add_argument("run", type=Path)
    parser.add_argument("recovery", type=Path)
    args = parser.parse_args()
    {"prepare": prepare, "publish": publish}[args.operation](args.run, args.recovery)
