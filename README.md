# Reasoning steps: visual evidence acquisition in VLMs

Research code and records for reasoning-conditioned visual retrieval, evidence
handoff, evidence-supply bottlenecks and acquisition methods on multimodal math.

For the current research direction, start with the
[visual-evidence distillation handoff](reports/visual_evidence_distillation_handoff_2026-12-06.md).
The [completed 2B SFT results](reports/visual_evidence_sft_results_2026-12-06.md)
and the [cross-server archive notes](outputs/visual_evidence_sft_20261206/README.md)
cover the earlier training runs.
The [December 5 research handoff](reports/research_handoff_2026-12-05.md) explains
the research background, verified labels and the separate preference stage.
The [complete history](reports/research_history_all_stages_2026-11-19.md)
catalogues the earlier stages, reports and provenance.

## Getting started

For research orientation, read the
[key-findings summary](reports/research_history_key_findings_2026-11-19.md).
Consult the complete history and individual reports for task-specific methods,
evidence, limitations and provenance.

For the Thinking-only MATH-Vision/MathVerse failure analysis, use the
[report and casebook](reports/thinking_math_failure_audit/index.md) and
[portable result bundle](outputs/thinking_math_failure_audit/v1/shared/README.md).
The bundle contains the per-case outcomes and compact analysis results needed
on another server; bulk raw generations and original images require the archive.

Before doing work, also read [AGENTS.md](AGENTS.md), any server-local
instructions and the current [workflow state](workspace/workflow_state.md). For research
execution, read the active approved plan and its relevant phase memory; for
GPU work, also read the local GPU policy. The summary provides orientation,
while these task-specific records govern execution and current status.

## What belongs in Git

| Shared in Git | Kept local / transferred separately |
|---|---|
| `code/`, `scripts/`, `tests/`, shared infrastructure | `.venv/`, uv/pip caches, downloaded third-party repositories |
| `plan/`, phase memories and compact research state | Models, datasets, images, tensor captures, large tables |
| All Markdown under `reports/`, plus selected consolidated `outputs/` reports | Raw artifact files under `outputs/`, `runs/`, live `state/`, logs, job queues |
| Root `AGENTS.md`, environment specifications and server setup templates | `AGENTS.override.md`, nested `AGENTS.md`, `ACCESS_POLICY.md`, GPU policy, scheduler and local environment inventory |

Use the [rsync manifest and checksum workflow](reports/research_handoff_2026-12-05.md#새-서버에서-복원하고-다시-시작하기)
to restore the matched SFT inputs, preference pairs, referenced images and
verification receipts.

Outdated `piqd_agent_specs_v4/` (and the misspelled variant), `fix_AGENTS.md`,
credentials and temporary files are ignored. Historical PIQD source code remains
for provenance; the outdated standalone specification bundle is excluded.
`.gitignore` uses a root allowlist, recursive Markdown inclusion under `reports/`,
and exact output-document paths under `outputs/`. Per-case Markdown reviews and
model-response comparisons are shared alongside summaries. Binary figure/table
exports and bulk raw machine-readable generations remain outside Git; the
portable Thinking audit bundle explicitly includes compact derived tables and
an SVG figure. Consequently,
some report links still require the separately transferred artifact archive.
Scientific records retain exact bytes through `.gitattributes`; do not reformat
sealed files. Server-specific filename exclusions apply inside `reports/` too.

## Server-specific configuration

The root [AGENTS.md](AGENTS.md) records shared research instructions and the
source server's defaults. Record each server's actual paths, permissions,
and scheduler configuration in its local files. The machine-local filename
rules apply at all depths, with an exception for the shared root `AGENTS.md`.

| Local file | Purpose | How to initialize |
|---|---|---|
| `AGENTS.override.md` or nested `AGENTS.md` | Agent instructions for this server or directory | Record the user's approved local differences |
| `ACCESS_POLICY.md` | Allowed filesystem and dataset/cache access | Adapt the [access template](infra/templates/ACCESS_POLICY.md.example) |
| `infra/gpu_policy.md` | Compute rules, authorized resources and budget enforcement | Adapt the [GPU policy template](infra/templates/gpu_policy.md.example) |
| `infra/gpu_scheduler.py` | Actual scheduler adapter and local topology | Configure the [scheduler example](infra/templates/gpu_scheduler.py.example) for the server |
| `workspace/env_state.md` | Installed environment, local paths and execution state | Adapt the [environment template](infra/templates/env_state.md.example) |
| `workspace/dataset_inventory.md` | Dataset availability, revisions and locations on this server | Build from a local lookup under the access policy |

Shared plans, scientific results and phase memories remain versioned. Their
historical server references are provenance, not configuration for a new host.
Do not force-add local configuration to share it between servers.

After setup, verify that no local configuration is tracked (the first command
should print nothing) and that the ignore rules apply:

```bash
git ls-files -- AGENTS.override.md ACCESS_POLICY.md infra/gpu_policy.md \
  infra/gpu_scheduler.py workspace/env_state.md workspace/dataset_inventory.md
git check-ignore -v AGENTS.override.md ACCESS_POLICY.md infra/gpu_policy.md \
  infra/gpu_scheduler.py workspace/env_state.md workspace/dataset_inventory.md
```

## Set up each server

1. Clone the repository and create a short-lived branch for the work:

   ```bash
   git clone git@github.com:hyunjin09/reasoning.git
   cd reasoning
   git switch -c codex/<server>-<stage>-<task>
   ```

2. Initialize and read `ACCESS_POLICY.md` using this server's approved paths
   and permissions. Read the shared `AGENTS.md` and record server-specific
   instructions in a local `AGENTS.override.md`. Initialize the GPU policy,
   scheduler and environment state as
   listed above; then check permitted dataset roots and create the local dataset
   inventory. Configure topology and limits before scheduling. Do not overwrite
   existing local policies on an already configured server. The scheduler
   example has empty topology tables and refuses to run until configured; it is
   not a universal cluster adapter.

3. Create or reuse a project-local environment. For the current visual-evidence
   SFT and its MathVision evaluator, follow the pinned setup in the handoff.
   For the general analysis environment:

   ```bash
   uv venv --python 3.12 .venv
   uv pip install --python .venv/bin/python -r requirements.txt
   ```

   For the recent vLLM experiments, use a separate environment after checking
   driver/platform compatibility and the active stage's exact runtime contract:

   ```bash
   uv venv --python 3.12 .venv/official_eval
   uv pip install --python .venv/official_eval/bin/python \
     -r infra/requirements-inference-vllm.txt
   ```

   These are observed top-level package pins, not a universal transitive lock or
   a guarantee of cross-hardware bitwise replay. The historical stage receipts
   govern exact reproduction. Some early stages use other Torch/Transformers
   stacks; do not silently rerun them with this recent inference stack.
   No environment is installed and no model is loaded by the Git setup itself.

4. Check `workspace/research_plan.md`, the relevant phase memory, and the active
   approved plan. Historical node names, absolute paths and old job IDs in source
   scripts/reports are not current infrastructure instructions. Some launchers
   require a machine-local path/node adapter; inspect before executing them.

5. Locate datasets and pinned models under the new local access policy. Restore
   the required artifact subtrees from the existing research archive separately.
   A Git clone alone cannot resume artifact-dependent experiments. Preserve
   frozen IDs, source hashes, seeds, labels and prior outputs; verify hashes
   before continuing. Do not rerun or relabel missing artifacts as a shortcut.
   Keep archive location and restore verification in local environment state.

6. Run the active stage's bounded CPU checks and required scheduled runtime
   validation. Do not run the entire historical suite blindly: some tests need
   excluded artifacts, a specific stack, scheduler configuration or GPUs.

## Migrating existing clones

If a clone has an untracked or locally modified `AGENTS.md`, back it up before
pulling the shared version. Preserve its server-specific differences in the
local `AGENTS.override.md`. Keep `workspace/dataset_inventory.md` separately
for each server. The handoff uses different run IDs and scheduler receipts on
each server while retaining checksums for the shared data.

## Work safely across servers

- Begin with `git status` and `git fetch origin`. Update a clean `main` with
  `git pull --ff-only`, then create a task branch. Use one branch per server/task.
- Commit and push small completed changes. Move work to another server by
  fetching/checking out that branch, not by copying `.git` or environments.
- Use a pull request or reviewed merge for shared `main`; never force-push it.
  If `main` moved, reconcile changes on the task branch before merging.
- A Git branch does not coordinate GPU jobs or reserve a scientific cohort.
  Assign a single execution owner/run ID before launching, check active stage
  state, and avoid duplicate inference across servers. Preserve immutable raw
  outputs in the artifact archive and publish only compact result/state updates.
- Update phase memory at research-action boundaries. Resolve concurrent edits
  explicitly; never silently replace another server's results or resource ledger.
- Keep local policies/paths/queues untracked. Before every commit:

  ```bash
  git add <explicit-reviewed-paths>
  python3 infra/check_git_payload.py
  git diff --cached --stat
  git diff --cached
  git commit -m "<type>: <purpose>"
  git push -u origin <task-branch>
  ```

The payload guard checks staged paths, file sizes, symlinks, binary content and
recognizable credential patterns without printing secret values. It is a
backstop, not a substitute for reviewing the diff. Do not use `git add -f` for
large artifacts or machine-local configuration.

## Repository map

- `code/`: reusable implementations and historical experimental components.
- `scripts/`: stage runners, analysis, validation and reporting code.
- `tests/`: CPU and stage-specific checks; additional tests live beside code.
- `infra/`: shared orchestration helpers, payload guard and local setup templates.
- `plan/`: approved plans, protocols, amendments and execution checklists.
- `workspace/phase_memory/`: stage findings, constraints, decisions and status.
- `reports/`: all Markdown summaries, research histories, per-case reviews and
  response comparisons; linked non-Markdown artifacts may require local restoration.
- `outputs/`: only selected consolidated documents; see `outputs/README.md`.

No license is inferred for the project or for third-party benchmark/model data.
Follow original dataset/model terms when accessing or transferring artifacts.
