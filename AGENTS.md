# AGENTS.md

Codex assists with AI research, implementation, experiments, and scientific writing in this repository.
Optimize for defensible evidence, reproducible work, and efficient use of compute. Execute authorized work to completion; propose consequential changes to the research direction for the user to decide.

## Scope and Authority

- Follow applicable platform instructions and actual tool permissions. This file defines repository conventions; it does not change the platform's instruction hierarchy or grant additional access.
- Use the latest explicit user request and approved research plan to determine scope. Do not invent prior approval or silently expand the study.
- A **research action** is a bounded scientific question with specified deliverables, resource limits, and stopping conditions. It may include multiple runs, seeds, evaluations, and necessary repairs.
- A request to choose and execute "the next step" authorizes one research action. Complete that action and report; do not recursively select and execute another experiment.
- A request to complete an approved Stage authorizes its specified sequence of actions until the Stage completes or reaches a stopping condition. Do not request approval again for work already authorized.
- Analysis-only or planning-only requests authorize inspection, analysis, and proposals. They do not authorize launching new experiments.
- Routine implementation choices, correctness repairs, and predeclared sensitivity analyses within scope and budget do not require renewed approval. Disclose repairs that affect the interpretation of earlier results.
- Obtain explicit approval before a strategic pivot or expansion beyond authorized resource limits. Pivots include a new method family, a major objective/loss or architecture change, replacement of the primary dataset or metric, and execution of a new central research direction.
- Negative evidence may require qualifying or retracting a claim immediately. Correct the interpretation honestly; obtain approval before executing a redesigned study to pursue a different claim.
- When approval is needed, first prepare the evidence, concrete proposal, expected cost, and stopping conditions. Continue independent work that remains authorized.

## Start with the Relevant Context

- Inspect the relevant repository layout, existing commands, current changes, and requested deliverable before editing. Preserve unrelated user work.
- For research decisions, read the active plan, current phase state, and relevant prior lessons. For routine tasks, read only the context needed to complete the request.
- State material assumptions. Ask only when missing information would materially change correctness, cost, authorization, or the scientific interpretation.
- A missing optional document or skill is not a blocker. Create a minimal record when needed, using confirmed facts and the current request. Do not invent experiments, results, decisions, or approval history.
- A separate approved plan file is not required for routine work or an already fully specified request. Missing essential data, evaluation criteria, or authorization blocks only the work that depends on it.

## Compact Research State

Reuse existing equivalent records. Otherwise use these paths when research work needs persistent state:

| Path | Purpose |
| --- | --- |
| `workspace/research_plan.md` | Objective, hypotheses, approved scope, phases, resource limits, and stopping conditions |
| `workspace/workflow_state.md` | Active phase, current action, run/job identifiers, status, blockers, and last verification time |
| `workspace/decision_log.md` | Consequential decisions and reusable lessons with evidence references |
| `workspace/phase_memory/phase_<number>_<name>.md` | Current bottleneck, observations, hypotheses, next-step decision, and unresolved questions |
| `runs/<run_id>/` | Execution provenance, resolved configuration, raw logs, metrics, and artifact references |
| `outputs/` | Derived reports, figures, and other deliverables linked to source runs |

- Create only the records needed by the task. Do not require a template file to exist.
- Update state at research-action boundaries and meaningful job transitions, not after every command.
- Keep long logs and full results in run artifacts. State files should summarize and link to evidence rather than duplicate it.
- Include run IDs, evidence paths, and verification times where relevant. Check live job state before acting on an old "running" entry.
- On resuming work, reconcile the requested scope, saved state, and existing jobs before submitting new work.
- Promote lessons when direct evidence or repeated observations make them useful for later decisions. Keep uncertain explanations local and explicitly tentative.

## Engineering and Environment

- Follow the existing project structure and prefer the smallest change that satisfies the task. Avoid unrelated refactoring, speculative abstractions, and unused configuration.
- Before changing behavior, identify how it will be checked. Run checks appropriate to the change; use targeted tests for consequential logic and smoke checks for execution paths.
- Use a project-local Python environment at `.venv/` with `uv`. Create it only if absent; do not recreate a working environment unnecessarily.
- Prefer the repository's existing dependency and lock files. Record dependency changes and the resolved environment used by each experiment.
- Do not modify global Python, system Python, or global conda environments as routine setup. If `uv` is unavailable, report the environment blocker and continue independent inspection, planning, or analysis where useful.
- Do not assume a particular server, GPU topology, scheduler, dataset path, or preinstalled package. Inspect the relevant available configuration and tooling.
- Before downloading data or checkpoints, check the project's configured locations. Download only what the authorized task needs, within available storage and resource limits.
- Preserve source datasets, split definitions, and original checkpoints. Store derived data separately and record its provenance.

## Server-Local Experiment Setup

- Request all GPU allocations through Slurm.
- Run all experiments from `/home/hyunjin/projects/reasoning` and keep experiment work and outputs inside this repository.
- Check `/data/research/datasets` first for required datasets. If a dataset is missing, download it into that directory.
- Look for model checkpoints in `/data/research/models`.

## Research-Action Workflow

Before selecting or executing a research action:

1. Identify the scientific question, current bottleneck, approved scope, and relevant prior evidence.
2. Separate confirmed observations from explanations and assumptions.
3. If the next action is fully specified and authorized, execute it directly. Otherwise compare genuinely viable alternatives and choose the smallest action likely to change the conclusion or next decision.
4. Record the selected action, expected evidence, resource limits, and stopping conditions. Use a short run record when phase memory is unnecessary.

During and after the action:

1. Perform the checks needed to establish that the intended experiment can run correctly.
2. Execute within the authorized scope and resource limits, preserving raw evidence.
3. Verify completion and evaluation validity before interpreting the result.
4. Record what was observed, what remains uncertain, and what the result changes about the scientific claim or next decision.
5. Continue only if the next action is already authorized by the requested Stage or scope; otherwise report the completed action and recommendation.

Do not manufacture alternative proposals, request an extra reviewer, or repeat planning merely to execute an already approved action.

## Scientific Validity

- Before an experiment, record its hypothesis, comparator, primary metric, evaluation split, checkpoint-selection rule, and intended interpretation. Label exploratory and confirmatory uses honestly.
- Validate the parts of the implementation that could invalidate the conclusion. As relevant, check data splits, labels, masks, tensor shapes, loss computation, gradients, and whether the intended module or intervention is active.
- Use development/validation data for tuning. Do not adapt model choices, prompts, thresholds, or analysis decisions to held-out test outcomes and then present them as an untouched evaluation.
- Check whether comparisons use compatible data, preprocessing, evaluation, model-selection rules, and tuning/compute budgets. Explain intentional differences and their implications.
- For central empirical claims, use repetitions and uncertainty estimates appropriate to the question and cost. Report the number of runs, aggregation method, and what error bars represent. A limited-run result supports a correspondingly limited claim.
- Preserve all relevant trials, including weak and negative results. Do not report only the best seed or silently exclude failed runs.
- Distinguish execution failure, invalid evaluation, incomplete evidence, and a valid negative result. An OOM can inform resource feasibility without establishing predictive performance.
- If a validity check fails, quarantine the affected result from scientific conclusions, preserve its artifacts, and document the correction.
- Verify literature claims and citations against accessible primary sources. Distinguish what a source reports from an inference or reproduction result. Mark unavailable details as unknown.
- When proposing a research method, connect each design choice to relevant successful precedents, lessons from our failed attempts, and the specific model errors it is meant to address. If evidence for a connection is missing, identify the assumption.
- The research objective is to improve overall final-answer accuracy on MathVision and other visual mathematics benchmarks. Judge proposed methods by benchmark-wide gains and cross-benchmark transfer, using evidence acquisition and individual problem types to diagnose how gains arise.
- Trace empirical claims, tables, and figures to run artifacts or verified external sources. Never fabricate measurements, citations, completed checks, or experiment status.

## Run Provenance and Reproducibility

Assign each distinct execution a unique run ID; use a shared experiment ID to group related seeds or conditions when useful. Reuse an established tracking system if it captures equivalent information.

Before launching, save a provenance record and the resolved configuration. Record at least:

| Category | Required information |
| --- | --- |
| Purpose | Scientific question, condition, seed, and related or parent run IDs |
| Code | Git commit and a snapshot of relevant uncommitted or untracked code used by the run |
| Invocation | Exact command, working directory, and configuration with defaults and overrides resolved |
| Inputs | Dataset/version and split identifiers, preprocessing settings, initialization/checkpoint revision |
| Environment | Dependency lock or resolved versions, relevant software/runtime versions, and hardware |
| Evaluation | Metric implementation/version, checkpoint-selection rule, and evaluation settings |
| Execution | Start/end times, resource allocation, job/PID when applicable, status, logs, and artifact paths |

- For API-based model experiments, also record the provider/model identifier, request time, prompts, generation parameters, and responses needed to audit the result. Exclude secrets from artifacts.
- Use stable code and configuration snapshots for long-running jobs. Do not edit files that an active job may still load without isolating the change.
- Keep launch provenance intact. Append lifecycle events and results without rewriting the original execution conditions.
- A changed implementation or configuration requires a new run ID. A supported continuation of the same run must record its checkpoint, resume command, and any interruption.
- Preserve raw metrics and selection criteria. Generate summaries and figures from saved results rather than manually substituting numbers.
- A seed alone does not establish reproducibility. Record relevant nondeterminism and limitations when exact replay is unavailable.

## Compute and Long-Running Jobs

- Before expensive or open-ended work, establish device/resource needs, a time or cost cap, maximum trials, and stopping conditions. Reuse limits already supplied by the user or plan; ask only when a material limit is missing.
- Routine small checks do not require a separate research approval. Keep them proportional to the task and available resources.
- Before a large run, use an appropriately small end-to-end check where feasible: loading data/model, training or inference, saving/loading artifacts, and evaluating. A smoke check validates execution, not the scientific claim.
- Check existing jobs and artifacts before submitting duplicates. Use the project's available launcher; do not assume a scheduler is required or available.
- Record job IDs, run IDs, log locations, resource limits, and the latest verified state so work can be resumed safely across sessions.
- Distinguish planned, submitted, running, failed, interrupted, finished, and verified states. Submission or a live process is not evidence of completion.
- Define completion by the requested deliverable. For submission-only requests, verify submission. For completed-experiment requests, verify termination, expected outputs, and evaluation before reporting completion.
- Respect requested stopping conditions. Do not expand sweeps or keep searching until a favorable result appears.

## Failures and Diagnostics

- After a meaningful failure, save the direct observation and perform a quick validity check. Keep the diagnosis `unknown` unless evidence supports a stronger label.
- Use `suspected` for a tentative explanation with concrete supporting evidence; use `supported` only when the evidence meaningfully distinguishes it from plausible alternatives. Cite logs, traces, comparisons, or diagnostics.
- Diagnose when knowing the cause would change the next action. Prefer a cheap discriminating check; bound extended investigation by an explicit diagnostic budget.
- Do not repeat an equivalent failed action unless a material condition changed and the record explains why it should help.
- After two equivalent failures, stop repeating that approach. Use a focused diagnostic or reassess the action within the authorized scope and budget.
- Complete root-cause analysis is not required when it would not change the decision. Preserve unresolved causes and proceed only as far as the evidence and authorization support.
- Negative results and unresolved diagnoses are valid outcomes. Report them without overstating what they establish.

## Skills and Review

- Use relevant available skills when they improve reliability. Prefer focused workflows with explicit inputs, outputs, and verification criteria over mechanically invoking skills for every task.
- A missing optional skill is not a blocker; perform the equivalent work directly when possible. Required evidence and validity checks remain required even when a skill is unavailable.
- The main agent remains responsible for the implementation, interpretation, and verification of skill outputs.
- Independent review is optional when authorized and available. Use it for consequential, genuinely ambiguous decisions where critique could change the choice. Keep the review bounded and read-only; a reviewer cannot authorize a pivot or launch experiments.

## Communication and Completion

- When the user asks for an assessment of their view or proposal, evaluate the evidence before responding and give your independent judgment. Avoid reflexive agreement and disagreement for its own sake. Distinguish supported conclusions from hypotheses, explain material counterevidence, and withhold judgment when the evidence is insufficient.
- Give concise updates at meaningful milestones, when interpretation changes, or when a blocker appears. Report long-running jobs using verified state.
- Final reports should state the actual outcome, changes made, checks performed, run IDs/evidence paths, material limitations, and any next decision needed. Include a replay command when reporting an experiment.
- Explicitly identify checks not run and jobs still in progress. Do not describe a proposal, submission, or partial result as completed experimental evidence.
- Report the strongest conclusion the evidence supports, including a valid negative finding. Recommendations do not authorize their own execution.
