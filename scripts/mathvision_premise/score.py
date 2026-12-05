"""Apply the original lmms-eval MathVision standard scorer and aggregator."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from statistics import median

from data import SIZE, read_test
from lmms_eval.tasks.mathvision.utils import mathvision_aggregate_results_eval, mathvision_process_results

ARMS = ["baseline", "lookback", "single", "compare"]
METRIC = "mathvision_standard_eval"


def score_prediction(pair):
    doc, response = pair
    # Qwen exposes only the final assistant segment as the benchmark answer.
    prediction = response["raw"].rpartition("</think>")[2].strip() if "</think>" in response["raw"] else ""
    mark = mathvision_process_results(doc, [prediction])[METRIC]
    return mark, bool(prediction)


def main(root, phase, workers, smoke):
    gold = read_test()
    predictions = {arm: {} for arm in ARMS}
    for path in sorted(root.glob("*.jsonl")):
        for line in path.read_text().splitlines():
            record = json.loads(line)
            arm = predictions[record["arm"]]
            if record["id"] in arm:
                raise ValueError(f"Duplicate score input {record['arm']} {record['id']}")
            arm[record["id"]] = record
    arms = ARMS[:1] if phase == "baseline" else ARMS
    summary = {}
    reference = {}
    input_path = root.parent / "inputs.json"
    expected = (
        {entry["id"] for entry in json.loads(input_path.read_text())[:8 if phase == "baseline" else 32]}
        if smoke else set(gold)
    )
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for arm in arms:
            records = predictions[arm]
            if set(records) != expected or (not smoke and len(expected) != SIZE):
                raise ValueError(f"{arm}: expected {len(expected)} full predictions, found {len(records)}")
            keys = sorted(records, key=int)
            pairs = [(gold[key], records[key]) for key in keys]
            scored = list(pool.map(score_prediction, pairs, chunksize=24))
            marks = [mark for mark, _ in scored]
            correct = {key: marks[i]["scores"][0] for i, key in enumerate(keys)}
            score = {
                "n": len(keys),
                "correct": sum(correct.values()),
                "accuracy_pct": mathvision_aggregate_results_eval(marks),
                "no_committed_final": sum(not committed for _, committed in scored),
                "cap_hits": sum(record["finish_reason"] == "length" for record in records.values()),
                "median_output_tokens": median(record["tokens"] for record in records.values()),
                "decisions": dict(Counter(record.get("decision", "native") for record in records.values())),
                "generated_tokens_excluding_shared_plans": sum(record.get("new_tokens", record["tokens"]) for record in records.values()),
                "shared_planner_tokens": sum(record.get("shared_plan_tokens", 0) for record in records.values()),
            }
            if arm == "baseline":
                reference = correct
            else:
                score["rescues"] = sum(not reference[k] and correct[k] for k in keys)
                score["regressions"] = sum(reference[k] and not correct[k] for k in keys)
            summary[arm] = score
            outcome = {
                key: {"correct": correct[key], "prediction": marks[i]["response"][0], "subject": gold[key]["subject"]}
                for i, key in enumerate(keys)
            }
            (root / f"scored-{arm}.json").write_text(json.dumps(outcome, ensure_ascii=False, indent=2))
    (root / f"{phase}-scores.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("phase", choices=["baseline", "methods"])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    main(args.root, args.phase, args.workers, args.smoke)
