#!/usr/bin/env bash
set -euo pipefail

run=$1
code="$run/method_code"
export PYTHONPATH="$run/vendor/lmms-eval"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export VLLM_CACHE_ROOT="$run/cache/vllm"
export TRITON_CACHE_DIR="$run/cache/triton"
export PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$run/cache/huggingface" XDG_CACHE_HOME="$run/cache/xdg"

.venv/bin/python "$code/baseline_gate.py" "$run"
mkdir -p "$run/methods" "$run/methods_smoke"
.venv/bin/python - "$run" <<'PY'
import json
from pathlib import Path
import sys

run = Path(sys.argv[1])
inputs = json.loads((run / "inputs.json").read_text())[:32]
for rank in range(8):
    ids = {entry["id"] for entry in inputs[rank::8]}
    with (run / "full" / f"baseline-{rank}.jsonl").open() as source:
        selected = [line for line in source if json.loads(line)["id"] in ids]
    if len(selected) != len(ids):
        raise SystemExit(f"Incomplete baseline smoke replay inputs on rank {rank}")
    (run / "methods_smoke" / f"baseline-{rank}.jsonl").write_text("".join(selected))
PY

srun --nodes=1 --ntasks=8 --cpus-per-task=8 --gpus-per-task=h100:1 --gpu-bind=single:1 --cpu-bind=cores \
    --kill-on-bad-exit=1 --label --output="$run/methods/smoke-%t.log" \
    .venv/bin/python "$code/worker.py" "$run/methods_smoke" methods --smoke
.venv/bin/python "$code/verify_smoke.py" "$run/methods_smoke"
.venv/bin/python "$code/score.py" "$run/methods_smoke" methods --smoke

srun --nodes=1 --ntasks=8 --cpus-per-task=8 --gpus-per-task=h100:1 --gpu-bind=single:1 --cpu-bind=cores \
    --kill-on-bad-exit=1 --label --output="$run/methods/rank-%t.log" \
    .venv/bin/python "$code/worker.py" "$run/full" methods
.venv/bin/python "$code/score.py" "$run/full" methods
.venv/bin/python "$code/report.py" "$run"
