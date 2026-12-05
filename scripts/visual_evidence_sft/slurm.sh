#!/usr/bin/env bash
set -euo pipefail
run="$1"
action="$2"
python="$PWD/.venv/bin/python"
code="$run/code/visual_evidence_sft"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export PYTHONPATH="$PWD/runs/mathvision_premise_20261122_v2/vendor/lmms-eval"
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
export VLLM_CACHE_ROOT="$run/cache/vllm" TRITON_CACHE_DIR="$run/cache/triton"

fit() {
    srun --ntasks=1 --cpus-per-task=64 --gpus-per-task=8 --kill-on-bad-exit=1 \
        "$python" -B -m torch.distributed.run --standalone --nproc_per_node=8 "$code/train.py" "$run" "$1" "$2"
}

evaluate() {
    srun --ntasks=8 --cpus-per-task=8 --gpus-per-task=1 --kill-on-bad-exit=1 \
        "$python" -B "$code/evaluate.py" "$run" "$1" generate
    "$python" -B "$code/evaluate.py" "$run" "$1" grade
}

case "$action" in
    general|premise|support)
        "$python" -B "$code/launch.py" "$run" check-fit --arm "$action"
        fit "$action" gpu-smoke
        fit "$action" fit
        ;;
    dev|mathvision)
        evaluate "$action"
        ;;
    *)
        exit 2
        ;;
esac
