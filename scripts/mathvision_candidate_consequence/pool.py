"""Build an answer shortlist from observed completions without opening grades."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from candidates import answer_key, final_segment


def records(paths):
    for path in sorted(paths):
        with path.open() as handle:
            for line in handle:
                yield json.loads(line)


def collect(premise, lookback, relation):
    data = defaultdict(dict)
    for row in records((premise / "full").glob("baseline-*.jsonl")):
        data[row["id"]]["native"] = final_segment(row["raw"])
    for row in records((premise / "full").glob("methods-*.jsonl")):
        if row["source"] == "new":
            data[row["id"]][row["arm"]] = final_segment(row["raw"])
    for greedy, revised in records((lookback / "full").glob("rank-*.jsonl")):
        data[greedy["id"]]["paper_greedy"] = final_segment(greedy["raw"])
        if revised["events"]:
            data[revised["id"]]["paper_lookback"] = final_segment(revised["raw"])
    for row in records((relation / "full").glob("rank-*.jsonl")):
        if row["arm"] not in ("resample", "generic", "relation") or f"fresh_{row['arm']}" in data[row["id"]]:
            raise ValueError(f"Duplicate or unexpected relation generation: {row['id']} {row['arm']}")
        data[row["id"]][f"fresh_{row['arm']}"] = row["challenger_final"]
    return data


SOURCE_ORDER = (
    "native", "lookback", "single", "compare", "paper_greedy", "paper_lookback",
    "fresh_resample", "fresh_generic", "fresh_relation",
)


def shortlist(key, raw):
    counts = Counter()
    grouped = {}
    baseline = {"key": answer_key(raw["native"]), "final": raw["native"], "source": "native"}
    for source in SOURCE_ORDER:
        if (final := raw.get(source)) and (answer := answer_key(final)):
            counts[answer] += 1
            if answer not in grouped:
                grouped[answer] = {"key": answer, "final": final, "source": source}
    ranked = counts.most_common()
    unique = bool(ranked) and (len(ranked) == 1 or ranked[0][1] != ranked[1][1])
    default = grouped[ranked[0][0]] if unique else baseline
    others = [value for value, support in ranked if value != default["key"]]
    if default["key"] and others:
        check = [default, grouped[others[0]]]
    elif len(others) >= 2:
        check = [grouped[k] for k in others[:2]]
    else:
        check = []
    if check and sha256(f"candidate-pair-order-v1|{key}".encode()).digest()[0] % 2:
        check.reverse()
    return {"default": default, "pair": check, "support": dict(counts)}


def main(run):
    sources = collect(Path("runs/mathvision_premise_20261122_v2"), Path("runs/mathvision_uncertainty_lookback_20261122"),
                      Path("runs/mathvision_relation_reading_20261123"))
    items = json.loads((run / "inputs.json").read_text())
    if len(items) != 3040 or {x["id"] for x in items} != set(sources):
        raise ValueError("Incomplete pooled results")
    if any(not {"native", "paper_greedy", "fresh_resample", "fresh_generic", "fresh_relation"} <= set(x) for x in sources.values()):
        raise ValueError("Mandatory candidate family missing")
    rows = [{"id": x["id"], **shortlist(x["id"], sources[x["id"]])} for x in items]
    (run / "pool.json").write_text(json.dumps(rows, ensure_ascii=False) + "\n")
    eligible = [x["id"] for x in rows if x["pair"]]
    smoke = sorted(eligible, key=lambda k: sha256(f"candidate-consequence-smoke-v1|{k}".encode()).digest())[:24]
    (run / "smoke_ids.json").write_text(json.dumps(smoke) + "\n")
    print(f"Complete={len(rows)}, shortlist pairs={len(eligible)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    main(p.parse_args().run)
