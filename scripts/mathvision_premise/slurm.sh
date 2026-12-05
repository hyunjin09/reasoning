#!/usr/bin/env bash
set -euo pipefail

run=$1
phase=$2
code="$run/code"
export PYTHONPATH="$run/vendor/lmms-eval"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export VLLM_CACHE_ROOT="$run/cache/vllm"
export TRITON_CACHE_DIR="$run/cache/triton"
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$run/cache/huggingface"
export XDG_CACHE_HOME="$run/cache/xdg"
mkdir -p "$run/$phase" "$run/cache" "$run/full" "$run/smoke"

nvidia-smi --query-gpu=index,uuid,name,memory.total,driver_version --format=csv
if [[ $phase == methods ]]; then
    test -s "$run/full/baseline-scores.json"
    .venv/bin/python "$code/baseline_gate.py" "$run"
fi

srun --nodes=1 --ntasks=8 --cpus-per-task=8 --gpus-per-task=h100:1 --gpu-bind=single:1 --cpu-bind=cores \
    --kill-on-bad-exit=1 --label --output="$run/$phase/smoke-%t.log" \
    .venv/bin/python "$code/worker.py" "$run/smoke" "$phase" --smoke
.venv/bin/python "$code/score.py" "$run/smoke" "$phase" --smoke
srun --nodes=1 --ntasks=8 --cpus-per-task=8 --gpus-per-task=h100:1 --gpu-bind=single:1 --cpu-bind=cores \
    --kill-on-bad-exit=1 --label --output="$run/$phase/rank-%t.log" \
    .venv/bin/python "$code/worker.py" "$run/full" "$phase"
.venv/bin/python "$code/score.py" "$run/full" "$phase"
