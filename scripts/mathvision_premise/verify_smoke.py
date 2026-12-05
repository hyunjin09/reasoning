"""Check method smoke output before the full test is released."""
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
rows = []
for path in sorted(root.glob("methods-*.jsonl")):
    rows.extend(json.loads(line) for line in path.read_text().splitlines())
for arm in ("lookback", "single", "compare"):
    selected = [row for row in rows if row["arm"] == arm]
    readers = [row for row in selected if "read_raw" in row]
    valid = [row for row in readers if row.get("read")]
    print(f"{arm}: {len(valid)} valid / {len(readers)} executed readouts", flush=True)
    if not valid or not any(row["source"] == "new" for row in selected):
        raise SystemExit(f"{arm}: smoke did not verify the read-and-solve branch")
