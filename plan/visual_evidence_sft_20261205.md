# Matched visual-evidence SFT preparation

The preparation starts on 2026-12-05 KST. The student is the local Qwen3-VL-2B-Thinking checkpoint. The pending 4B diagnostic is used for exploratory context only. Recompute the 2B baseline under the same evaluation protocol as the tuned 2B checkpoints. Use the existing English Geometry3K train and We-Math 2.0 MathBook-Standard labels. Keep preference training for a separate action.

1. Freeze the common support-eligible population and group the development split by image family before reading the Qwen diagnostic. Check known MathVision overlap, distinctive exact question duplicates and image content duplicates. Never use the source development split as an untouched external test.
2. Synthesize a single ordinary English math derivation per item with the vetted premises and original question and options. Solve blind to official answers, then independently review the derivation and all supervision variants against those answers. Preserve reviews and one repair attempt. Require valid support and identical item coverage. Hold out the same families from all three training conditions.
3. Render three native Thinking completions. The control derives and boxes an answer naturally. Condition ② prefixes the same derivation with the verified premise. Condition ②+③ adds the verified evidence witness before that derivation. Apply ordinary completion-only NTP to each condition. Mask the prompt, inserted image tokens and padding. Do not add a separate evidence task to this comparison.
4. Validate the packed dataset, native processor, toolchain, LoRA scope, backward pass and adapter round trip on CPU. The GPU entry point will run a small distributed check for every condition before training. Record provenance and fail fast on incomplete data or an unfinished Qwen diagnosis.
5. Start every condition from the base checkpoint with the same image preprocessor, trainable decoder projections, seed, optimizer, number of updates and examples. Use one matched epoch with BF16 LoRA and report the actual supervised-token counts, which differ with the added evidence. Use the final epoch checkpoint for the initial matched comparison of the untrained 2B and all three adapters across both source datasets, on the same source-development items with natural free solving and deterministic standard math grading. Treat model differences as exploratory at one training seed. Before MathVision scoring, freeze the protocol and reuse its established full-test LMMS-Eval pipeline. No training GPU time has been allocated by this preparation.

## Frozen population and training settings

The delivered ② and ②+③ exports differ on 4,003 items. The raw audit carries other support strings with no approval to use them as supervision. Match against the two delivered assistant targets and retain only the previously verified additions. Exact duplicate filtering removes 13, and an incompatible source answer format removes one. The frozen population contains 3,590 build candidates (Geometry3K 1,436, MathBook 2,154) and 399 development items (Geometry3K 160, MathBook 239). Keep all 399 development items even if no supervised derivation could be made for a similar training item.

Train and evaluate against Qwen3-VL-2B-Thinking, revision `33e0ad94c327808ebc7d3bbc97e78e600f1eeecd`. The three arms use the same decoder-only LoRA rank 16, alpha 32, dropout .05, SDPA, BF16, fused AdamW on H100, peak learning rate 1e-4, 5% warm-up, cosine schedule, weight decay .01, gradient clipping 1.0, gradient accumulation 4, one example per GPU, eight GPU workers, and one epoch. There is one initialization and data-order seed (42). Each row contributes once per epoch under the common distributed sampler, subject to identical distributed padding at the tail. The vision stack and base weights remain frozen. An 8,192-token training limit fails on oversize rather than truncating an answer. Dev eval compares single sampled image-plus-question responses on all four checkpoints, tracking paired recoveries, regressions, and exact-image-family intervals. The pinned LMMS-Eval standard MathVision scorer stays unmodified on MathVision. On MathBook development only, also accept normalized literal agreement for open TeX answers so canonical official answers all score as correct.

## Shared optimization choice

The three conditions use a fixed hyperparameter setting selected before training or observing any current benchmark results. ModelScope's dense Qwen3-VL LoRA example uses BF16, peak LR 1e-4, one epoch, 5% warm-up, and freezes the visual backbone. Those settings give a plausible starting point for a similarly short LoRA adaptation. The model and task differ from our Qwen3-VL-2B-Thinking visual math data, and the example does not establish an optimum. Keep cosine decay and 0.01 weight decay from the Qwen training recipe. Keep rank 16, alpha 32, and attention plus MLP projections at all decoder layers, which fit the existing technical validation and the all-decoder-layer LoRA evidence. The latter study uses text tasks. One pass limits repeated exposure to concise teacher traces in this small training set. Using a single common setting preserves the supervision comparison. [ModelScope dense LoRA example](https://github.com/modelscope/ms-swift/blob/main/docs/source_en/BestPractices/Qwen3-VL-Best-Practice.md#dense-models) · [Qwen fine-tuning recipe](https://github.com/QwenLM/Qwen3-VL/blob/main/qwen-vl-finetune/README.md#training-script) · [LoRA Without Regret](https://thinkingmachines.ai/blog/lora/)

## Launch and replay

Preparation run `runs/visual_evidence_sft_20261205`. See `frozen_data.json`, `launch.json`, `jobs-fit.json`, the three submission receipts, and the full loader receipt when ready. The fit launch queues three separate jobs with user holds and `afterok:15128`. The release process checks the 4B raw inference and semantic audit, plus the exact 2B training-data loader receipt, before releasing each hold. Each job checks the shared input hashes before starting, runs its own one-step distributed smoke, then trains its own adapter for one epoch. The cluster has one node with eight H100s. Each job requests all eight, with the requested 72-hour maximum. A three-hour minimum permits earlier Slurm backfill if available. There is no automatic requeue.

Run from the repository root.

```bash
run="$PWD/runs/visual_evidence_sft_20261205"
.venv/bin/python -B scripts/visual_evidence_sft/launch.py "$run" fit --minutes 4320 --preview
.venv/bin/python -B scripts/visual_evidence_sft/launch.py "$run" fit --minutes 4320
.venv/bin/python -B "$run/code/visual_evidence_sft/launch.py" "$run" release --watch
```

The final epoch checkpoint is the fixed one for each arm. The development and MathVision actions use separate allocations and score the base and all three final adapters together. Evaluation retains the original image/question inference protocol and the prior MathVision LMMS-Eval scorer.

For a replica on a different cluster, restore the immutable rsync bundle and
follow the [cross-server handoff](../reports/research_handoff_2026-12-05.md).
The replica uses `fit --archived-diagnostic` and its own Slurm IDs, with
verified completion records for the source diagnostic and the full-output
re-audit. This implements the same training conditions and data freeze.
