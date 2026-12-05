"""Check the full baseline before the intervention allocation proceeds."""
import json
from pathlib import Path
import sys

run = Path(sys.argv[1])
row = json.loads((run / "full/baseline-scores.json").read_text())["baseline"]
if row["n"] != 3040:
    raise SystemExit(f"Baseline count differs from 3040: {row}")
if not 57.0 <= row["accuracy_pct"] <= 63.0:
    raise SystemExit(f"Review baseline protocol and scoring: {row}")
print(f"Baseline verified: {row['correct']}/{row['n']} = {row['accuracy_pct']}%", flush=True)
