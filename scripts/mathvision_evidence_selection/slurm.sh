#!/usr/bin/env bash
set -euo pipefail
run=$1
export PYTHONPATH="$run/code:$run/vendor/lmms-eval"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export VLLM_CACHE_ROOT="$run/cache/vllm" TRITON_CACHE_DIR="$run/cache/triton"
export PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
export HF_HOME="$run/cache/huggingface" XDG_CACHE_HOME="$run/cache/xdg"
mkdir -p "$run/smoke" "$run/full" "$run/cache" "$run/logs"
for phase in smoke full; do
    args=()
    if [[ $phase == smoke ]]; then args+=(--smoke); fi
    srun --nodes=1 --ntasks=8 --cpus-per-task=8 --gpus-per-task=h100:1 --gpu-bind=single:1 --cpu-bind=cores \
         --kill-on-bad-exit=1 --label --output="$run/logs/$phase-%t.log" \
         .venv/bin/python "$run/code/select_answers.py" "$run" "${args[@]}"
    .venv/bin/python "$run/code/grade.py" "$run" "${args[@]}"
done
