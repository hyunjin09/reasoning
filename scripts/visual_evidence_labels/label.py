from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
from pathlib import Path
import random
import re
import subprocess
from threading import Event
import time
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageOps, UnidentifiedImageError
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd().resolve()
MODEL = "gpt-6.2-sol"
EVIDENCE_TASK = "Describe the visual facts needed to solve the question. Leave the calculation and final answer to the solver."
DATA = Path("/data/research/datasets")
SOURCE_OPTIONS = "none direct_read ambiguous missing_visual unreadable no_visual_evidence".split()
REVIEW_OPTIONS = "pass revise direct_read source_issue no_visual_evidence".split()
DATA_COUNTS = {"geometry3k": 2101, "mathbook": 5843}
SMOKE_IDS = {"geometry3k-" + n for n in ("46", "188", "259", "330", "6", "13", "30", "17")}
SMOKE_IDS |= {"mathbook-" + n for n in ("1", "10", "5200", "5204", "4656", "8", "9", "32")}
REQUIRED_FIELDS = {
    "generate": {"id": str, "visual_premise": str, "visual_support": str, "source_issue": SOURCE_OPTIONS, "issue_detail": str},
    "review": {"id": str, "status": REVIEW_OPTIONS, "support_quality": ["adds_cue", "low_value", "problematic"],
               "derived_answer": str, "gold_match": ["yes", "no", "uncertain", "not_applicable"],
               "note": str, "repair_hint": str},
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def atomic(path, content):
    part = path.with_name(path.name + ".part")
    part.write_text(content, encoding="utf-8")
    part.replace(path)


def write_json(path, data):
    atomic(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def write_rows(path, data):
    atomic(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data))


def read_json(path):
    return json.loads(path.read_text())


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def rows_from_source(geo, book):
    with ZipFile(geo) as z:
        for member in sorted(n for n in z.namelist() if re.fullmatch(r"train/\d+/data.json", n)):
            folder = member.rsplit("/", 1)[0]
            n = folder.split("/")[-1]
            r = json.loads(z.read(member))
            path = folder + "/img_diagram.png"
            yield ({"id": "geometry3k-" + n, "dataset": "geometry3k", "split": "train",
                    "source_id": n, "source_ref": path, "question": r["compact_text"],
                    "choices": [f"{chr(65 + i)}. {s}" for i, s in enumerate(r["compact_choices"])],
                    "official_answer": r["answer"]}, z.read(path))
    with pa.memory_map(str(book), "r") as stream:
        for batch in pa.ipc.open_stream(stream):
            for r in batch.select(["id", "question", "image", "answer"]).to_pylist():
                yield ({"id": "mathbook-" + r["id"], "dataset": "mathbook", "split": "standard",
                        "source_id": r["id"], "source_ref": r["id"], "question": r["question"],
                        "choices": [], "official_answer": r["answer"]}, (r["image"] or {}).get("bytes"))


def rgb(im):
    im = ImageOps.exif_transpose(im)
    if im.mode in {"RGB", "L"}:
        return im.convert("RGB")
    im = im.convert("RGBA")
    white = Image.new("RGBA", im.size, "white")
    return Image.alpha_composite(white, im).convert("RGB")


def visual_fingerprint(im):
    resized = im.resize((192, 192), Image.Resampling.LANCZOS)
    return sha(resized.tobytes())


def protected_images(mathvision):
    matches = {}
    for batch in pq.ParquetFile(mathvision).iter_batches(columns=["id", "decoded_image"]):
        for r in batch.to_pylist():
            raw = r["decoded_image"]["bytes"]
            if raw:
                matches[sha(raw)] = r["id"]
                with Image.open(BytesIO(raw)) as img:
                    matches[visual_fingerprint(rgb(img))] = r["id"]
    return matches


def render_views(raw, output, key, visible, high_res):
    with Image.open(BytesIO(raw)) as src:
        extension = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif",
                     "BMP": "bmp", "TIFF": "tiff"}.get(src.format, "img")
        huge = src.width * src.height > 25_000_000
        factor = max(1, max(src.size) // 5000)
        image = rgb(src.reduce(factor) if huge and factor > 1 else src)
    fingerprint = visual_fingerprint(image)
    original = output / "images" / f"{key}.{extension}"
    if not original.exists():
        original.write_bytes(raw)
    # Trim only the outside white margin, retaining all marked content.
    mask = ImageChops.difference(image, Image.new("RGB", image.size, "white"))
    mask = mask.convert("L").point(lambda x: 255 if x > 12 else 0)
    box = mask.getbbox()
    if box:
        l, t, r, b = box
        padding = max(5, round(max(r - l, b - t) * .035))
        image = image.crop((max(0, l-padding), max(0, t-padding),
                            min(image.width, r+padding), min(image.height, b+padding)))
    ordinary = output / "views" / f"{key}.png"
    detailed = output / "review_views" / f"{key}.png"
    if not detailed.exists():
        large = image.copy()
        large.thumbnail((high_res, high_res), Image.Resampling.LANCZOS)
        large.save(detailed, compress_level=3)
    if not ordinary.exists():
        image.thumbnail((visible, visible), Image.Resampling.LANCZOS)
        image.save(ordinary, compress_level=3)
    student_image = detailed if huge else original
    return [str(p.relative_to(ROOT)) for p in (original, ordinary, detailed, student_image)], fingerprint


def inventory_path(output, smoke):
    return output / ("inventory-smoke.jsonl" if smoke else "inventory.jsonl")


def prepare(output, smoke):
    inventory = inventory_path(output, smoke)
    if inventory.exists():
        raise SystemExit("The frozen inventory already exists.")
    output.mkdir(parents=True, exist_ok=True)
    for d in ("images", "views", "review_views", "receipts"):
        (output / d).mkdir(exist_ok=True)
    geo = DATA / "geometry3k/train.zip"
    book, = (DATA / "We-Math___we-math2.0-standard").glob("**/*.arrow")
    mathvision, = (DATA / "MathLLMs___MathVision").glob("**/test.parquet")
    sources = {str(p): file_sha(p) for p in (geo, book, mathvision)}
    matches = protected_images(mathvision)
    # The largest verified source PNG is 525 megapixels. Preprocess large inputs
    # once here, outside the training loader, while retaining their unmodified bytes.
    Image.MAX_IMAGE_PIXELS = 280_000_000
    records = []
    image_cache = {}
    for r, raw in rows_from_source(geo, book):
        if smoke and r["id"] not in SMOKE_IDS:
            continue
        r["image_sha256"] = key = sha(raw) if raw else None
        r["image"] = r["view"] = r["review_view"] = r["student_image"] = r["student_image_sha256"] = None
        r["decode_issue"] = ""
        r["mathvision_matching_image"] = None
        if raw:
            try:
                if key not in image_cache:
                    paths, fp = render_views(raw, output, key, visible=1024, high_res=1920)
                    training_hash = key if paths[0] == paths[3] else file_sha(ROOT / paths[3])
                    image_cache[key] = (paths, training_hash, matches.get(key) or matches.get(fp))
                paths, r["student_image_sha256"], r["mathvision_matching_image"] = image_cache[key]
                r["image"], r["view"], r["review_view"], r["student_image"] = paths
            except (OSError, Image.DecompressionBombError, UnidentifiedImageError) as error:
                r["decode_issue"] = type(error).__name__
        else:
            r["decode_issue"] = "No image bytes in source"
        records.append(r)
    counts = Counter(r["dataset"] for r in records)
    if smoke:
        assert {r["id"] for r in records} == SMOKE_IDS, counts
    else:
        assert counts == DATA_COUNTS, counts
    assert len({r["id"] for r in records}) == len(records)
    write_rows(inventory, records)
    write_json(output / ("smoke_input_provenance.json" if smoke else "input_provenance.json"), {
        "frozen_at": now(), "official_source_sha256": sources, "counts": counts,
        "number_of_images": len({r["image_sha256"] for r in records if r["image"]}),
        "decoding_issues": [r["id"] for r in records if r["decode_issue"]],
        "matching_mathvision_image_ids": {r["id"]: r["mathvision_matching_image"] for r in records if r["mathvision_matching_image"]},
        "image_matching_scope": "Identical bytes or identical 192-by-192 EXIF-normalized RGB pixels. Near-duplicates and alternate renders may still exist.",
        "image_views": "EXIF-normalized RGB, with white margins trimmed and padding retained. Long edge capped at 1024 px for initial generation and 1920 px for review and repair. Original image bytes are retained. Student input uses original bytes except for source images above 25 megapixels, which use the 1920 px review image.",
    })
    print(json.dumps({"rows": counts, "unreadable": sum(bool(r["decode_issue"]) for r in records)}, ensure_ascii=False), flush=True)


def schema(fields):
    properties = {k: {"type": "string", **({"enum": v} if isinstance(v, list) else {})} for k, v in fields.items()}
    entry = {"type": "object", "properties": properties, "additionalProperties": False, "required": list(fields)}
    return {"type": "object", "properties": {"items": {"type": "array", "items": entry}},
            "additionalProperties": False, "required": ["items"]}


def verify_response(path, ids, fields):
    obj = read_json(path)
    if set(obj) != {"items"} or not isinstance(obj["items"], list):
        raise ValueError("Invalid response structure")
    out = {}
    for r in obj["items"]:
        if not isinstance(r, dict) or set(r) != set(fields):
            raise ValueError("Record fields fail schema")
        if any(not isinstance(r[k], str) or (isinstance(v, list) and r[k] not in v) for k, v in fields.items()):
            raise ValueError("Record output type fails schema")
        if r["id"] in out:
            raise ValueError("Duplicate ID in response")
        out[r["id"]] = r
    if set(out) != set(ids):
        raise ValueError("Missing or spurious IDs")
    return {k: out[k] for k in ids}


def request(output, batch_dir, stage, rows, labels, previous, args, stop):
    if not rows:
        return {}
    if stop.is_set():
        raise RuntimeError("Run paused before request")
    fields = REQUIRED_FIELDS["review" if stage.startswith("review") else "generate"]
    payload = []
    images = {}
    for r in rows:
        view = r["view"] if stage == "generate" else r["review_view"]
        if view not in images:
            images[view] = len(images) + 1
        item = {k: r[k] for k in ("id", "question", "choices")}
        item["image"] = images[view]
        if labels:
            item["proposed_label"] = labels[r["id"]]
        if previous:
            # Give a diagnosis without the official or independently solved answer fields.
            item["review_status"] = previous[r["id"]]["status"]
            item["review_support_quality"] = previous[r["id"]]["support_quality"]
            item["review_repair_hint"] = previous[r["id"]]["repair_hint"]
            item["format_problem"] = label_problem(labels[r["id"]])
        if stage.startswith("review"):
            item["official_answer"] = r["official_answer"]
        payload.append(item)
    prompt_name = "review" if stage.startswith("review") else stage
    prompt = (HERE / f"prompt_{prompt_name}.txt").read_text() + "\n" + json.dumps(payload, ensure_ascii=False)
    ids = [r["id"] for r in rows]
    done = batch_dir / f"{stage}.json"
    if done.exists():
        return verify_response(done, ids, fields)
    prompt_path = batch_dir / f"{stage}.prompt.txt"
    schema_path = output / ("review_schema.json" if stage.startswith("review") else "generation_schema.json")
    atomic(prompt_path, prompt)
    raw_tmp = batch_dir / f"{stage}.raw.json"
    command = [
        "codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
        "-C", str(output / "receipts"), "--sandbox", "read-only", "-m", MODEL,
        "-c", f'model_reasoning_effort="{args.effort}"', "-c", 'web_search="disabled"',
        "--json", "--output-schema", str(schema_path), "-o", str(raw_tmp),
    ]
    for path in images:
        command += ["-i", str(ROOT / path)]
    command.append("-")
    write_json(batch_dir / f"{stage}.request.json", {
        "time": now(), "argv": command, "prompt": str(prompt_path), "ids": ids, "model": MODEL,
    })
    last_error = ""
    for attempt in range(2):
        if stop.is_set():
            raise RuntimeError("Run paused before retry")
        prefix = batch_dir / f"{stage}.attempt{attempt + 1}"
        raw_tmp.unlink(missing_ok=True)
        try:
            with prompt_path.open("rb") as stdin, Path(str(prefix) + ".jsonl").open("wb") as stdout, Path(str(prefix) + ".stderr").open("wb") as stderr:
                process = subprocess.run(command, stdin=stdin, stdout=stdout, stderr=stderr, timeout=args.request_timeout)
            events = read_rows(Path(str(prefix) + ".jsonl"))
            errors = [e for e in events if e.get("type") in {"error", "turn.failed"}]
            diagnostic = json.dumps(errors) + Path(str(prefix) + ".stderr").read_text(errors="replace")
            if process.returncode and re.search(r"(usage limit|rate limit|insufficient.quota|too many requests|429 Too Many|out of credits|rate_limit_exceeded)", diagnostic, re.I):
                stop.set()
                raise RuntimeError("Codex account usage/rate limit reached")
            if process.returncode and re.search(r"(not supported|invalid model|does not exist|401 Unauthorized|403 Forbidden|not logged in)", diagnostic, re.I):
                stop.set()
                raise RuntimeError("Codex model or authentication unavailable: " + diagnostic[:450])
            if process.returncode:
                raise ValueError(f"Codex returned {process.returncode}: {diagnostic[:500]}")
            if not any(e.get("type") == "turn.completed" for e in events):
                raise ValueError("No completed Codex turn")
            result = verify_response(raw_tmp, ids, fields)
            write_json(done, {"items": list(result.values())})
            return result
        except (subprocess.TimeoutExpired, OSError, ValueError) as error:
            last_error = str(error)
            if raw_tmp.exists():
                raw_tmp.replace(Path(str(prefix) + ".rejected.json"))
            if attempt == 0:
                time.sleep(2)
    raise RuntimeError(f"{stage} failed after two attempts: {last_error}")


def label_problem(r):
    text = r["visual_premise"] + " " + r["visual_support"]
    if not r["visual_premise"].strip():
        return "Empty premise"
    if re.search(r"[가-힣\u3400-\u9fff]", text):
        return "Non-English label text"
    if len(text) > 2800:
        return "Unexpectedly long label"
    if re.search(r"\b(?:the (?:correct |final )?answer is|choose option|select option|the correct option)\b", text, re.I):
        return "Explicit answer or option selection"
    return ""


def training_decision(r, label, review):
    if r["mathvision_matching_image"]:
        return "heldout_image_overlap"
    if review["status"] == "direct_read" and label["source_issue"] == "direct_read":
        return "direct_read"
    if review["status"] in {"source_issue", "no_visual_evidence"}:
        return review["status"]
    if review["status"] != "pass" or review["gold_match"] != "yes" or not review["derived_answer"].strip():
        return "review_needed"
    if label["source_issue"] != "none" or label_problem(label):
        return "review_needed"
    if review["support_quality"] == "problematic":
        return "review_needed"
    return "accepted"


def run_batch(output, chunk_index, rows, args, stop, run_name):
    batch = output / "receipts" / run_name / f"{chunk_index:05d}"
    batch.mkdir(parents=True, exist_ok=True)
    result_file = batch / "results.jsonl"
    if result_file.is_file():
        return read_rows(result_file)
    clean = [r for r in rows if r["view"]]
    initial = request(output, batch, "generate", clean, None, None, args, stop)
    checked = request(output, batch, "review_initial", clean, initial, None, args, stop)
    flagged = [
        r for r in clean if training_decision(r, initial[r["id"]], checked[r["id"]])
        not in {"accepted", "heldout_image_overlap", "direct_read"}
    ]
    revised = request(output, batch, "repair", flagged, initial, checked, args, stop)
    rechecked = request(output, batch, "review_repair", flagged, revised, None, args, stop)
    result = []
    for r in rows:
        uid = r["id"]
        label = revised.get(uid) or initial.get(uid)
        review = rechecked.get(uid) or checked.get(uid)
        if label is None:
            label = {"id": uid, "visual_premise": "", "visual_support": "",
                     "source_issue": "unreadable" if r["image_sha256"] else "missing_visual", "issue_detail": r["decode_issue"]}
        decision = training_decision(r, label, review) if review else "source_issue"
        result.append({"id": uid, "label": label, "review": review, "initial_label": initial.get(uid),
                       "initial_review": checked.get(uid), "repaired": uid in revised, "decision": decision})
    write_rows(result_file, result)
    return result


def freeze_plan(output, run_name, args, rows, batches):
    plan_path = output / "receipts" / run_name / "config.json"
    snapshot = output / "receipts" / run_name / "code"
    snapshot.mkdir(parents=True, exist_ok=True)
    current = {
        "run": run_name, "mode": args.cmd, "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "model": MODEL, "provider": "OpenAI Codex CLI, existing ChatGPT authentication",
        "codex_version": subprocess.check_output(["codex", "--version"], text=True).strip(),
        "python": subprocess.check_output([str(ROOT/".venv/bin/python"), "--version"], text=True).strip(),
        "working_directory": str(ROOT), "args": vars(args) | {"out": str(output)},
        "inventory_sha256": file_sha(inventory_path(output, args.cmd == "smoke")), "sha256": {p.name: file_sha(p) for p in sorted(HERE.iterdir()) if p.is_file()},
        "batches": [[r["id"] for r in block] for block in batches], "items": len(rows),
        "assessment": "Fresh multimedia review per batch; one blind-to-gold repair and a separate review when needed; exceptions retained.",
        "stop_condition": "All items processed or run deadline, Codex limit, backend unavailability, or repeated request failure; no retries beyond two attempts per stage per batch per invocation.",
    }
    if not plan_path.is_file():
        for p in HERE.iterdir():
            if p.is_file():
                (snapshot / p.name).write_bytes(p.read_bytes())
        write_json(plan_path, current | {"created_at": now()})
    else:
        old = read_json(plan_path)
        for key in ("model", "sha256", "inventory_sha256", "batches", "args"):
            if old[key] != current[key]:
                raise SystemExit(f"Resume parameters differ: {key}")
    for stage, fields in REQUIRED_FIELDS.items():
        write_json(output / ("generation_schema.json" if stage == "generate" else "review_schema.json"), schema(fields))


def run(output, args):
    rows = read_rows(inventory_path(output, args.cmd == "smoke"))
    # Group questions using identical images, while avoiding very long runs of a single source.
    by_image = {}
    for r in rows:
        by_image.setdefault(r["image_sha256"] or r["id"], []).append(r)
    groups = list(by_image.values())
    random.Random(61202).shuffle(groups)
    rows = [r for group in groups for r in group]
    batches = [rows[i:i + args.batch_size] for i in range(0, len(rows), args.batch_size)]
    run_name = args.cmd
    run_dir = output / "receipts" / run_name
    freeze_plan(output, run_name, args, rows, batches)
    observed = Counter()
    stop = Event()
    deadline = time.monotonic() + args.hours * 3600
    failed_batches = 0
    print(json.dumps({"start": now(), "items": len(rows), "batches": len(batches), "mode": args.cmd}), flush=True)
    with ThreadPoolExecutor(args.workers) as pool:
        jobs = iter(enumerate(batches))
        pending = {}
        while True:
            while not stop.is_set() and len(pending) < args.workers and time.monotonic() < deadline:
                pair = next(jobs, None)
                if pair is None:
                    break
                i, chunk = pair
                pending[pool.submit(run_batch, output, i, chunk, args, stop, run_name)] = i
            if not pending:
                break
            future = next(as_completed(pending))
            i = pending.pop(future)
            try:
                obtained = future.result()
                observed.update(r["decision"] for r in obtained)
                print(json.dumps({"time": now(), "batch": i, "done": sum(observed.values()), "outcomes": observed}), flush=True)
            except (RuntimeError, ValueError, OSError) as error:
                print(json.dumps({"time": now(), "batch": i, "failure": str(error)}), flush=True)
                if not stop.is_set():
                    failed_batches += 1
                    if failed_batches >= 2:
                        stop.set()
    status = "finished" if sum(observed.values()) == len(rows) else "paused"
    summary = {"time": now(), "status": status, "verified_receipt_rows": sum(observed.values()), "target": len(rows),
               "counts": observed, "failed_batches": failed_batches}
    write_json(run_dir / "progress.json", summary)
    print(json.dumps(summary), flush=True)
    return status == "finished"


def example(r, evidence):
    question = "\n".join([r["question"], *r["choices"]])
    return {"id": r["id"], "messages": [
        {"role": "user", "content": [{"type": "image", "image": r["student_image"]},
                                     {"type": "text", "text": question + "\n\n" + EVIDENCE_TASK}]},
        {"role": "assistant", "content": [{"type": "text", "text": evidence}]},
    ]}


def export(output, mode):
    inventory = {r["id"]: r for r in read_rows(inventory_path(output, mode == "smoke"))}
    receipts = output / "receipts" / mode
    all_rows = [r for path in sorted(receipts.glob("*/results.jsonl")) for r in read_rows(path)]
    ids = {r["id"] for r in all_rows}
    if len(ids) != len(all_rows) or not ids <= inventory.keys():
        raise SystemExit("Nonunique or unexpected IDs in batch outputs")
    if mode == "full" and ids != inventory.keys():
        raise SystemExit(f"Refusing to name a partial export as full ({len(ids)} of {len(inventory)})")
    target = output / ("training" if mode == "full" else "smoke")
    target.mkdir(exist_ok=True)
    accepted = [r for r in all_rows if r["decision"] == "accepted"]
    write_rows(target / "audit.jsonl", all_rows)
    write_rows(target / "exceptions.jsonl", (r for r in all_rows if r["decision"] != "accepted"))
    write_rows(target / "label_pairs.en.jsonl", (
        {**{k: inventory[r["id"]][k] for k in ("id", "dataset", "split", "question", "choices", "image", "image_sha256", "student_image", "student_image_sha256")},
         **{k: r["label"][k] for k in ("visual_premise", "visual_support")}, "decision": r["decision"]}
        for r in all_rows
    ))
    def final_support(r):
        if r["review"]["support_quality"] != "adds_cue":
            return ""
        return r["label"]["visual_support"].strip()
    both = []
    only = []
    for r in accepted:
        idx = inventory[r["id"]]
        assert training_decision(idx, r["label"], r["review"]) == "accepted"
        pre = r["label"]["visual_premise"].strip()
        supp = final_support(r)
        only.append(example(idx, pre))
        both.append(example(idx, pre + (" " + supp if supp else "")))
    write_rows(target / "premise.en.jsonl", only)
    write_rows(target / "premise_support.en.jsonl", both)
    assert [r["id"] for r in only] == [r["id"] for r in both]
    summary = {
        "exported_at": now(), "mode": mode, "all_rows": len(all_rows), "accepted": len(accepted),
        "added_support_in_training": sum(bool(final_support(r)) for r in accepted),
        "repaired": sum(r["repaired"] for r in all_rows),
        "outcomes_by_dataset": {d: Counter(r["decision"] for r in all_rows if inventory[r["id"]]["dataset"] == d) for d in DATA_COUNTS},
        "format": "Qwen multimodal messages. Resolve image paths from repository root. Assistant text is the only evidence supervision target. Support is included only if independently adjudicated as an added visual cue. Direct-read and unresolved cases remain in audit, outside the two evidence-training files.",
    }
    write_json(target / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("cmd", choices=("prepare", "prepare-smoke", "smoke", "full", "export-smoke", "export-full"))
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--request-timeout", type=int, default=330)
    parser.add_argument("--effort", choices=("low", "medium", "high"), default="medium")
    args = parser.parse_args()
    output = args.out.resolve()
    if args.cmd.startswith("prepare"):
        prepare(output, args.cmd == "prepare-smoke")
    elif args.cmd.startswith("export-"):
        export(output, args.cmd.removeprefix("export-"))
    elif not run(output, args):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
