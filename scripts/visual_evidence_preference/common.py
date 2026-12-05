"""Pure manifests, eligibility checks and reproducible diagnostic inputs."""
from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
from hashlib import file_digest, sha256
import json
from pathlib import Path
import random
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[2] if Path(__file__).resolve().parents[2].joinpath(".git").exists() else Path.cwd()
SOURCE = ROOT / "outputs/visual_evidence_full_20261203/delivery"
MODEL_DIR = Path("/data/research/models/Qwen3-VL-4B-Thinking")
N = 7944
ELIGIBLE = 5625
SEED = 621203
RELATIONS = ("binding", "global_position", "connectivity", "region", "axis_legend", "other")
ERRORS = ("none", "omitted", "misbinding", "misread_value", "wrong_use", "math", "format", "unclear")
VISUAL_ERRORS = {"omitted", "misbinding", "misread_value"}
ARMS = ("free", "with_image", "text_only")
COUNTS = Counter(geometry3k=2101, mathbook=5843)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def read_rows(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def indexed(rows, field="id"):
    result = {}
    for row in rows:
        key = row[field]
        if key in result:
            raise ValueError(f"Duplicate {field}: {key}")
        result[key] = row
    return result


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_name(path.name + ".part")
    pending.write_text(data, encoding="utf-8")
    pending.replace(path)


def write_json(path, data):
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def write_rows(path, rows):
    write(path, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def canonical(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("−", "-")
    return " ".join(text.split()).strip(" .,;$")


def eligible_change(chosen, rejected):
    x, y = canonical(chosen), canonical(rejected)
    if not y or x == y or len(rejected) > 2800:
        return False
    if re.search(r"[가-힣\u3400-\u9fff]|\b(?:final answer|correct (option|answer)|choose option|therefore the answer)\b", rejected, re.I):
        return False
    numbers = r"[+-]?\d+(?:\.\d+)?"
    before, after = (Counter(re.findall(numbers, text)) for text in (x, y))
    if max(sum((before-after).values()),sum((after-before).values())) > 1:
        return False
    return SequenceMatcher(None, x, y, autojunk=False).ratio() >= .60


def verdict_passes(image, blind, actual_choice):
    return (
        image["choice"] == actual_choice
        and all(image[key] for key in ("grounded", "isolated", "sufficient", "leak_free", "gold_match", "wrong_changes_answer"))
        and bool(image["witness"].strip())
        and bool(canonical(image["right_answer"]))
        and bool(canonical(image["wrong_answer"]))
        and canonical(image["right_answer"]) != canonical(image["wrong_answer"])
        and blind["decision"] == "needs_image"
        and blind["consequence"] == "distinct"
        and all(canonical(blind[k]) for k in ("answer_a","answer_b"))
        and canonical(blind["answer_a"]) != canonical(blind["answer_b"])
    )


def item_prompt(row):
    return "\n".join([row["question"], *row["choices"]])


def combination_key(row):
    return row["image_sha256"], " ".join(row["question"].split()), tuple(" ".join(c.split()) for c in row["choices"])


def deduplicate_pairs(entries):
    """Keep up to three audited alternatives per exact image/question combination."""
    rejected_text = {}
    for row, pair in entries:
        seen = rejected_text.setdefault(combination_key(row),set())
        variant = canonical(pair["rejected"])
        if len(seen)<3 and variant not in seen:
            seen.add(variant)
            yield row,pair


def pair_order(pair_id, namespace):
    bit = sha256(f"{SEED}|{namespace}|{pair_id}".encode()).digest()[0] % 2
    return "B" if bit else "A"


def options(pair, side):
    choice = [pair["chosen"], pair["rejected"]]
    if side == "B":
        choice.reverse()
    return {"A": choice[0], "B": choice[1]}


def new_pair(row, proposal):
    key = sha256(canonical(proposal["rejected"]).encode()).hexdigest()[:20]
    return {"id": row["id"], "pair_id": f"{row['id']}:{key}", "chosen": row["visual_premise"], **proposal}


def freeze_diagnostics(items, pairs):
    groups = {}
    for record in pairs:
        groups.setdefault(record["id"], []).append(record)
    plan = []
    balanced = Counter()
    for row in items:
        if row["decision"] != "accepted":
            continue
        question = item_prompt(row)
        requests = [{"arm": "free", "pair_id": "", "text": question+"\n\nSolve the problem. Put your final answer in \\boxed{}."}]
        for pair in sorted(groups.pop(row["id"], []), key=lambda x:x["pair_id"]):
            # Alternate within each dataset/family; item order is seeded in the caller.
            group = (row["dataset"], pair["relation_type"])
            chosen_side = "AB"[balanced[group] % 2]
            balanced[group] += 1
            ordered = options(pair, chosen_side)
            text = "\n".join([
                question, "", "Which visual statement is supported by the figure? Choose A or B.",
                f"A. {ordered['A']}", f"B. {ordered['B']}",
                "Put only the selected letter in your final answer.",
            ])
            for arm in ("with_image", "text_only"):
                requests.append({"arm":arm, "pair_id":pair["pair_id"], "text":text, "key":chosen_side})
        plan.append({**{k:row[k] for k in ("id","dataset","student_image","image_sha256")}, "requests":requests})
    if groups:
        raise ValueError(f"Pairs for ineligible IDs: {len(groups)}")
    return plan


def priority_types(audits):
    by_type = {field: [0, 0] for field in RELATIONS}
    for row in audits:
        if row["relation_type"] in by_type:
            count = by_type[row["relation_type"]]
            count[0] += 1
            count[1] += row["grounded"] and row["answer"] == "wrong" and row["first_error"] in VISUAL_ERRORS
    qualified = [t for t,(n,hits) in by_type.items() if n >= 30 and hits >= 10]
    return sorted(qualified, key=lambda t:(-by_type[t][1]/by_type[t][0], -by_type[t][1], t))[:3]


def shuffle(rows, seed=SEED):
    rows = sorted(rows, key=lambda r:r["id"])
    random.Random(seed).shuffle(rows)
    return rows
