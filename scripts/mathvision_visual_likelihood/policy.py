"""Frozen likelihood adjustment for pooled candidate votes."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import mean

from candidates import answer_key
from pool import SOURCE_ORDER, shortlist


VIEWS = ("original", "text_only")
POLICIES = ("image_lift", "image_confidence", "text_confidence")


def prepare(run, sources):
    raw = json.loads(sources.read_text())
    inputs = json.loads((run / "inputs.json").read_text())
    if len(inputs) != 3040 or {x["id"] for x in inputs} != set(raw):
        raise ValueError("Incomplete vote pool")
    pool = []
    for item in inputs:
        key = item["id"]
        record = shortlist(key, raw[key])
        first = {}
        for source in SOURCE_ORDER:
            final = raw[key].get(source, "")
            if tag := answer_key(final):
                first.setdefault(tag, {"key": tag, "final": final, "source": source})
        counts = Counter(record["support"])
        shown = [first[k] for k, _ in counts.most_common(4)]
        default = record["default"]
        if default["key"] and default["key"] not in {x["key"] for x in shown}:
            shown[-1] = default
        pool.append({"id": key, "default": default, "options": shown if len(shown) > 1 else [], "support": dict(counts)})
    (run / "pool.json").write_text(json.dumps(pool, ensure_ascii=False) + "\n")
    from hashlib import sha256
    eligible = [x["id"] for x in pool if x["options"]]
    smoke = sorted(eligible, key=lambda x: sha256(f"visual-likelihood-smoke-v1|{x}".encode()).digest())[:24]
    (run / "smoke_ids.json").write_text(json.dumps(smoke) + "\n")
    print("full", len(pool), "eligible", len(eligible), "candidate groups", sum(len(x["options"]) for x in pool), flush=True)


def gains(logs):
    votes = {view: mean(x["log_odds"] for x in logs[view]) for view in VIEWS}
    return {"image_lift": votes["original"] - votes["text_only"], "image_confidence": votes["original"], "text_confidence": votes["text_only"]}


def choose(policy, item, candidate_votes):
    if not candidate_votes:
        return item["default"]
    clip = math.log(2)
    values = []
    for opt in item["options"]:
        key = opt["key"]
        signal = candidate_votes[key][policy]
        values.append((math.log(item["support"][key]) + max(-clip, min(clip, signal)), opt))
    ordered = sorted(values, key=lambda pair: pair[0], reverse=True)
    return item["default"] if abs(ordered[0][0] - ordered[1][0]) < 1e-6 else ordered[0][1]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("source_candidate_pool", type=Path)
    a = p.parse_args()
    prepare(a.run, a.source_candidate_pool)
