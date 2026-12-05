"""Quantify planner echo and contextualize the fixed candidate pool after scoring."""

from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import re
import sys


def normalized(value):
    return " ".join(value.casefold().strip(" .\t\n").split())


def main(run, prior):
    scored = {x["id"]: x["correct"] for x in json.loads((run / "full/scored.json").read_text())}
    records = {}
    for path in (run / "full").glob("rank-*.jsonl"):
        for line in path.open():
            row = json.loads(line)
            records.setdefault(row["id"], {})[row["arm"]] = row
    original = {x["id"]: x for x in map(json.loads, prior.open())}
    if set(scored) != set(records) or set(scored) != set(original) or len(scored) != 3040:
        raise ValueError("Different item coverage between generations")
    from candidates import answer_key

    echo = Counter()
    availability = Counter()
    support_rank = Counter()
    agreement = Counter()
    plurality = Counter()
    marker = re.compile(r"\b(?:start[12]:|end[12]:|row bands?|column bands?|\b4\s*[x×]\s*4\s+(?:grid|layout|cell)\b)", re.I)
    for key, row in records.items():
        correct = scored[key]
        relation = row["relation"]
        plan = relation["calls"]["plan"]
        obs = relation["observations"]
        if plan["parsed"] is None:
            echo["invalid_plan", plan["finish_reason"]] += 1
        elif obs:
            request = [normalized(plan["parsed"][f"read{i}"]) for i in (1, 2)]
            for i, text in enumerate(request, 1):
                fact = normalized(obs.get(f"fact{i}", ""))
                if fact:
                    echo["paired_fact", "exact" if fact == text and text else "other"] += 1
            if any(text and text == normalized(obs.get(f"fact{i}", "")) for i, text in enumerate(request, 1)):
                echo["item", "any_exact_echo"] += 1
        for arm in ("relation", "generic"):
            o = row[arm]["observations"]
            if any(marker.search(v) for k, v in o.items() if k.startswith("fact")):
                echo[arm, "guide_like_words_in_fact"] += 1

        old = original[key]
        labels = {}
        for name, meta in old["sources"].items():
            if meta["physical"] and meta["answer_key"]:
                labels[name] = (meta["answer_key"], meta["correct"])
        for arm, r in row.items():
            box = answer_key(r["challenger_final"])
            if box:
                labels[f"fresh_{arm}"] = (box, correct[f"{arm}_challenger"])
        old_correct = old["physical_correct"]
        new_correct = any(correct[f"{arm}_challenger"] for arm in row)
        available = old_correct or new_correct
        availability["previous_correct", old_correct] += 1
        availability["new_candidate_correct", new_correct] += 1
        availability["combined_correct", available] += 1
        availability["new_correct_given_previous_absent", new_correct and not old_correct] += 1
        availability["combined_normalized_key_correct", any(y for _, y in labels.values())] += 1
        counts = Counter(k for k, _ in labels.values())
        key_marks = {k: y for k, y in reversed(tuple(labels.values()))}
        ordered = counts.most_common()
        has_winner = bool(ordered) and (len(ordered) == 1 or ordered[0][1] != ordered[1][1])
        baseline = correct["native"]
        plurality["winner_exists", has_winner] += 1
        plurality["correct", key_marks[ordered[0][0]] if has_winner else baseline] += 1
        if available:
            correct_positions = [i for i, (k, _) in enumerate(ordered, 1) if key_marks[k]]
            support_rank[str(min(correct_positions)) if correct_positions else "unrecognized"] += 1
        for left, right in combinations(sorted(labels), 2):
            agreement[left, right, labels[left][0] == labels[right][0]] += 1
    payload = {
        "source_items": len(scored),
        "echo_and_guides": [[*k, v] for k, v in sorted(echo.items())],
        "coverage": [[*k, v] for k, v in sorted(availability.items())],
        "first_correct_rank_by_support_insertion_tiebreak": dict(sorted(support_rank.items())),
        "pooled_plurality_descriptive": [[*k, v] for k, v in sorted(plurality.items())],
        "pairwise_answer_agreement": [[*k, v] for k, v in sorted(agreement.items())],
    }
    (run / "output_analysis/extended_diagnostics.json").write_text(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
