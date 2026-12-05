#!/usr/bin/env bash
set -euo pipefail
run="${1:?run directory required}"
cd /home/hyunjin/projects/reasoning
export PYTHONPATH="$run/code"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export VLLM_CACHE_ROOT="$run/cache/vllm" TRITON_CACHE_DIR="$run/cache/triton"
export HF_HOME="$run/cache/huggingface" XDG_CACHE_HOME="$run/cache/xdg"
nvidia-smi --query-gpu=index,uuid,name,memory.total,driver_version --format=csv
sha256sum -c "$run/gpu_code_input.sha256"
for phase in smoke full; do
  srun --nodes=1 --ntasks="$SLURM_NTASKS" --cpus-per-task="$SLURM_CPUS_PER_TASK" --gpus-per-task=h100:1 \
    --gpu-bind=single:1 --cpu-bind=cores --kill-on-bad-exit=1 --label \
    --output="$run/logs/$phase-%j-%t.log" .venv/bin/python -B "$run/code/infer.py" "$run" "$phase"
  .venv/bin/python -B "$run/code/infer.py" "$run" "$phase" --verify
done
