"""List the frozen visual-evidence datasets and their referenced images for rsync."""
import argparse
from pathlib import Path

from records import ROOT
from common import digest, read_json, read_rows, write_json

LABELS = Path("outputs/visual_evidence_full_20261203/delivery/training")
PREFERENCE = Path("runs/visual_evidence_preference_20261205_reaudit_v5")
ORIGINAL = Path("runs/visual_evidence_preference_20261203_v4")
SFT = Path("runs/visual_evidence_sft_20261205")
MATHVISION = Path("runs/mathvision_premise_20261122_v2")


def build(directory, include_mathvision):
    if directory.parent != ROOT / "runs":
        raise ValueError("Write transfer receipts to a new directory under the repository's runs/")
    delivery = PREFERENCE / "delivery"
    diagnostics = PREFERENCE / "diagnostics"
    label_summary = read_json(ROOT / LABELS / "summary.json")
    preference_receipt = read_json(ROOT / delivery / "verification.json")
    frozen = read_json(ROOT / SFT / "frozen_data.json")
    paths = set()
    hashes = {}

    def add(path, expected=None):
        path = Path(path)
        if path.is_absolute() or ".." in path.parts or "\n" in str(path) or not str(path).isascii():
            raise ValueError(f"Invalid repository-relative transfer path: {path}")
        full = ROOT / path
        if not full.is_file() or full.resolve() != full:
            raise ValueError(f"Missing or symlinked transfer artifact: {path}")
        paths.add(path)
        if expected:
            if path not in hashes:
                hashes[path] = digest(full)
            if hashes[path] != expected:
                raise ValueError(f"Hash differs from the frozen receipt: {path}")

    for base, names in (
        (LABELS, ("label_pairs.en.jsonl", "summary.json", "verification.txt", "audit.jsonl", "exceptions.jsonl")),
        (delivery, ("added.en.jsonl", "added_verified_pairs.jsonl", "coverage.jsonl", "new_pair_loader_checks.json",
                    "summary.json", "verification.json", "verified_pairs.jsonl")),
        (diagnostics, ("summary.json", "audit_verification.json", "item_audit.jsonl", "expansion_plan.json")),
        (ORIGINAL / "diagnostics", ("full_receipt.json", "summary.json", "pair_outcomes.jsonl")),
        (SFT, ("frozen_data.json", "source_coverage.jsonl", "answers/summary.json", "answers/verified_loader.json",
               "smoke/summary.json", "smoke/verified_loader.json")),
        (MATHVISION, ("inputs.json",)),
    ):
        for name in names:
            add(base / name)

    for filename in ("premise.en.jsonl", "premise_support.en.jsonl"):
        label_path = LABELS / filename
        [expected] = [value for key, value in frozen["label_exports"].items() if Path(key).name == filename]
        add(label_path, expected)
        rows = read_rows(ROOT / label_path)
        if len(rows) != label_summary["accepted"]:
            raise ValueError(f"Unexpected label coverage in {filename}")
        for row in rows:
            for content in row["messages"][0]["content"]:
                if content["type"] == "image":
                    add(content["image"])

    for row in read_rows(ROOT / LABELS / "label_pairs.en.jsonl"):
        add(row["image"], row["image_sha256"])
        add(row["student_image"], row["student_image_sha256"])

    preference_path = delivery / "train.en.jsonl"
    add(preference_path, preference_receipt["sha256"])
    rows = read_rows(ROOT / preference_path)
    if len(rows) != preference_receipt["total_pairs"]:
        raise ValueError("Unexpected preference coverage")
    for row in rows:
        for content in row["prompt"][0]["content"]:
            if content["type"] == "image":
                add(content["image"])

    for relative, expected in (
        ("candidates.jsonl", frozen["candidates_sha256"]),
        ("answers/reviewed.jsonl", read_json(ROOT / SFT / "answers/verified_loader.json")["shared_data_sha256"]),
        ("smoke/reviewed.jsonl", read_json(ROOT / SFT / "smoke/verified_loader.json")["shared_data_sha256"]),
    ):
        path = SFT / relative
        add(path, expected)
        for row in read_rows(ROOT / path):
            add(row["student_image"], row["student_image_sha256"])

    if include_mathvision:
        for row in read_json(ROOT / MATHVISION / "inputs.json"):
            for image in row["images"]:
                add(MATHVISION / image)

    directory.mkdir()
    with (directory / "files.txt").open("w") as listing, (directory / "SHA256SUMS").open("w") as checksums:
        for path in sorted(paths):
            listing.write(f"{path}\n")
            checksums.write(f"{hashes.get(path) or digest(ROOT / path)}  {path}\n")
    summary = {"files": len(paths), "bytes": sum((ROOT / path).stat().st_size for path in paths),
               "mathvision_images": include_mathvision, "label_examples": label_summary["accepted"],
               "preference_pairs": preference_receipt["total_pairs"]}
    write_json(directory / "summary.json", summary)
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--include-mathvision", action="store_true", help="Include canonical MathVision test images")
    args = parser.parse_args()
    build(args.output.resolve(), args.include_mathvision)
