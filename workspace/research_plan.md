# Qwen3-VL-2B-Thinking visual-evidence supervision

Train a matched three-way comparison of general SFT, ② visual premises, and
②+③ visual premises with verification witnesses. Evaluate the three final
adapters and their untrained 2B base on fixed source-development data and
MathVision free solving. Preference label ① is prepared for a separate
follow-up. [Frozen SFT design](../plan/visual_evidence_sft_20261205.md)

The current Slurm jobs continue on the source server. The same three conditions
can run under a new run ID and local Slurm allocation on a second server, using
the verified exported data and archived 4B diagnostic. Keep runs and receipts
separate. [Research and transfer handoff](../reports/research_handoff_2026-12-05.md)

# MathVision source-stroke tracing — COMPLETE (2026-11-26 KST)

Slurm 14866 completed at 04:59:52 KST (2:18:29 on 8 H100s, 18.46 allocated GPU-hours). Verified 3,040 LMMS-Eval grades, 5,384 full generations and 16-item technical smoke. Marked candidate vote 2,007/3,040 (66.02%) vs matched plain vote 1,997 (65.69%), +0.33 pp [−0.11,+0.76]. Marked standalone 1,881 vs plain 1,905. Frozen prior 1,996, native 1,887. The method supplied 21 correct candidates on 497 previously uncovered questions vs 14 plain; neither vote adopted any of them. Target 2,100 still 93 away. This requested full evaluation and source audit are complete. [Results](../runs/mathvision_trace_guides_20261126/result.md) · [Output review](../runs/mathvision_trace_guides_20261126/output_analysis/interpretation.md) · [Protocol](../runs/mathvision_trace_guides_20261126/protocol.md).

# MathVision iterative accuracy goal — PAUSED (2026-11-25T20:05:27+09:00)

The user asked to stop the current terminal-choice job, 14861. Cancelled while pending with zero GPU allocation or outputs. The iterative goal is paused. Preserve the frozen plan and the predeclared CPU control. Submit no experiment until the user requests a resume. [Workflow state](workflow_state.md).

Cycles 5–9 are complete and audited. Highest exploratory score is 65.66% (1,996/3,040) from the visible scalar candidate addition. Delaying options with strict scalar mapping gave no overall gain; many numerical results did not map. Cycle 10 tackles incomplete readout with one forced official choice after seeing the earlier evidence, preserving mapped outcomes. [Cycle 5 result](../runs/mathvision_unmarked_views_20261124/result.md) · [Cycle 6 result](../runs/mathvision_structure_readout_20261125/result.md) · [Cycle 7 result](../runs/mathvision_pixel_measurements_20261125/result.md) · [Cycle 8 result](../runs/mathvision_ocr_bindings_20261125/result.md) · [Cycle 9 result](../runs/mathvision_delayed_choices_20261125_v2/result.md) · [Cycle 10 protocol](../runs/mathvision_late_choice_readout_20261125_v2/protocol.md).

The user authorized repeating full evaluation, source-checked output analysis, and evidence-driven method revision until they ask to stop. The target is at least 2,100/3,040 correct, an absolute improvement of at least seven percentage points over the frozen Qwen3-VL-4B-Thinking native baseline of 1,887/3,040. Preserve the checkpoint, primary MathVision split, and pinned LMMS-Eval scorer. Use a single predeclared successor per cycle, with a technical smoke and at most eight H100s for eight hours per GPU cycle. Report accuracy, paired gains/losses, generation coverage, cost, and supported failure mechanisms before selecting the next change. Label iterative results on this reused benchmark as exploratory. Preserve all trials. [Relation-reading audit](../runs/mathvision_relation_reading_20261123/result.md) · [Candidate-verification audit](../runs/mathvision_candidate_consequence_20261124/result.md) · [Executable-candidate audit](../runs/mathvision_executable_candidate_20261124/result.md) · [Visual-likelihood audit](../runs/mathvision_visual_likelihood_20261124/result.md) · [Current unmarked-views protocol](../runs/mathvision_unmarked_views_20261124/protocol.md) · [Workflow state](workflow_state.md).

# MathVision relation-targeted reading — COMPLETE (2026-11-24)

The user paused the run on 2026-11-23 at 14:17 KST and later requested continuation. Resume the 5,912 remaining item–arm pairs using the frozen outputs and configuration. The remaining allocation limit is seven hours and three minutes on eight H100s within the original eight-hour total. See [workflow state](workflow_state.md) for current progress. The original scope is below.

Evaluate one frozen full-test paired comparison on Qwen3-VL-4B-Thinking. Use the identical saved native answer for all three conditions, with an additional independent sample, a generic reobservation candidate, and a relation-targeted candidate where the model chooses the required relation and source areas. Match the per-item extra generation ceiling at 40,960 tokens and share a blind selection rule. The primary comparison is final-answer accuracy against resampling. Also report the comparison to generic reobservation, correct alternative coverage, actual input/output cost, and source-checked output failures. The evaluation is exploratory on prior-exposed MathVision. Use eight Slurm H100s for a single eight-hour allocation including technical smoke. Complete all 3,040 items per arm, verify LMMS-Eval, and audit outputs. [Frozen protocol](../runs/mathvision_relation_reading_20261123/protocol.md).

# MathVision iterative improvement — COMPLETE (2026-11-23)

The best tested inference-time policy was unique plurality over the saved Qwen3-VL-4B-Thinking candidate pool, 63.16% against 62.07% native on all 3,040 MathVision test items, +1.09 pp with 95% family interval [+0.11,+1.91]. Two completed iterations compared independent image verification (62.60%) and agreement across generation families (62.76%). Output audits verified examples of recovery and shared location or relation errors. This is exploratory performance evidence conditional on the shared candidate pool. The work stopped after observing an overall gain and checking its sensitivity to correlated votes. Other benchmarks and independent generation seeds are outside this completed evaluation. [Selection result](../runs/mathvision_evidence_selection_20261123_v2/result.md) · [Generation-family check](../runs/mathvision_family_consensus_20261123/result.md).

# MathVision uncertainty-guided lookback — original scope

Run one paired Qwen3-VL-4B-Thinking evaluation on all 3,040 MathVision test questions. Use the paper's online phrase-insertion settings and public phrase examples. Compare to a greedy baseline with identical prompt, decoding and image settings, then audit output changes. The primary metric is paired overall lmms-eval MathVision accuracy. Use eight Slurm H100s for at most six hours including technical validation; preserve outcomes regardless of direction. [Run protocol](../runs/mathvision_uncertainty_lookback_20261122/protocol.md).

## Continued method development scope

After completing and analyzing Lookback, improve the existing visual-premise method, run a full MathVision evaluation, inspect outcomes, and use the evidence to select the next iteration. The goal is overall MathVision accuracy improvement on Qwen3-VL-4B-Thinking. The method should be transferable by design. Cross-benchmark evaluation is deferred by the user. Results from successive MathVision attempts are development evidence on an exposed benchmark, so preserve every trial and check seed sensitivity before treating a small improvement as reliable.

The prior full test gives an actionable opportunity for verification. Across its three intervention outputs, at least one alternative was correct for 264 of the 1,153 baseline errors. An oracle that always retained the correct baseline output and recovered any such alternative would score 2,151/3,040. This is diagnostic headroom only, computed from the saved per-item lmms-eval scores. The tested replacement policies each lost more correct answers than they rescued. The next design should retain the native answer as a real fallback and require independent image evidence when a candidate revises a premises-dependent final answer. Freeze the comparison and stopping conditions before launching that iteration. Read the Lookback traces first to determine whether in-chain revision or selection among candidate explanations is better supported.

# MathVision full-test baseline and premise checks — COMPLETE (2026-11-22)

Completed the authorized four-condition full test. The pinned lmms-eval metric scored Qwen3-VL-4B-Thinking baseline 62.07%, generic lookback 60.79%, single-premise check 59.38%, and paired-premise check 61.41%. The baseline was within 2.07 percentage points of the technical report. None of the three interventions improved overall MathVision accuracy. Jobs 14597 and 14598 completed with eight H100s per job. [Run report](../runs/mathvision_premise_20261122_v2/result.md). Earlier authorizations and holds below are historical.

# Current research status — PAUSED (2026-10-23T02:50:35.340469+00:00)

Stage14E2 reader diagnostic is complete and analyzed. The user-requested pause now applies; no further research action or GPU allocation until resume. The broad acquisition-method goal is unachieved. Fresh32evaluation remains unused. [Result and resource closure](../outputs/stage14e_readout_mechanism/v1/reports/final_diagnostic_report_v1.md). Earlier plans/states below are preserved history.

# Stage14E2 — PAUSE AFTER CURRENT EXPERIMENT

User requested pause after the running reader-mode diagnostic. Finish jobs150977/150978 and its source/paired analysis, release GPUs, then pause. No further method revision or fresh32family evaluation.

# Stage14E2 — ACTIVE continuation

The broad research goal remains unachieved. The user authorized continued method development after the completed Stage14E v1 negative cycle. Same24GPUh ceiling,7.148889charged. Next: matched deliberative source-reading diagnostic on development data, followed by evidence-driven method refinement and fresh evaluation.

[Active plan](../plan/stage14e2_deliberative_source_reading_plan_v1.md) · [Phase memory](phase_memory/phase_14e2_deliberative_source_reading.md). Earlier closure below describes the preserved first cycle only.

# Stage14E — COMPLETE / STOP (2026-10-23T01:05:50.094588+00:00)

Completed the authorized bounded research cycle: all72 SAVA postmortem,24-family diagnostic, one24-family revision and one32-family evaluation;96logical/77physical solvers,19native aliases. Acquisition M0/32 versus S1/32; M−S−3.125pp,95%CI[−9.375,0]. Final answers: N 19/32, S 20/32, M 20/32; unscorable N=0, S=0, M=0. All allocations released; new7.148889/24GPUh, historical21.365278GPUh separate. No demonstrated acquisition improvement. No further tuning or follow-on launch. OldStage14D375GPUh remains HOLD; Stage14C-V remains unfinished.

[Final report](../outputs/stage14e_acquisition_development/v1/reports/final_research_report_v1.md) · [Phase](phase_memory/phase_14e_acquisition_development.md). Earlier entries below are history.

# Stage14E — final analysis in progress (2026-10-23)

All32 acquisition records complete and96source judgments sealed before final outputs. M0/32useful acquisitions versus S1/32; no demonstrated acquisition gain. Rank0solver150713completed19physical/24logical;150791/150792/150793run remaining frozen shards on node03/02/07. CPU dispatcher accounting-lag repair preserved scientific code and all receipts. No moremethod tuning; finish response-only review, inherited scoring, casebook and24GPUh accounting. [Phase](phase_memory/phase_14e_acquisition_development.md). OldStage14D HOLD;Stage14C-Vunfinished. Earlier entries are history.

## Stage14E current execution update — 2026-10-23

The boundeddevelopmentcycle remainsauthorized/incomplete. All72failureanalysis andtwo24familydiagnostic/developmentexperiments complete. Source-Premise Ledgerselectedprospectively; separate32familyevaluationqueued as150382, withafterokCPUdispatcher150404forfourfull-capcontinuationshards. Noheldoutoutcome ornewdownstreamaccuracyyet. Actualnew0.726667/24GPUh; priorSAVA21.365278separate. Noadditionalmethodsearchafterselection. [Currentphase](phase_memory/phase_14e_acquisition_development.md).

## Active amendment — 2026-10-22
User authorized Stage14E bounded acquisition-method development through final experimental evaluation, with24 additionalGPUh and no routine approval stops. See plan/stage14e_acquisition_development_plan_v1.md. Existing SAVA72 are development data, not untouched confirmation.

Stage14D-1 closed 2026-10-22T12:41:03.833750+00:00: complete fixed72-family SAVA pilot and analysis. No positive efficacy claim; one target-selection development recommendation is recorded but not executed. [Final report](../outputs/stage14d1_sava_pilot/v1/reports/feasibility_main_v8.md). Old Stage14D remains HOLD and Stage14C-V remains unfinished.

Current execution (2026-10-22T11:12:50.214913+00:00): fixed Stage14D-1 SAVA pilot remains active; one shard complete/released, one generating. Finish existing72×6 and analysis; no follow-on. Current details: [phase memory](phase_memory/phase_14d1_sava.md).

## Stage14D-1 — family-coherent recovery running (2026-10-22T07:27:39.806407+00:00)

Jobs 149690/node06 and 149691/node03 use 48-hour limits and exit when done. v8 retains 36 complete families and rebuilds the remaining 36 under capacity-safe scheduling: 175 new physical requests; two old partial-family receipts preserved outside primary analysis. Rank0 independent technical gate passed; rank1 starting. All 72 source-query/address reviews and 24 fixed readout reviews complete before final-answer scoring. See `outputs/stage14d1_sava_pilot/v1/protocol/resumption_v8.md`. Earlier entries below are historical.

## Stage14D-1 — resumption authorized (2026-10-22T07:02:01.814908+00:00)

User requests completion and1–2dayGPUlimits. Former16hceiling superseded for fixed remainingpilot; actualaccounting continues. Preparing v7full-context admission repair and48hjobs; preserve all218logicalcompletions/helpers. See `outputs/stage14d1_sava_pilot/v1/protocol/resumption_v7.md`. EarlierHOLDstatuses below are historical.

## Stage14D-1 SAVA — incomplete; resource-feasibility HOLD (2026-10-22T06:49:53.804949+00:00)

Both main jobs ended:147582 completed216/216 logical slots;147583 failed at the worker's six-hour deadline with2/216. Total218/432 logical outputs (172 physical);36 complete families,1 partial,35 without completed solvers. All72 helper/acquisition states preserved. Observed long-context KV-cache pressure/request starvation; repeated preemption suspected, no recordedOOM. All checked sealed artifacts and completed receipts pass integrity checks.

Charged12.401667/16GPUh;3.598333remain. Missing173physical/214logical continuations estimate5.143additionalGPUh at completed-shard throughput; short-benchmark optimistic2.778h is unvalidated for long contexts. No blind retry and no newGPUjob at this check. Pilot and efficacy analysis remain incomplete. Source-only review must precede scientific answer scoring. Recovery needs a versioned cache-aware scheduling repair, independent validation, and a defensible resource estimate within an authorized ceiling. OldStage14DHOLD/14C-Vunfinished unchanged.

[Result check](../outputs/stage14d1_sava_pilot/v1/reports/result_check_20261022.md) · [Phase](phase_memory/phase_14d1_sava.md). Earlier entries below are historical snapshots, not current queue status.

## Stage14D-1 SAVA — technical PASS, scientific pilot queued

Finalv6 validation passes8/8 exactreplay,7/8 querycontract,6/7 LOCATE,31/31 READ and48/48 logicaltransports. Scientific72×6 submitted as147582/147583 (36families each), both pending dueGPU/hostRAM capacity. Node06 has one freeGPU but~5GB unallocatedRAM; technicalpeak~12.3GiB,request28G. OtherauthorizedA6000GPUsfull. Existingjobs broadened to02/03/06/07; noextraallocations. Slurm tentative startsOct21 16:32andOct23 13:33KST; verifyliveonresume. Actual4183GPUseconds=1.161944GPUh;maxreserved13.161944/16h. Frozenmainestimate9.05additionalGPUh. No scientificsolveroutcomes; fullpilot/analysisNOTcomplete. OldStage14DHOLDand14C-Vunfinishedunchanged.

Report: `outputs/stage14d1_sava_pilot/v1/reports/technical_validation_and_execution_status.md`.
Next: checkexistingjobs; completefrozenmain; source-onlyremaining64query/addressreviews and21of24fixedreadoutsample+flags; generationfreeze→inheritedscorer/responseQA→4000pairedbootstrap→H1-H4/casebook/recommendation. No routineapprovalneeded. Do notrerollunchangedhelpers orreducescientificcaps. Newrobustlauncher handlesSlurmacctvisibilitylag ifanactualinfraretry isneeded; do notcreate duplicatejobs.

# Stage14D1 SAVA — autonomous full-pilot execution active (2026-10-20T06:58:38.902214+00:00)

Latest user authorizes repair→independent validation→frozen72×6pilot→analysis without routine approval/stops, within16cumulativeGPUh (prior2709seconds). Source-reference v4 specification frozen,31independent provenance regressions and8fallback/budget tests pass. Preparing same8technical validation; no new model generation yet. Preserve old technical/no-go evidence. OldStage14DgridHOLD;Stage14C-Vunchanged.

Active: `outputs/stage14d1_sava_pilot/v1/protocol/source_reference_interface_v4.md`. Earlier statuses below are preserved history.

# Stage14D1 SAVA recovery — COMPLETE / TECHNICAL NO-GO (2026-10-20T06:36:00.572618+00:00)

Both jobs146598/146599 completed. Exact replay passes all8families with V1multiprocessing disabled, including independent original/second-seed sampled checks. Case33 directly shows equal RNG state but different logits under differing default prefill schedules. QUERY/NONE branch/syntax controls12/12, full provenance acceptance10/12. Scientific-case queries8/8JSON-valid QUERY but0/8 accepted under unchanged numeric-provenance contract; no targeted LOCATE/READ attempted. Generic G READ8/8contract-valid. Pilot remains NO-GO; no SAVA efficacy claim.268completedreceipts, originals and72-familycohort preserved. Total0.752500/2technicalGPUh; these allocations released. STOP, no new experiment.

[Final technical report](../outputs/stage14d1_sava_recovery/v1/reports/technical_recovery_final.md) · [Verification](../outputs/stage14d1_sava_recovery/v1/audit/final_result_verification.json) · [Phase](phase_memory/phase_14d1_sava.md).

Earlier entries are preserved history.

# Stage14D1 SAVA technical recovery — GPU diagnostic queued (2026-10-19T13:25:53.638251+00:00)

CPU reconstruction, pinned model/runtime, original artifact preservation and QUERY/NONE grammar checks pass. One-GPU diagnostic **146598** is pending; CPU report **146599** has a verified `afterany:146598` dependency and requests zero GPUs. Frozen same-eight matrix compares batch1/8, sampled/greedy and documented V1 scheduling; exact gate remains unchanged. Maximum additional reservation 4800 GPU-seconds; prior1421, cumulative maximum6221/7200 technical seconds. No scientific pilot or old Stage14D grid. This is a technical recovery, not evidence against SAVA efficacy.

[Recovery package](../outputs/stage14d1_sava_recovery/v1/README.md) · [CPU diagnosis](../outputs/stage14d1_sava_recovery/v1/reports/cpu_diagnosis.md) · [Phase](phase_memory/phase_14d1_sava.md).

Earlier entries are preserved history.

# Stage14D1 SAVA — TECHNICAL_STOP (2026-10-19)

Bounded attempt closed at the frozen replay gate: cache-disabled v3 matches6/8native64-token pairs; all8inputs/pixels/seeds match. Cause unresolved. V1 uncommitted helpers and v2 grammar-order defect preserved; v3 grammar fixed onCPU.72source families/432mainslots frozen but0mainruns/0answer-effect estimates.93input receipts/85completedtechnicalcalls/8interrupted;0.394722allocatedGPUh, alljobsended. No follow-on. This is not a SAVA efficacy null.

[Report](../outputs/stage14d1_sava/reports/feasibility_main.md) · [Phase](phase_memory/phase_14d1_sava.md) · [Package](../outputs/stage14d1_sava/README.md). OldStage14D mainHOLD and Stage14C-Vclosure unchanged. Earlier snapshots below are history.

# Stage14D0 visual difficulty v2 — COMPLETE / STOP (2026-10-12T03:52:51.471886+00:00)

Approved retrospective extension completed: all R150 families / 986 source annotations, 979 acquisition-eligible facts per model; F150 difficulty annotation prospectively deferred under P2.3, full inventory preserved. Global structure/context associates with expressed errors; depth and operation contrasts do not establish a stable ranking. Source-only seal, paired/weighted bootstrap analyses, sensitivities, six-case casebook and one method-design recommendation complete. Single AI reviewer; no independent reliability. Zero new GPU/model calls. Old Stage14D main remains HOLD; Stage14C-V closure unchanged.

[Report](../outputs/stage14d0_visual_difficulty/v2/report.md) · [Package](../outputs/stage14d0_visual_difficulty/v2/README.md) · [Phase](phase_memory/phase_14d0_visual_difficulty_v2.md).

Earlier entries are preserved history.

# Stage14D0 completed — 2026-10-11T22:30:23.665674+00:00

Approved v2 retrospective audit COMPLETE / STOP: 300 paired families, 600 existing native traces, source-anchored analyses A–F, five figures, local viewer and a bounded future D1 proposal. Zero new inference/GPU use. Results do not establish a Thinking perception advantage. No source/score repair or follow-on execution. Original Stage14D 1,674-continuation / 375 GPU-hour proposal remains HOLD; Stage14C-V closure unchanged.

[Audit package](../outputs/stage14d0/README.md) · [Current phase](../outputs/stage14d0/state/phase_memory.md). Earlier entries below are preserved history.

# Stage14D — preparation complete; main release pending (2026-10-11T12:06:20.261717+00:00)

Source/anchor preparation and bounded calibration complete:300 source images,414 applicable full native reviews plus whole-prefix QC,6 source-inapplicable model slots;24/24 technical calls pass and all GPUs released (0.36305556 allocatedGPU-hours). Exact main inventory1674(1196Thinking/478Instruct), preserving all2100 original slots and their inapplicability. No certified semantic CFs; nested/readout calls0.29 CPU tests and1674 input contracts pass. No scientific generation.

Revised estimate178.20linear/362.76stress GPU-hours; proposed375 total allocatedGPU-hour ceiling/up to8GPUs. Await explicit main specification/budget release and Stage14C-V final closure or explicit waiver. C-V C raw800 complete, required review/primary/final seals still absent. No follow-on authorized.

[Main review package](../outputs/stage14d/reports/stage14d_main_release_review_v1.md) · [Phase](phase_memory/phase_14d_causal_evidence_acquisition.md) · [Checklist v2](../plan/stage14d_execution_checklist_v2.md).

Earlier snapshots below are historical and superseded by this status.

# Current: Stage14C-V recovery amendment approved — 2026-10-10T03:29:51.050956+00:00

The user approved operational timeout recovery and completion of the existing R→C→closure sequence. New ceilings2,642physicalcalls/32GPUh; original2,600scientific calls, cohorts, prompts, conditions, recipes, scoring and stopping boundary unchanged. R2 recovery140116 is running after the four-call repair preflight. No follow-on stage authorized. [Phase](phase_memory/phase_14cv_blindtest_representation_contract.md).

Earlier approvals and scopes preserved below.

# Current: Stage14C-V approved; G1 passed, G2 queued — 2026-10-09T08:48:03.627798+00:00

G0 package and24GPUh ceiling approved. All300 source rereads and20CPUtests pass. Frozen1,800 R +800 C calls,20planned technical calls (max24; max2,624total attempts). PreflightGPUjobs139667/139668 pending Priority;0GPUh consumed,2GPUh reserved. CPU139674 waits for both and automatically releases only the finite R grid if technical validation passes. C still requires R scoring/primary seal. Slurm start ETA unavailable. [Stage index](../reports/stage14cv/index.md). [Phase](phase_memory/phase_14cv_blindtest_representation_contract.md).

Earlier entries below are preserved history.

# Current: Stage14C-V Gate G0 ready for review — 2026-10-09T08:21:34.050969+00:00

Stage14C remains complete and sealed. Its authorized follow-up plan's concrete G0 package is prepared: R300×3×2 plus C200×2×2 =2,600 scientific calls, at most24 technical calls, proposed24 GPU-hour ceiling. All300 source images and1,400 historical receipts checked; seven CPU tests and all source-text round trips pass. No Stage14C-V generation or GPU job. The plan explicitly requires G0 approval of the concrete formats/edit/budget before G1–G6. [Review package](../outputs/stage14c_v_blindtest_validation/summaries/stage14c_v_g0_review_package.md). [Phase memory](phase_memory/phase_14cv_blindtest_representation_contract.md).

Earlier entries below are preserved historical snapshots.

# Current — Stage14C COMPLETE / STOP — 2026-10-09T07:49:33.170079+00:00

Stage14C COMPLETE / STOP. All 4,588 unique main and 600 D1 calls completed; zero technical missingness. Primary, 89 source sensitivities, 1,200 D1 review records, five figures, accounting and final validation are sealed. All allocations released; 14.693634 observed/proxy GPU-hours. No follow-on launched.

Post-E* T−I: math +14.69 pp [12.10,17.39], MMStar +1.81 [−1.81,5.43], BlindTest lines +1.33 [−7.67,10.33]. BlindTest I net supply −21.67 pp: 104 regressions versus 39 rescues. D1 BlindTest elicitation is limited by mostly bare answers and strict spatial-unit matching; no internal-acquisition claim. One late MMStar source defect is disclosed, with original primary preserved and a negligible post-hoc exclusion effect.

Exactly one recommendation: separately approve a bounded validation of the BlindTest textual evidence representation and evidence-probe output contract. NOT LAUNCHED.

[Final report](../outputs/stage14c/summaries/stage14c_final_summary.md) · [Report index](../reports/stage14c/index.md) · [Phase memory](phase_memory/phase_14c_cross_task_bottleneck.md).

All entries below are historical snapshots.

2026-10-09T06:09UTC: Stage14C primary complete/sealed; all4588main calls scored,0technical missing. Frozen600-call D1 running on four1GPU workers139391–139394 (<=12GPUh). CPU sensitivities/figures complete. Post-E* Thinking advantage math14.69pp,MMStar1.81pp,Blind1.33pp; preserve BlindTest I netE*effect -21.67pp. MMStar nonmath sensitivity+1.86pp[-3.11,6.83]. D1 two-pass source review, technical summary and finalclosure remain. No follow-on authorized.

# Current update — Stage14C Instruct scoring sealed — 2026-10-09T05:30:53.097490+00:00

All2,294 Instruct calls are complete, raw-sealed, extracted and graded;437response-format reviews and673fixed scoring-QC cases are complete. Thinking generation remains active (2,209/2,294 at05:27UTC). Preserve fixed queues; CPU139312seals all raw outputs after the five remaining GPUjobs, and CPU139325then extracts T finals (0GPUs). T manual review/scoring and primary analysis remain before boundedD1, sensitivities and finalclosure. All171checked frozen source/code/parent hash entries match. No paired outcomes or new stage launched. [Phase memory](phase_memory/phase_14c_cross_task_bottleneck.md).

Earlier entries below are historical.

# Current update — Stage14C main running — 2026-10-09T04:45UTC

G1 and repairedG2 passed. Main3,567/4,588complete;7GPUworkers active after139239 finished/released. No main technical failures. Main outputs remain ungraded. Preserve frozen queues and recipes; then global raw seal, Instruct-first scoring, primary summary/seal, approved boundedD1 and closure. No follow-on. Detailed repairs/resources in [phase memory](phase_memory/phase_14c_cross_task_bottleneck.md).

# Current update — Stage14C G1 PASS — 2026-10-09T03:18:52.162564+00:00

Native MMStar1,000/BlindTest714; final-QC E*280/300.172-family reread complete. No model calls. Preparing authorized G2; main remains gated. [Source summary](../outputs/stage14c/summaries/stage14c_g1_source_summary.md). Earlier status entries below are historical.

# Current update — Stage14C G1 authorized — 2026-10-09T01:44:10.498655+00:00

User approved the sealed G0 package with “proceed”. Begin source-only acquisition, family audit and E* QC. No model generation until both source cohorts and technical gates pass. Preserve previous entries below.

## Current stage: Stage14C — READY FOR G0 APPROVAL — 2026-10-08T15:10:53.901939+00:00

The concrete GateG0 package is sealed: MMStar + BlindTest, up to1000native families each after conservative consolidation, E*minimum100finalQC per task or STOP, inherited4B recipes,13passingCPUtests, proposed120GPUh hard ceiling and boundedD1. No new model call, GPU allocation or dataset payload download. Actual source/QC manifests follow approval. The original plansection8 requires approval beforeG1.

[Review package](../outputs/stage14c/summaries/stage14c_g0_review_package.md) · [Phase](phase_memory/phase_14c_cross_task_bottleneck.md). Stage14B remains complete and immutable.

Earlier entries below are historical.

## Current approved action: Stage14B complete / STOP — 2026-10-08T13:50:33.598109+00:00

All 17,536 main and 9,600 fresh confirmation calls are complete, reviewed and sealed; zero technical missingness. Primary, secondary and three-seed robustness analyses, five PNG/PDF figures, resource accounting and final validation are complete. All GPU allocations and CPU jobs are released. No follow-on stage was launched.

Main paired native Thinking gain +7.20 pp (95% CI 5.67–9.08); Instruct evidence rescue 234/418 scored failures =55.98% (31 unresolved); post-evidence Thinking gain +14.69 pp (12.10–17.39). All three frozen criteria pass. Native and post-evidence gains remain positive in all three frozen confirmation seeds; this is decoding robustness, not untouched independent replication.

Exactly one recommendation: Review and authorize Stage14C task-selectivity testing, taking seed robustness and source limitations into account. NOT_LAUNCHED. No subsequent stage is authorized by this completion. [Final report](../outputs/stage14b/summaries/stage14b_final_summary.md).

Earlier entries below preserve historical plans and decisions.

## Current approved stage: Stage14B — 2026-10-05T06:53:16.097449+00:00
Establish large-scale native gain, E* rescue and post-evidence gap for pinned4B Instruct/Thinking, plus native MathVerse modality profile. Source cohorts immutable; exactly frozen300+300 multi-seed robustness. No mechanism or Stage14C launch. Execution specification: `outputs/stage14b/spec/frozen_run_config.json`; technical preflight before full run.

**Current approved action — 2026-10-04T21:47:33.853889+00:00: Stage14A COMPLETE / STOP.** All source-construction deliverables are sealed.3,040 native MATH-Vision records,1,000 E* families,788 MathVerse native families with six versions,300+300 confirmation samples. Source QC flags and alias/provenance caveats govern interpretation.0newmodelcalls/0GPUh. [Final report](../reports/stage14a/v1/index.md). No subsequent scientific stage is authorized by this completion.

**CURRENT — 2026-10-04T10:33:00.542484+00:00: Stage13D COMPLETE / STOP — POST_EVIDENCE_MECHANISM_PARTIAL.** Safe semantic23, complete13; derived−dummy=0.015384615384615385,95%CI[-0.13846153846153847, 0.13846153846153847]. Immediate-buffer n=11,meanmarginΔ=-0.3437500866976651,95%CI[-0.8068184419111772, 0.12215909090909091]. All GPUs released,4.783333GPUh;22118historical files unchanged. Exactly one recommendation,notlaunched. [Report](../reports/stage13d/v1/index.md) · [Phase](phase_memory/phase_13d_derived_state_immediate_buffer.md).

Older entries below are historical.

**CURRENT — 2026-10-04T08:25:12.879808+00:00: Stage13D SEALED / INITIAL VALIDATION.** Exact24+technical4 inherited;23safe semantic families (460calls),11MC buffer families(22pairs-condition calls),12technical requests. No Stage13D outcomes inspected. Target<8/hard12GPUh. [Phase](phase_memory/phase_13d_derived_state_immediate_buffer.md).

Older entries below are historical.

**CURRENT — 2026-10-04T07:49:46.841106+00:00: Stage13C STOP / FORCED_TRACE_CONTRACT_BLOCKED.** Exact token forcing8/8; seven complete technical responses, one interrupted. Five completed responses emit a second native close after free deliberation; no scientific calls or mechanism estimates. All GPUs released after0.307778GPUh;20,520historical files unchanged. [Report](../reports/stage13c/v1/index.md) · [Phase](phase_memory/phase_13c_buffer_vs_derived_state.md).

Older entries below are historical.

**CURRENT — 2026-10-04T07:30:06.822188+00:00: Stage13C authorized and in technical preflight.** Source-only24 + technical4 sealed; first resolved historical sources available. Forced-token GPU validation next, then source-deduction audit/initial8 gates/five-seed science under hard18GPUh. [Phase](phase_memory/phase_13c_buffer_vs_derived_state.md).

Older entries below are historical.

**CURRENT — 2026-10-04T03:41:11.757219+00:00: Stage13B CLOSED AT MANDATORY TECHNICAL STOP — CROSS_SCALE_ROLE_UNRESOLVED.**
Frozen 48-family design preserved; 48 technical calls and 72 initial-eight EQ calls completed. 2B Instruct: 14/24 pre-outcome truncations (58.3%), exceeding the 20% gate; three other capped answers retained as scoreable. 2B Thinking: 1/24 missing; 8B Instruct: 2/24 missing. Pending 8B-Thinking jobs cancelled before starting. No remaining-40 or native scientific calls, correctness analysis, tuning or follow-on. All 21 artifacts and 120 raw-response pages preserved; 19,705 historical files unchanged. All allocations released, 3.269722 GPU-hours. Exactly one recommendation: retain the confirmed 4B post-evidence result and stop scaling-based role interpretation.
[Report](../reports/stage13b/v1/index.md) · [Full responses](../reports/stage13b/v1/responses.md) · [Summary](../outputs/stage13b/v1/stage13b_summary.md) · [Phase](phase_memory/phase_13b_cross_scale_role.md).

Earlier entries are historical.

**CURRENT — 2026-10-04T03:17:08.787019+00:00: Stage13B MANDATORY TECHNICAL STOP / CLOSING ACTIVE CALLS.**
Confirmed at least5/24initial2B-Instruct calls are pre-outcome technical missing (>20percent). Pending8BThinking jobs134553/134554 cancelled; already-running2BThinking/8BInstruct batches finish unchanged. No remaining40, native science or paired inference. Final review/accounting/report pending.
[Phase](phase_memory/phase_13b_cross_scale_role.md).

Earlier entries are historical.

**CURRENT — 2026-10-04T02:54:25.247450+00:00: Stage13B PHASE0 CLOSED / PHASE1 INITIAL8 RUNNING.**
Technical48 complete:44scoreable/four2B-Instruct pre-outcome caps; backend/input checks pass. Reused4B initial8 passes.96new EQ calls submitted across2B/8B; strict>20percent missingness STOP before remaining40. Technical1.113889GPUh, allsixjobs released; up to8current GPUs,hard32GPUh. No scientific correctness opened.
[Phase](phase_memory/phase_13b_cross_scale_role.md).

Earlier entries are historical.

**CURRENT — 2026-10-04T02:25:11.378523+00:00: Stage13B APPROVED / SOURCE AND CHECKPOINT SEALING.**
Source-only48 of frozen96, separate technical4, paired2B/4B/8B; 1,440new scientific calls plus48technical, exact4B EQ reuse. Fixedrecipes, initial8 missingnessgate, target<24/hard32GPUh; no follow-on. Allsixmodels found locally; no downloads or GPUcalls yet.
[Phase](phase_memory/phase_13b_cross_scale_role.md) · [Plan](../plan/stage13b_cross_scale_thinking_role_vlm_plan.md).

Earlier entries are historical.

**CURRENT — 2026-10-03T18:06:29.900363+00:00: Stage13A COMPLETE / STOP — EQUAL_EVIDENCE_THINKING_ADVANTAGE_CONFIRMED.**
576 logical calls on exact96 families,3fresh seeds per4B variant. Primary84 complete families:+11.11pp (95% family-bootstrap CI+5.56 to+17.06);32k-comparable82:+11.38pp (+6.10 to+17.48). Missingness bounds+9.72 to+15.28pp; optional assay not triggered.185 same-agent second reviews;15,807 priorfiles unchanged. Slurm timeout13 calls recovered without changing frozen science;589 submitted attempts,8.5686 allocatedGPUh,all9allocations released. Exactlyone plan recommendation recorded,notlaunched.
[Report](../reports/stage13a/v1/index.md) · [Summary](../outputs/stage13a/v1/stage13a_summary.md) · [Phase](phase_memory/phase_13a_equal_evidence_confirmation.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T19:43:43.211610+00:00: Stage12Y-S COMPLETE / STOP — ROLE_DECOMPOSITION_UNRESOLVED.**
All approved phases closed: 640 new calls (A288/B192/C160), 288 reused Instruct screens, 177 same-agent second reviews. Access support1/5; downstream8/15 (one unresolved); state construction2/8 entered,2/6 resolved controls. No role crosses its frozen60% gate; positive families and technical missingness remain explicit. All18 artifacts/five figure pairs verified;11,478 historical files unchanged.20 GPU jobs released,10.915 allocatedGPUh. Exactly one plan-prescribed recommendation recorded; no follow-on launched.
[Report](../reports/stage12ys/v1/index.md) · [Summary](../outputs/stage12ys/v1/stage12ys_summary.md) · [Phase memory](phase_memory/phase_12ys_thinking_role_decomposition.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T12:02:42.052901+00:00: Stage12X-S COMPLETE / STOP — HELDOUT_CANDIDATE_SPARSE.**
The approved source amendment sealed 96 fresh families / 193 facts after reviewing 28 of 64 extension candidates (14 accepted; 36 unused). Original source manifests and shortfall are preserved. Phase A: 288 calls; B1/B2/B3/B4 = 13/3/3/20; oracle rescue 16/39 complete native failures (17/41 across all scoreable N−/O pairs). Phase B: 40 calls on all 20 B4 families; two scoreable C−T+ candidates (2888, 936), below the minimum three. Phase C skipped by the frozen gate; this is a yield limitation, not a portability null. All 20 artifacts, four figure pairs, 328 raw outputs and 127 second reviews are preserved. All eight jobs completed/released; 4.218611 allocated GPU-hours. One plan-prescribed recommendation recorded; no follow-on authorized or launched.
[Summary](../outputs/stage12xs/v2/stage12xs_summary.md) · [Decision](../outputs/stage12xs/v2/stage12xs_decision.json) · [Phase memory](phase_memory/phase_12xs_heldout_portability.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T10:09:30.381287+00:00: Stage12X-S RESUMED / SOURCE AMENDMENT APPROVED.** Exact next64 candidates authorized; stop at96 final-QC-passed families, then original scientific phases. v1 immutable; execution v2. No generation yet.

Earlier entries are historical.

**CURRENT — 2026-10-02T10:00:25.475655+00:00: Stage12X-S INCOMPLETE / SOURCE ELIGIBILITY BLOCKED.** All128 frozen source candidates reviewed;64initial+19reserve=83 provisional E*-eligible families,13 short of96.45 exclusions preserved;33-case conservative second check independently suffices to prove pool insufficiency (same-agent, not independent reliability). No model calls/GPU jobs;0GPUh. Next64 source-reserve amendment proposed,NOT_AUTHORIZED. Scientific outcomes not evaluated. [Summary](../outputs/stage12xs/v1/stage12xs_summary.md) · [Phase](phase_memory/phase_12xs_heldout_portability.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T09:19:04.484480+00:00: Stage12X-S APPROVED / HISTORICAL EXCLUSION AND SOURCE ANNOTATION.** Fresh96+reserve32 source-only cohort; E/N/O→B4C/T→gated portability. Fixed recipes/no retries, target<10/hard14GPUh. No generation yet. [Phase](phase_memory/phase_12xs_heldout_portability.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T03:55:28.592498+00:00: Stage12W-S COMPLETE / STOP — UNRESOLVED.** All approved phases and conditional controls closed:420 condition–seed slots,416 saved continuations,411 scoreable/nine missing;101 same-agent QC agreements. Full-state advantage3/4; derived signature2/4, below3/4 global threshold; distributed necessity unestablished because length controls are inadequate/unavailable. Order sensitivity0/4; family750 Pa/Pb/Pc=4/7→5/7→6/7, no interference/repair signature. All16 artifacts/five figure pairs and6,709 unchanged prior files verified. Allocation bounds7.6983–11.3019GPUh; resumption upper1.1736GPUh within approved≤3new/14total. All GPUs released. Exactly one recommendation recorded,NOT_LAUNCHED. [Summary](../outputs/stage12ws/v1/stage12ws_summary.md) · [Responses](../reports/stage12ws/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T03:44:00.177062+00:00: Stage12W-S A–E CLOSED / FINAL PHASE F SUBMITTED.** 21 frozen prefix replays in Slurm130922/130923, two finite1GPU workers. D completed77newcalls; retained B7 alone gives6/7 in2975and2908. E28saved,27scoreable/one capped missing. Cderivedsignature2/4; matched deletion lengths inadequate, no global mechanism claim. Approved≤3new/14totalGPUh; new committed conservative upper1.635GPUh including F. Then prescribed control reuse, final audit/report/STOP. [Status](../reports/stage12ws/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T03:06:06.157592+00:00: Stage12W-S RESUMED / PHASE C RECOVERY RUNNING.** Approved≤3additionalGPUh,totalceiling14; historicalcleanupboundsretained. Job130892runsnode07 for3firstattempts.77savedCoutputsreviewed/firstscored;4interruptedslotsregisteredmissing. No retry or scientificscopechange. ConditionalD/E/F/controls/report remain. [Status](../reports/stage12ws/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-02T01:14:38.096987+00:00: Stage12W-S RESUMED / RESOURCE AMENDMENT PENDING.** A/Bclosed; C77/84saved, reviewed and firstscored. Three firstattempts remain; four interruptedcalls will not be retried. CPUaudit/6,709historicalhashespass. NoGPUjobslaunched. Cleanup-inclusive priorallocationbounds7.01–10.13GPUh prevent verifyinghard8; boundedproposal14total/≤3newawaitsuser. [Status](../reports/stage12ws/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T14:57:59.290150+00:00: Stage12W-S PAUSED BY USER.** No active, pending or cleanup Slurm jobs. Saved A56/B154/C77 outputs preserved; incomplete. No automatic recovery/downstream launches. [Status](../reports/stage12ws/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T13:02:08.412140+00:00: Stage12W-S INCOMPLETE / CLUSTER BLOCKED.** A/B complete; C75/84 saved, reviewed and first-pass scored. Six never-started calls frozen for recovery; three interrupted calls unresolved, no retries. Old jobs130139–130141 remain COMPLETING; zero-GPU health130200 pending. No new science launched. C QC, conditional D, E/F, matched controls and final analysis remain. [Status](../reports/stage12ws/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T12:44:15.598495+00:00: Stage12W-S INCOMPLETE / PHASE C EXECUTION BLOCKED.** A56/B154complete and QC closed; A gate3/4, Bsingle-block losses≤2/7. C75/84 saved/reviewed (three prepared without results, six unprepared); no Caggregate or D–Flaunch. Three GPU jobs hitTimeLimit and remain SlurmCOMPLETING despite release request; cancelled CPUobserver also cleanup pending.285raw continuations preserved;6,709historical files/source seals unchanged. Reported runtime3.143889GPUh plus unresolved cleanup reservation. [Status](../reports/stage12ws/v1/status.md) · [Responses](../reports/stage12ws/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T11:48:19.868986+00:00: Stage12W-S A/B COMPLETE / C SUBMITTED.** 210 reviewed calls (208 scoreable/two missing); A eligibility3/4. All154 B continuations normal-stop,31 QC agreements; no single-block loss reaches3/7. PhaseC84new +28FULL aliases submitted130138–130141. Completed0.965833GPUh;hard8. [Phase](phase_memory/phase_12ws_distributed_state.md) · [Responses](../reports/stage12ws/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T11:21:54.112112+00:00: Stage12W-S A PASSED / B SUBMITTED.** A56calls,54scoreable/two caps missing; eligibility3/4. Full/Q2975=7/0,798=7/5(ineligible),750=6/0(twoQmissing),2908=7/2. B154calls submitted130097–130100;one runningnode06,three pending. A used0.5403GPUh; hard8. [Phase](phase_memory/phase_12ws_distributed_state.md) · [Responses](../reports/stage12ws/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T11:02:45.948558+00:00: Stage12W-S PHASE A RUNNING.** 27blocks/seven paired seeds frozen;56full/Q calls on Slurm130059–130062 (4GPUs);ten tests/input checks pass. Hard8GPUh;downstream gated. [Phase](phase_memory/phase_12ws_distributed_state.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T10:55:20.212635+00:00: Stage12W-S APPROVED / PREPARING.** Four frozen families; semantic blocks/seven paired seeds before56call replication gate. Target<6/hard8GPUh; no source regeneration or new cohort. [Phase](phase_memory/phase_12ws_distributed_state.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T10:13:16.824965+00:00: Stage12V-S COMPLETE / STOP — PORTABILITY_NONMONOTONIC.**162 calls reviewed,156 scoreable/six missing;full-prefix4/4,stable search2/4,one nonmonotonic/one unresolved;causal step0/2 eligible. Fresh DROP succeeds2/3 and3/3;E*+step0/3 both.16 artifacts/four figure pairs/162 responses;5,219 historical files unchanged;2.405556GPUh,all GPUs released. Exactly one recommendation recorded,NOT_LAUNCHED. [Summary](../outputs/stage12vs/v1/stage12vs_summary.md) · [Responses](../reports/stage12vs/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T08:20:08.259588+00:00: Stage12V-S FINE COMPLETE / FOLLOW-UPS QUEUED CONCURRENTLY.**114 reviewed,108 scoreable/six missing;two stable transitions29→30/735→736.12Thinking+30Instruct calls queued as129900–129903,oneGPU each. All PENDING;actual GPU usage0. Completed1.402778GPUh;committed4.402778,hard7. [Status](../reports/stage12vs/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T07:45:24.704757+00:00: Stage12V-S FINE ROUND7 RUNNING.**111 reviewed calls,105 scoreable/six missing.2975 stable29→30;2908 interval735–738,next three calls at736(job129870). Running node02 since16:44:24KST;10–20min fine/1–3h remaining stage active work excludes queues/review pauses.1.371389GPUh completed;hard7. [Status](../reports/stage12vs/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T03:20:55.327000+00:00: Stage12V-S FINE ROUND5 QUEUED.** 99 reviewed calls,93 scoreable/six missing. Intervals26–30/729–741; six next calls28/735 as129709. Slurm estimates2026-10-01T16:12:05KST start;1–3h remaining active work excludes queue/review pauses.1.228056GPUh completed; hard7. [Status](../reports/stage12vs/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T01:39:46.066388+00:00: Stage12V-S FINE ROUND4 RUNNING.** 93 reviewed calls (72 coarse+21 fine),87 scoreable/six missing. Candidate intervals22–30/717–741; six next calls26/729 as129675. CompletedGPUh1.137778. Remaining1–3h active work plus queue/inactive-agent time. [Status](../reports/stage12vs/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T01:37:48.870487+00:00: Stage12V-S FINE ROUND3 RUNNING.** PhaseA72/72 and fine15/15 reviewed; current6/6 saved, job129672 node02. Total93/93. Remaining provisional1–3h stage plus queue delays; hard7GPUh. [Status](../reports/stage12vs/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-10-01T01:22:45.835171+00:00: Stage12V-S FINE ROUND2 RUNNING.** 81 calls reviewed,75 scoreable/six missing; full-prefix replication4/4.2975 interval[0,30],2908[669,765];798 missing midpoint,750 nonmonotonic. Six next calls running as129654 onnode06. No stable adjacent step yet; hard7GPUh. [Status](../reports/stage12vs/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-09-30T15:57:39.367865+00:00: Stage12V-S COARSE COMPLETE / FINE QUEUED.** 72/72 reviewed;67 scoreable,5 pre-outcome caps missing; replication4/4. Family750 nonmonotonic;9 fine calls for other3 queued as129427.0.709167GPUh used; hard7. Remaining provisional2–4 active hours plus unknown queue delays. [Status](../reports/stage12vs/v1/status.md).

Earlier entries are historical.

**CURRENT — 2026-09-30T13:34:52.400956+00:00: Stage12V-S PHASE A RUNNING.** Four frozen families/2036 steps/72 replays;129295 running node02,129296 pending;5/72 saved. CPU observer129299 running; no automatic dependent-wave launch. Nine tests pass,5219 historical files unchanged; hard7GPUh. [Status](../reports/stage12vs/v1/status.md) · [Phase](phase_memory/phase_12vs_portable_state_localization.md).

Earlier entries are historical.

**CURRENT — 2026-09-30T13:15:23.120728+00:00: Stage12V-S APPROVED / PREPARING.** Four frozen production-support families; prospective semantic-step/role freeze before72 coarse calls, replication gate before adaptive/content work; hard7GPUh. [Phase](phase_memory/phase_12vs_portable_state_localization.md).

Earlier entries are historical.

**CURRENT — 2026-09-30T12:35:46.064019+00:00: Stage12U-S COMPLETE / STOP — STATE_PRODUCTION_SIGNAL.** All12 technical+156 scientific calls verified;152 scientific scoreable,4 pre-answer caps missing. Primary R_T→T5/5,R_T→I4/5; Q→I0/5 and both shuffled panels0/5. Production4/5; utilization/repair0/5 (no valid CoT source for strong utilization). Both secondary B1 families support production descriptively.16 artifacts/four figure pairs/156 responses;3113 historical files unchanged;4.261389GPUh,all GPUs released. Exactly one recommendation: localize portable Thinking deductions with prefix-position/content ablations; NOT_LAUNCHED. [Summary](../outputs/stage12us/v1/stage12us_summary.md) · [Responses](../reports/stage12us/v1/index.md) · [Phase](phase_memory/phase_12us_reasoning_state_transfer.md).

Earlier entries are historical.

**CURRENT — 2026-09-30T10:35:26.972213+00:00: Stage12U-S TECHNICAL_PASS / SCIENCE_PENDING.** Technical12/12 pass,zero caps,0.301389GPUh released. Frozen five B4+two B1 families/14 prefixes/156 calls; Slurm129249–129254 pending,0/156 scientific outputs,zero actual GPUs allocated. Scheduler currently estimates2026-10-02 09:52:24KST starts (subject to change). CPU-only receipt observer129255 running; manual scoring, family analysis, figures and closure remain pending. Maximum committed6.301389GPUh below hard7. [Status](../reports/stage12us/v1/status.md) · [Phase](phase_memory/phase_12us_reasoning_state_transfer.md).

Earlier entries are historical.

**Stage12U-S active — 2026-09-30T10:02:22.821218+00:00:** approved 5 B4 + 2 B1 reasoning-prefix transfer study. Source audit before two-family technical gate; no generation yet; hard7GPUh. State: workspace/phase_memory/phase_12us_reasoning_state_transfer.md.

**CURRENT — 2026-09-30T06:51:44.124135+00:00: Stage12T-S COMPLETE / STOP: THINKING_DOWNSTREAM_SIGNAL.** All61 Thinking outputs (24 reused,37 new);61 input-valid,59 scoreable,two pre-outcome caps. B1 rescue3/10 (11 frozen,one missing), B4=5/11. B1 has two T-only rescues,only one FULL-evidence signature; visual-recovery threshold not met. All16 artifacts/five figure pairs/61 responses verified;2,828 historical files unchanged. New compute1.531944GPUh;allthree jobs released. Exactly one recommendation: Thinking Equal-Evidence Oracles on rescued B4 families; NOT_LAUNCHED. [Summary](../outputs/stage12ts/v1/stage12ts_summary.md) · [Full responses](../reports/stage12ts/v1/index.md) · [Phase](phase_memory/phase_12ts_thinking_visual_evidence_recovery.md).

Earlier entries are historical.

**CURRENT — 2026-09-30T02:57:11.866679+00:00: Stage12T-S SUBMITTED / PENDING GPU.** Frozen61 families:24Thinking outputs reused,37newcalls queued in Slurm128758/128759/128760 (three1GPU120min jobs,6GPUh ceiling). New0/37;24technical labels and9/26blinded trace annotations available;correctness unopened. Scripts/checks prepared,2828historical files unchanged. Expected~2.65newGPUh;Slurm currently estimates starts October1–2KST. Stage incomplete; final analysis awaits generation and sealed reviews. [Phase](phase_memory/phase_12ts_thinking_visual_evidence_recovery.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T17:24:53.590583+00:00: Stage12C-R COMPLETE / STOP.** A: COT_RESCUE_SPARSE; B1 rescue1/10 scoreable (11 frozen,1 missing), B4=0/11; paired54 has3rescues/3regressions. B: THINKING_REGIME_VALIDATED at81920; same12=12scoreable/0caps, fresh12=11scoreable/1pre-outcome cap. No T correctness; prefix divergence prevents a pure-cap causal conclusion. All23 required artifacts and5figures complete;1979historical files preserved;2.599167new allocatedGPUh, all5jobs released. Exactly one scientific recommendation: keep Stage12B-S as main Claim1 and stop CoT rescue. Required Stage12T-S draft created, pending separate authorization; not launched. [CoT report](../outputs/stage12cr/v1/stage12cr_cot_summary.md) · [Thinking report](../outputs/stage12cr/v1/stage12tr_summary.md) · [Full responses](../reports/stage12cr/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T16:28:22.123425+00:00: Stage12C-R CoT science complete; fresh Thinking validation running.** COT_RESCUE_SPARSE (B1=1/10 scoreable, B4=0/11). T same12 CAP_EXTENSION_PROMISING:12valid/12scoreable/0caps;9 exact old prefixes,3 diverged. Conditional fresh12 launched as Slurm128156 on one GPU,81920 cap,hard2.5GPUh. No Thinking correctness. [CoT report](../outputs/stage12cr/v1/stage12cr_cot_summary.md) · [Phase](phase_memory/phase_12cr_decoupled_cot_thinking.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T16:00:33.575095+00:00: Stage12C-R CoT science complete; Thinking technical branch running.** COT_RESCUE_SPARSE: B1 rescue1/10 scoreable (11 frozen,1 missing), B4=0/11. C61valid/57scoreable/3pre-outcome caps;49new+12reuse. All26 blinded traces and47 second scores sealed;5figures saved. Cjobs released0.880556GPUh. T same12 at81920 on128080; fresh12 gated, no T correctness. [CoT report](../outputs/stage12cr/v1/stage12cr_cot_summary.md) · [Phase](phase_memory/phase_12cr_decoupled_cot_thinking.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T15:31:08.975677+00:00: Stage12C-R APPROVED / FROZEN.** Independent CoT science49new+12reused; cap-only Thinking same12 at81920 and conditional fresh12 frozen prospectively. Historical1979 files preserved. Hard limits A5/B1 2.5/B2 2.5GPUh. No Thinking correctness or follow-on execution. [Phase](phase_memory/phase_12cr_decoupled_cot_thinking.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T14:56:56.684411+00:00: Stage12C COMPLETE / TECHNICAL_STOP.** Approved sampled40960 Thinking recipe used. C: valid12/scoreable11/pre-outcome caps0 (PASS); T: valid12/scoreable10/pre-outcome caps2 (FAIL; maximum1). All24 outputs preserved; remaining98 calls NOT_RUN; correctness unopened, scientific rescue endpoints not evaluated. All1742 historical files unchanged. Slurm128009/node02 and128010/node03 released;0.703611 allocated GPUh. Exactly one recommendation recorded, not executed. [Summary](../outputs/stage12c/v1/stage12c_summary.md) · [Full responses](../reports/stage12c/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T14:19:59.194315+00:00: Stage12C SANITY RUNNING.** User-approved T sampled40960 recipe frozen prospectively.24 calls on12 identity-selected families; jobs 128009/node02, 128010/node03,two GPUs,60-minute finite limits. C32768/T40960; no correctness opened; remainder gated. Hard8GPUh. [Phase](phase_memory/phase_12c_selective_rescue_cot_thinking.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T14:05:06.737812+00:00: Stage12C APPROVED / PREPARING.** Same61 frozen families, C/T rescue of B1/B4;24-call identity-only sanity gate before98 remaining calls. T recipe precedence clarification pending before generation. Target<6/hard8GPUh; no follow-on. [Phase](phase_memory/phase_12c_selective_rescue_cot_thinking.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T12:06:58.975823+00:00: Stage12B-S COMPLETE / PROFILE_INFORMATIVE.** All 61 families / 157 facts / 183 E/N/O calls complete (72 reused, 111 new). Scoreable E60/N57/O55; native failures29/57; complete-profile failures26, B1/B2/B3/B4=11/1/3/11; oracle rescue12/26. B2 is sparse and four B1 cases have unresolved-only evidence atoms. Fresh37 sensitivity is PROFILE_SPARSE. All 407 historical artifacts unchanged; 16 deliverables and five figures complete. New compute1.467222GPUh, all four Slurm allocations released. Exactly one recommendation recorded: prompted CoT and native Thinking rescue on frozen families; NOT_LAUNCHED. [Summary](../outputs/stage12bs/v1/stage12bs_summary.md) · [Full responses](../reports/stage12bs/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T11:15:30.604027+00:00: Stage12B-S APPROVED / PREPARING.** User authorizes full61-family scientific profile under frozen pathology-aware rule; reuse72calls,generate111. Correctness remains closed until all generation/integrity review is complete. Hard7GPUh. [Phase](phase_memory/phase_12bs_full_scientific_failure_profiling.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T11:01:30.232324+00:00: Stage12B-R COMPLETE / VALIDITY_REPAIRED.** Fresh 12 families × E/N/O = 36 calls. Input integrity 12/12 in every arm; scoreable E12/N11/O11; pre-outcome truncations E0/N1/O1. Two additional O caps retain scoreable answers. R1–R5 are preserved independently. No correctness or bottleneck estimates. All 192 historical artifacts unchanged. Slurm127673/node03 and127674/node02 completed and released; 0.602778 GPU-hours, below 1.0 hard limit. Full profiling NOT_LAUNCHED; section21 requires separate authorization. [Report](../outputs/stage12br/v1/stage12br_summary.md) · [Full responses](../reports/stage12br/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T10:31:17.831561+00:00: Stage12B-R validation RUNNING.** 12fresh families×E/N/O; Slurm127673/node03 and127674/node02,2GPUs total; unchanged4B runtime/prompts/caps. Input integrity and scoreability gate; pathology retained. No correctness/full profiling; hard1GPUh. [Phase](phase_memory/phase_12br_pathology_aware_validity_repair.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T10:18:01.808939+00:00: Stage12B COMPLETE / TECHNICAL_STOP.** Fixed12×E/N/O36calls saved. E12/12parseable PASS; N12/12finals,0caps,4severe cycles FAIL; O11/12finals,0caps,3severe cycles FAIL. No task/evidence correctness opened; remaining147calls NOT_RUN. All61families/157facts preserved. Slurm127607/node02 and127608/node03 completed; both released;0.389167allocatedGPUh. [Report](../outputs/stage12b/v1/stage12b_summary.md) · [Full responses](../reports/stage12b/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T10:01:17.262729+00:00: Stage12B APPROVED / PREPARING TECHNICAL GATE.** Frozen61families/157facts,4B Instruct E256/N32768/O32768; oracle review61+13 complete. Same deterministic12 technical families; no scientific correctness before gate. Hard8GPUh. [Phase](phase_memory/phase_12b_visual_failure_bottleneck_profiling.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T08:21:35.016310+00:00: Stage12A-R COMPLETE / D_INVALID.** Fixed12 D development:0/12 format-valid,6/12 substantive visible reasoning,3/12 committed finals,9/12 caps,0 severe repetitions. Required immediate stop: C0/C1 and frozen fresh12 validation NOT_RUN; no correctness or scientific rerun. All61 families/157 E* facts and Stage12A artifacts preserved.0.123333 allocated GPUh; Slurm127373/node07 completed and released. [Report](../outputs/stage12ar/v1/stage12ar_summary.md) · [Responses](../reports/stage12ar/v1/index.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T08:11:49.348221+00:00: Stage12A-R approved / frozen technical contract validation.** Development12 unchanged; fresh validation12 sealed before generation,5MC/7open. Run fixed D64 first; conditional C0/C1 at32768; no E,correctness or scientific rerun. Hard2.5GPUh. [Phase](phase_memory/phase_12ar_answer_only_reasoning_contract_validation.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T07:45:21.991573+00:00: Stage12A COMPLETE / prescribed TECHNICAL_STOP.** Initial36 plus one permitted24-call D/C wording repair saved. Final gates: E11/12 schema PASS; D9/12 native answers with3 intermediate calculations FAIL; C8/12 committed finals,4 caps,6 severe repetitive cycles FAIL. All61 families/157 E* facts and original spec/clarification preserved. No correctness opened; P1–P4 and scientific GO/NO-GO NOT_ESTIMATED. Remaining49 families NOT_RUN. 0.500278 allocated GPUh; all GPUs released. [Report](../outputs/stage12a/v1/stage12a_summary.md) · [Raw-response comparison](../reports/stage12a/v1/index.md). No follow-on launched.

Earlier entries are historical.

**CURRENT — 2026-09-29T07:30:31.241758+00:00: Stage12A bounded technical repair running.** Initial36 outputs preserved; E passes, D/C fail. One authorized wording repair on same12 cases; Slurm127259/node02,1GPU,30-minute finite limit. Correctness remains unopened. [Phase](phase_memory/phase_12a_multimodal_lost_keys_pilot.md).

Earlier entries are historical.

**CURRENT — 2026-09-29T07:07:33.872924+00:00: Stage12A technical validation ready.** User-approved native-answer clarification sealed before outcomes;36 calls on fixed12 cases; all61/157 source facts preserved. No primary correctness opened.

Earlier entries are historical.

**CURRENT — 2026-09-29T06:54:37.096473+00:00: Stage12A approved / source preflight complete; output-contract clarification pending.** All61 Stage11A families and157 facts preserved;24 multiple-choice/37 open-ended. No GPUs allocated. [Phase](phase_memory/phase_12a_multimodal_lost_keys_pilot.md).

Earlier entries are historical.

**CURRENT — 2026-09-28T16:27:34.723462+00:00: Official Qwen3-VL MathVision technical audit COMPLETE / STOP: OFFICIAL_PROTOCOL_STILL_INVALID.** Official fixed12 sanity: Direct 7/12 committed finals, 5 caps, 5 repetition pathologies; Thinking 12/12 finals, 0 caps, 0 pathologies. Allocated 0.571111 GPUh; all stage GPUs released. Conditional ablation NOT_RUN. No accuracy-based selection. Claim3 primary/oracle/CoT/reserve remain NOT_RUN. No follow-on launched. [Report](../outputs/qwen3vl_official_eval/v1/qwen3vl_official_sanity_summary.md) · [Phase](phase_memory/phase_qwen3vl_official_eval_audit.md).

Earlier entries are historical.

**CURRENT — 2026-09-28T15:45:47.706454+00:00: Qwen3-VL official MathVision protocol AUDIT ACTIVE.** User-authorized baseline validation only, exact12 nonprimary cases, hard3GPUh, no Claim3 rerun. [Phase](phase_memory/phase_qwen3vl_official_eval_audit.md).

Earlier entries are historical.

Stage11C-R COMPLETE / prescribed nonprimary technical STOP (2026-09-28T15:28:03.193796+00:00). Historical12/12 replay exact; bounded sampling-only diagnostic resolves2/2 greedy loop/cap cases. Original12 nonprimary families×T/D at recovered40960cap yield Thinking1/12 and Direct4/12 cap hits; completion gate fails. Frozen80 primary/40 reserve/E*/subsets unchanged,160 primary calls and oracle/controls NOT_RUN. P1–P3 NOT_ESTIMATED. All GPUs released;5.875278 allocatedGPUh. No follow-on launched.

[Report](../outputs/stage11cr/v1/stage11cr_summary.md) · [Phase](phase_memory/phase_11cr_technical_repair_frozen_rerun.md).

Earlier entries are historical.

Stage11C COMPLETE / prescribed technical STOP (2026-09-28T13:51:23.239244+00:00).250 sources reviewed twice,120 eligible;80 primary/40 reserve sealed before outcomes.48 calibration calls and32 native completion-gate calls preserved. Native cap hits Thinking16/16,Direct15/16 at8192; remaining128 native calls, oracle and conditional blocks NOT_RUN. P1–P3 NOT_ESTIMATED; Claim3 unresolved. All GPUs released;3.583889 allocatedGPUh. No follow-on launched.

[Report](../outputs/stage11c/v1/stage11c_summary.md) · [Phase](phase_memory/phase_11c_thinking_instruct_lifecycle.md).

Earlier entries are historical.

**CURRENT — 2026-09-28T08:36:21.424232+00:00. Stage11B COMPLETE / STOP: NO_GO.** Source128 reviewed twice,49 E*-eligible. Five frozen strata fail source eligibility; remaining levels3–4 stratum36/88 cannot attain12 forward discordances: maximum9, or10 granting flagged answer ambiguity.68 native outputs reviewed (58 required);61 capped/no-final. Full-cohort accuracy and causal oracle endpoints are not estimated. Held-out/oracle/controls NOT_RUN. All GPUs released;5.499444 allocated GPUh. Required artifacts/five figure pairs and closure audit complete. Exactly one recommendation in the report; no follow-on launched. [Report](../outputs/stage11b/v1/stage11b_summary.md) · [Phase](phase_memory/phase_11b_harder_mathvision_equal_evidence_oracle.md).

Earlier entries are historical.

**2026-09-28T06:12:22.593884+00:00 — Stage11B user-approved: execute plan/stage11b_harder_mathvision_equal_evidence_oracle_plan.md. Discovery must pass all gates before held-out equal-evidence oracle; no automatic benchmark search.**

**CURRENT — 2026-09-28T03:44:11.667130+00:00.** Stage11A COMPLETE / STOP: **NO_GO**.61/128 prospectively eligible families;183 native reviews and183 short probes. Thinking/CoT native accuracy25/61 versus17/61; of12 Thinking-gain families, only4 uniquely localize (availability1/native-access1/downstream2),8 mixed. Required minimum8 informative families not met; native agreement kappa0.886. Four figures/14 artifacts and provenance/numeric/seal-order audits pass.0.450278GPUh, all GPUs released. No optional oracle pilot or Stage11B. [Report](../outputs/stage11a/v1/stage11a_summary.md) · [Phase](phase_memory/phase_11a_visual_evidence_bottleneck_census.md).

Earlier entries are historical.

**CURRENT — 2026-09-28T01:29:57.971133+00:00.** Stage11A authorized/active: blinded E* identifiability census over128 matched MathVision families, then native-state review and at most192 explicit probes. No model-outcome selection, full baseline regeneration or automatic Stage11B. Hard cap2.5GPUh; zero GPUs allocated during annotation. [Phase](phase_memory/phase_11a_visual_evidence_bottleneck_census.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T16:34:52.824632+00:00.** Stage10C COMPLETE / STOP, **Outcome D**. Frozen 16 trajectories, 80 local continuations plus paired native-span NLL. P1 +12.5pp, P2 +0.3996 nats/token, P3 +6.25pp, P4 +0.1772; only P2 multiplicity-adjusted interval excludes zero. MathVerse behavioral signs oppose MathVision; historical-faithful P3=0 and deletion checks fail. No reserve or optional controls. Three technical cases and final audit pass; 11 artifacts/four figure pairs, 0.120833 GPUh, all GPUs released. Recommendation: stop reopening branch and finalize the established transition plus separate source-retargeting account; no follow-on launched. [Report](../outputs/stage10c/v1/stage10c_summary.md) · [Phase](phase_memory/phase_10c_causal_visual_reopening.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T16:04:14.543397+00:00.** Stage10C approved and active: exact24 Stage10B gap-sensitivity cases frozen,8+8 balanced primary and8 reserve; image-grounded local outcomes and24-token PRE/POST masks preparing. Historical sampling differs from required greedy local assay; fresh local no-op baseline will be explicit. No GPU allocated yet. [Phase](phase_memory/phase_10c_causal_visual_reopening.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T15:45:21.696115+00:00.** Stage10B COMPLETE / STOP: **Strong GO** under the frozen candidate-yield gate.224 existing Thinking trajectories;37 new-demand C1–C4 cases,26 C1–C5 candidates (MathVision15/128, MathVerse11/96), pooled11.6% [8.0,16.5]. Raw clean agreement95.5%, kappa0.738; onset36/45, matched availability93.3%/kappa0.785. All primary cases S1;5 trajectories have secondary S3, no S2. This is passive candidate evidence, not causal reopening.14 passive repairs used0.016667GPUh; no new generation; all GPUs released. Twelve artifacts/four figure pairs and audit complete. Exactly one recommendation: bounded causal reopening test on frozen clean cases; **not launched**. [Report](../outputs/stage10b/v1/stage10b_summary.md) · [Phase](phase_memory/phase_10b_recurrent_visual_demand_census.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T15:37:52.056113+00:00.** Stage10B semantic adjudication sealed:224 trajectories,37 C1–C4 positives. Historical routing supports15 MathVision clean candidates. One Slurm A6000 on node07 (job125272) performs passive reconstruction for14 frozen missing/localizable MathVerse trajectories; no new generation, hard50min allocation. Independent C5 review and final census remain. [Phase](phase_memory/phase_10b_recurrent_visual_demand_census.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T14:44:35.188730+00:00.** Stage10B active:224 existing native2B Thinking trajectories (MathVision128, MathVerse96),3,803,022 reasoning tokens. Corpus/semantic/C5 definitions frozen; two independent semantic reviews running before routing reveal. Census only, no causal interventions/new generation; zero GPUs allocated. [Phase](phase_memory/phase_10b_recurrent_visual_demand_census.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T12:24:33.595293+00:00.** Stage10AR COMPLETE / STOP, Outcome A. On24 successful independent images, necessity decrease P1=+29.17pp and text-sufficiency increase P2=+95.83pp; evidence-resolution P3=+41.67pp/P4=+45.83pp. All4 multiplicity-adjusted intervals above0; attribute/leave-out gates pass. Optional12-image A3 edits follow CF count9/12 versus3/12 original and1/12 sham. Reserve unused.190 new continuations,0.552778 GPUh including the preserved optional display-metadata failure/repair; all GPUs released. Eleven artifacts/four figures and separate arithmetic/provenance audit complete. One recommendation: promote the bounded functional phase framework and next test controlled recurrent demand; **do not launch that next task**. The successful counting cohort, standard masking and512-token limits remain explicit. [Report](../outputs/stage10ar/v1/stage10ar_summary.md) · [Phase](phase_memory/phase_10ar_phase_transition_localization.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T11:48:03.443352+00:00.** Stage10AR approved and active: prospectively freeze24 successful-image trajectories plus8 reserve and A0–A4 semantic anchors, then paired necessity/sufficiency localization. Prior Stage10A evidence preserved. Up to8 GPUs through Slurm; no new dataset/model or FULL baselines. [Phase](phase_memory/phase_10ar_phase_transition_localization.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T10:45:59.465004+00:00.** Stage10A COMPLETE / STOP, Outcome C. Text-only16/24→20/24 (+16.67pp [4.17,33.33]); visual-necessity decrease0. CF text redirects13/24 versus0/24 original/sham; post2×2 does not support text dominance (text−image−0.333 [−0.833,0.083]). No full handoff claim.264 new generations,0.402 GPUh,16 tests and independent audit pass. All GPUs released; ceiling remains up to8. No reserve/bridge/Stage10B. [Report](../outputs/stage10a/v1/stage10a_summary.md) · [Phase](phase_memory/phase_10a_perceptual_textual_handoff.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T10:26:32.545677+00:00.** Stage10A Gate A passed via text sufficiency only: post−pre +16.67pp [4.17,33.33], visual-necessity decrease 0pp [0,0]. All144 paired-anchor continuations are sealed. Frozen24-image emit text edits now run on four Slurm GPUs (node06/node07),72 new and24 exact originals reused. No full handoff claim;2×2 requires Gate B. [Phase](phase_memory/phase_10a_perceptual_textual_handoff.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T09:56:14.122572+00:00.** Stage10A active: freeze semantic fact anchors and24-image primary/8-image reserve from existing native Thinking FULL traces; then fresh text-only replay and cached image-off before Gate A. User ceiling now8 GPUs, scheduler/Slurm only, within stage compute caps. [Phase](phase_memory/phase_10a_perceptual_textual_handoff.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T04:58:23.950354+00:00.** Stage9A.5 COMPLETE / STOP. Thinking FULL58/64 valid. Standard ZERO/64/128 damage26.5625/18.75/1.5625pp; both4B arms first preserve128. Primary Thinking−CoT128 difference3.125pp [0,7.8125]. **Null-sink Thinking128 fails preservation:**10.9375pp [3.125,21.875], all7 losses lack final answers at512. No robust Thinking-specific prolonged claim; no256/relative/reserve.337 new generations,0.682GPUh; all GPUs released. One recommendation: retain native dynamic visual re-access and distinguish use from necessity. No follow-on launched. [Report](../outputs/stage9a5/v1/stage9a5_summary.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T04:44:57.407632+00:00.** Stage9A.5 FULL valid:58/64 correct,64/64 native reasoning,62/64 valid final,3/64 capped. Eight V1-V6 validations pass. ZERO/64/128 runs on four Slurm A6000 workers;168 new continuations plus24 exact FULL reuses. No optional extension selected. [Phase](phase_memory/phase_9a5_thinking_finite_access.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T04:31:19.038303+00:00.** Stage9A.5 active: native4B Thinking FULL validity at512 tokens first, against immutable Stage9A.4 CoT reference. Inputs/protocol freezing; no masked science before gates. Up to4 authorized A6000 GPUs through Slurm; native DeepStack unchanged. [Phase](phase_memory/phase_9a5_thinking_finite_access.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T03:45:15.232826+00:00.** Stage9A.4 COMPLETE / STOP, Outcome B. Qwen3-4B FULL45/64 valid; ZERO damage26.56pp, token64 damage12.50pp, token128 damage−1.56pp [−4.69,0]. Select128; no256/reserve. Null-sink128 damage3.125pp [0,7.8125], qualitative support with preservation uncertainty. All GPUs released;341 new scientific generations,0.562GPUh. One recommendation: characterize the Qwen2.5→Qwen3 regime shift before Thinking attribution. No next action launched. [Report](../outputs/stage9a4/v1/stage9a4_summary.md).

Earlier entries are historical.

**CURRENT — 2026-09-27T03:22:21.287028+00:00.** Stage9A.4 authorized: frozen task,4B-Instruct/512cap FULL validity first, then gated finite-access64→128→256. At most4 available A6000 GPUs via scheduler; old Stage9A.3 preserved. Input hashing and CPU gate tests precede FULL-only validation. [Phase](phase_memory/phase_9a4_qwen3_4b_finite_access.md).

Earlier entries are historical.

**CURRENT — 2026-09-26T17:10:02.265640+00:00.** Stage9A.3 COMPLETE / STOP at Qwen3 FULL-validity gate. Qwen2.5 calibrated on48 images: zero-access damage21.88pp; all-layer/token64 damage−1.04pp,99.35% bootstrap stability; bounded null-sink supports the pattern. Qwen3 FULL20/64 correct and56/64 CoT fails; no masked Qwen3 grid and no generation-level inference. Approximately1.88GPUh; all GPUs released. One recommendation: separately repair/validate Qwen3 FULL baseline. No next experiment launched. [Report](../outputs/stage9a3/v1/stage9a3_summary.md).

Earlier entries are historical.

**CURRENT — 2026-09-26T14:22:11.491964+00:00.** Stage9A MAIN ANALYSIS COMPLETE / CONTROLS QUEUED.1904 main continuations reviewed/scored,2138 logical rows exported,50 local readouts summarized,seven focused checks plus independent arithmetic/hash validation passed;five PNG/PDF figures ready. All four primary scalar Thinking−CoT contrasts include zero. P2−2.34pp;P3+10.71pp on28 families,0 without algebra. Reserve/query-text gates fail. 87 unchanged null-sink controls submitted as Slurm124266–124273;all currently pending,zero GPUs allocated. First4 flexible authorized A6000 nodes,extra4 node02;8 ceiling. Controls,control review and final closure remain;this is not full-stage completion. [Main report](../outputs/stage9a_dynamics/amendment_v1/stage9a_summary.md).

Earlier checkpoints below are historical.

**Current execution checkpoint — 2026-09-26T12:07:28.611200+00:00.** Stage9A amended MAIN GENERATION COMPLETE / REVIEW PENDING.1904/1904 continuations (1896 new,8 reused),192/192 family-arm task bundles and50/50 local readouts complete. All64 main families retain the full frozen three-arm design; no early-stop reduction was applied. Last worker completed2026-09-26T09:33:08.931252+00:00 (18:33KST). All8 workers succeeded and released GPUs; live Slurm queue empty. Generation/receipt/scientific-source hashes verified with no errors. Scientific scoring/inference,87 deferred controls,final figures/report remain. [Evidence](../outputs/stage9a_dynamics/amendment_v1/stage9a_summary.md).

Earlier checkpoints below are historical.

**Active resource amendment — 2026-09-25T01:32:39.039435+00:00.** Stage9A resource amendment:8 main GPUs RUNNING. Added node02 workers122753–122756; retained121814(node02),121805/121806(node07),121996(node06). Coordinator122752 enforces8 including pending and restricts future added workers to node02. All50 readouts complete; same frozen1904 main queue and87 deferred controls. Remaining compute estimate231GPU-hours /29h with8GPUs (planning20–43h), plus review/queue time. [Resource addendum](../plan/stage9a_resource_addendum_8gpu_20260925.md).

Earlier entries below are historical.

**CURRENT — 2026-09-24T08:23:11.658176+00:00: Stage9A compute amendment v1 RUNNING:64 metadata-stratified main families,1904 main continuations (8 reused;1896 initially unfinished),87 controls deferred until main results,50 unchanged local readouts. All78 old continuations preserved; old workers121703–121706 and coordinator121713 stopped. Three node07 GPUs now run main/readout jobs121805,121806,121804; CPU coordinator121807. Estimated remaining277GPU-hours (planning194–415); about4 compute days at3GPUs, excluding review/queue delays. No scientific outcomes used for amendment.** [Amendment](../outputs/stage9a_dynamics/amendment_v1/stage9a_compute_amendment_v1.md) · [Progress](../outputs/stage9a_dynamics/amendment_v1/stage9a_summary.md) · [Phase](phase_memory/phase_9a_access_dynamics.md).

Earlier checkpoints below are historical.

**CURRENT — 2026-09-24T06:54:05.843128+00:00: Stage9A VAB necessity plan authorized; preparing.** Read paper v2; freeze synthetic generator, exact mask indexing, gates and full grid before inference. Prior Stage9A native-usage study remains completed/preserved. [Phase](phase_memory/phase_9a_vab_necessity.md) · [Protocol](../plan/stage9a_vab_execution_protocol_v1.md).

Earlier checkpoints below are historical.

**CURRENT — 2026-09-24T06:07:45.492795+00:00: Stage 9A COMPLETE / STOP. All 384 native trajectories, 700 semantic reviews, 610 source/readout reviews, 384 answer reviews and 50 causal checks complete; 13 artifacts, five figures and 18 focused tests verified. Zero of four primary contrasts supports the proposed positive Thinking-specific regime; nine length-matched families and causal samples 16/16/18 limit inference. Exactly one recommendation: stop the Stage 9 bottleneck/bypass branch and retain reasoning-conditioned dynamic visual retrieval. All GPUs released; no follow-on launched.** [Report](../outputs/stage9a/v1/stage9a_summary.md) · [Phase](phase_memory/phase_9a_thinking_vs_cot.md).

Older entries below are historical.

**CURRENT — 2026-09-24T04:42:48.908068+00:00: Stage9A NATIVE COMPLETE / REVIEW PENDING.**384/384 trajectories,128 per arm; last generation12:13:49KST and exports12:14:51KST September24. All four jobs succeeded and all GPUs released. Three parquet hashes/128-family coverage per arm and384 review packets verified.72 outputs reached the unchanged40960-token cap (Direct34, CoT24, Thinking14); no failure receipts. Stage9A scientific work remains: semantic review, eligible causal pilot, family/length analyses and final report. [Status](../outputs/stage9a/v1/stage9a_summary.md).

Older entries below are historical.

**CURRENT — 2026-09-23T07:53:04.025557+00:00: Stage9A prepared / waiting for usable GPU capacity.**128 frozen families,384 native tasks, both local checkpoints,10 CPU checks passed. Node07 was user-authorized, but Slurm120840 stalled in startup filesystem/RPC I/O before model loading; cancelled and GPU released. No native trajectories yet. A bounded72h coordinator now checks node02/node03/node06 and will run preflight then up to4 native workers as capacity becomes available. Node07 needs evidence of restored startup access before reuse. Semantic reviews, causal validation and analysis remain. [Phase](phase_memory/phase_9a_thinking_vs_cot.md) · [Status](../outputs/stage9a/v1/stage9a_summary.md).

Older entries below are historical.

**CURRENT — 2026-09-23T07:38:14.513309+00:00: Stage9A authorized and preparing.**128 unused MathVision families × Instruct Direct / Instruct CoT / native Thinking; BF16 frozen native inference. CPU tests5/5 pass. GPU parity preflight then384 trajectories; available authorized nodes only, maximum4 GPUs. Both models/data already local. Demand review, causal validation and final length-controlled analysis remain. [Phase](phase_memory/phase_9a_thinking_vs_cot.md) · [Protocol](../plan/stage9a_execution_protocol_v1.md).

Older entries below are historical.

**CURRENT — 2026-09-22T03:18:59.890142+00:00: Stage8B Block3B COMPLETE / STOP at the prescribed sparse-coverage and inconclusive-result boundary.** All 148 T anchors reviewed and sealed; 16 full remainders, 132 reference-window reviews. Three correction witnesses, two mutation witnesses; unknown lineage retained. The 128-token retrieval contrast includes zero after controls; mutation/wandering intervals are unreliable and refresh coverage is insufficient. All 11 outputs, six figures and seven focused checks complete. CPU-only Slurm119818/119819 on node02 completed; zero GPUs used or allocated. No further research action launched. [Summary](../outputs/stage8b_block3b/v1/stage8b_block3b_summary.md) · [Phase](phase_memory/phase_8b_block3b_post_read.md).

Older entries below are historical.

**CURRENT — 2026-09-22T01:45:25.268824+00:00: Stage8C v3 authorized action complete at plan §18 development stop.** All three gains fail the frozen accuracy and rescue-balance criteria. Dose=null; held-out512/timing256/local-read128 and extension not run. One recommendation: close gain branch and return Block3B for user selection; do not execute a new action automatically. [Summary](../outputs/stage8c_v3/v1/stage8c_v3_summary.md) · [Phase](phase_memory/phase_8c_v3_fp32_visual_gain.md).

Older entries below are historical.

**CURRENT — 2026-09-20T05:09:09.078330+00:00: four-GPU FP32 resume, Slurm118545.** User-requested cancellation of118529 complete; zero completed and two interrupted attempts preserved. Same512 frozen dev tasks run in dev_four_v1 on four node02 GPUs/16CPUs/160G, one worker/GPU. FP32 settings, seeds, detector, doses and cohorts unchanged. [Amendment](../plan/stage8c_v3_four_gpu_resume_v1.md). Older entries are historical.

**CURRENT — 2026-09-20T04:44:10.787638+00:00: Stage8C v3 authorized.** Direct full-FP32 empirical intervention supersedes BF16 repair and technical-validation prerequisites. Reuse frozen dev128/test512/subsets and detector as a fixed policy. Execute conditional stages under `plan/stage8c_v3_fp32_direct_retrieval_gain_plan.md`; no automatic Block3B. Older entries are historical.

**CURRENT — 2026-09-20T04:21:34.878226+00:00: Stage8C-R COMPLETE / STOP.** Bounded repair fails unchanged V3 (.25 max abs vs .125). Eight fixed cases and original cohorts preserved. Exactly one recommendation: stop intervention branch. Dev128/full fresh V1–V6 not run; no Block3B. [Report](../outputs/stage8c_repair/v1/stage8c_repair_summary.md). Entries below are historical checkpoints.

**CURRENT — 2026-09-20T03:59:20.995385+00:00.** User authorizes plan/stage8c_repair_visual_decomposition_revalidation_plan.md. Preserve original Stage8C v2 study; conditional resume at dev128 only after all technical checks pass.

**CURRENT — Stage8C v2 STOP at technical V3 (2026-09-20T03:15:01.201602+00:00).** Frozen dev128/test512 and subsets preserved. Both audited prefixes fail predeclared BF16 visual decomposition tolerance; zero scientific runs, no dose. All GPUs released. [Report](../outputs/stage8c_v2/v1/stage8c_v2_summary.md). No Block3B or follow-up launched.

**CURRENT — Stage8C v2 approved 2026-09-20T02:47:48.058077+00:00.** Execute `plan/stage8c_v2_retrieval_triggered_visual_gain_large_diverse_plan.md`, exactly2 node02 GPUs, bounded conditional gates; no automatic Block3B. Implementation definitions:`plan/stage8c_v2_execution_protocol_v1.md`. Prior Block3A remains complete/preserved.

**Current — 2026-09-19T16:15:00+00:00 (2026-09-20 KST): Block3A COMPLETE / STOP.** All128 reviews sealed;4 same-item pairs/3 independent families fail the frozen20/16 yield minimum. New source-routing replication and causal assays were not run; no causal null/equivalence claim. Eight required outputs/five figures complete and validated. Exactly one recommendation: stop routing branch under the current frozen cohort, preserving Block2 descriptive evidence. GPUs released; zero remaining authorized compute. No expansion or Block3B. [Final report](../outputs/stage8b_block3a/v1/stage8b_block3a_summary.md). All subsequent entries are preserved historical checkpoints.

**Historical — 2026-09-19T15:30:02.213604+00:00.** Block3A native generation complete and verified (128 trajectories). Semantic annotation and frozen yield/replication gates remain pending; conditional causal work has not started. GPUs released. Scientific scope unchanged. See `outputs/stage8b_block3a/v1/audit/resume_four_v1/completion_summary.md`.

**Latest — 2026-09-19T11:36:19.263618+00:00.** User resource amendment: cancel two-GPU118099 and resume the identical Block3A native queue on four node02 GPUs via Slurm118116. Preserve14 completed trajectories; run114 unfinished tasks. Scientific plan and all gates unchanged. See `plan/stage8b_block3a_four_gpu_resume_v1.md`.

**Active — 2026-09-19T10:19:42.774627+00:00: Block3A user-approved.** Execute the supplied routing causal test with two node02 GPUs; 32 frozen items/four new seeds; same-item gates before intervention. Protocol: `plan/stage8b_block3a_execution_protocol_v1.md`. No Block3B. Earlier entries are historical.

**Current — 2026-09-19T09:08:09.965700+00:00: Stage8B Block2 COMPLETE.** Exact456-event review and21 passive source replays;12outputs/fivefigures validated. Seventeen L- events fail the24-event gate: source routing is a descriptive candidate only, not a robust/causal stage diagnosis. Two node06 GPUs released after Slurm118076. One future Block3 emphasis:post-read recovery/evidence use after weak source separation. STOP; no next experiment launched. [Report](../outputs/stage8b_block2/v1/stage8b_block2_summary.md). Older entries below are historical.

**Current — 2026-09-19T07:54:24.514020+00:00:** User authorizes exact Block2 local-read plan on256 frozen items/456 review events, two GPUs/node06 through scheduler+Slurm. Annotation sealing precedes observational source replay; no causal intervention or Block3 execution. Earlier entries are historical.

**Current checkpoint — 2026-09-19T07:27:35.846492+00:00: Stage8B Block1 COMPLETE.** Exact256 shared cohort,71 tasks and five figures verified. Outcome D: no broad correct/wrong retrieval difference established with all prespecified controls. Preserve raw and length/completion-only positive contrasts; no equivalence/causal conclusion. Exactly one recommendation: emphasize L+ versus L− at active task-required retrieval events across outcome groups in Block2, keeping frozen membership/eligibility. No local L labels or Block2 execution; separately specified Block2 protocol is not yet present. GPUs released. [Final report](../outputs/stage8b_block1/v1/stage8b_block1_summary.md). Earlier entries are historical.

**Current authorization — 2026-09-19T07:09:49.902807+00:00: Stage8B Block1.** The user supplied the whole-trajectory success/failure plan and requests2GPUs/node06. Slurm118016 PENDING/Resources. Block0 remains immutable; protocol and analysis inputs frozen. No local L or causal work. [Checklist](../plan/stage8b_block1_execution_checklist.md). Earlier entries are historical.

**Current checkpoint — 2026-09-19T05:06:30.479367+00:00: Stage8B Block0 COMPLETE.** All12 shared artifacts frozen for256 trajectories. Slurm117930/node02/four GPUs completed in104s and released. No scientific contrasts performed. The referenced separate Block1 plan is absent; no follow-up analysis launched. [Shared dataset summary](../outputs/stage8b_block0/v1/stage8b_block0_summary.md). Earlier native/analysis-running entries are historical.

**Current checkpoint — 2026-09-19T03:01:11.862760+00:00: Stage8B.1a native256 COMPLETE; analysis PENDING.** All1280 artifact hashes verified, Slurm117219 wrapper exit0, GPUs released.238 normal EOS/18 capped. Next authorized component is the frozen passive/semantic analysis and go/no-go report; no new experiment launched during verification. [Report](../outputs/stage8b1a/summaries/native256_completion.md). Older running/ETA entries below are historical.

**Running checkpoint — 2026-09-18T06:37:25.907853+00:00:** Slurm117219/node06/two GPUs now executes the125 unfinished native examples with two processes/GPU, after exact-parity/throughput/memory gates.131 prior outputs preserved. Native early ETA7–10h; analysis remains afterward. [Evidence](../outputs/stage8b1a/summaries/node06_resume_checkpoint.md).

**Resumed — 2026-09-18T06:25:44.302711+00:00.** User requests two GPUs/node06 via Slurm and consideration of two processes/GPU. Preserve131 outputs; run only125 unfinished IDs with unchanged scientific protocol. [Operational amendment](../plan/stage8b1a_node06_resume_execution.md). Earlier pause/resource entries below are historical.

**PAUSED at user request — 2026-09-18T06:07:45.337885+00:00.** Cancelled Stage8B.1a Slurm116993; GPUs released.99 new +32 prior outputs preserved;125 native items remain. Wait for the user to resume; no automatic allocation or execution. Approved scientific scope below is retained. [Resume inventory](../outputs/stage8b1a/audit/user_cancelled_20260918T060535Z.json).

**Active authorization — 2026-09-18T00:43:40.517336+00:00: Stage8B.1a bounded256 discovery.** User explicitly selects `plan/stage8b1a_224_mathvision_bounded_census_plan.md`: retain the32 completed v2 audit items and add exactly next224 in the frozen census order. Four GPUs/node02 via project scheduler and Slurm, no tmux. Freeze native protocol/detector; complete bounded passive/semantic discovery, gates A–D and one go/no-go recommendation, then STOP before any broader census, paired rollout or causal/intervention stage. [Checklist](../plan/stage8b1a_execution_checklist.md). Older full-census/paired/causal directives below are historical or future proposals, not this stage's execution queue.

**Current checkpoint —2026-09-18:** Stage8B v2 initial32 T=1.0 outputs and fresh reviews complete; GPUs released. Gate0 operationally passes with the declared local-scoring/prompt limitations; Gate1 PASS.12 correct/16 wrong/4 unresolved (87.5% outcome yield) supports a bounded census continuation. Gate2 and later local/paired/causal analyses remain pending; no continuation submitted in this result check. Existing full3,040 order and scientific scope preserved. [Report](../outputs/stage8b/v2/summaries/transfer32_results.md). All resource/run-status entries below are historical.

**Latest resource scope —2026-09-17:** user requests4GPUs on node02. Single-GPU116487 cancelled;116610 RUNNING via scheduler + Slurm, no tmux. One completed item reused;31 unfinished audit items; scientific Stage8B v2 scope unchanged. Earlier resource instructions below are historical.

**Latest resource scope —2026-09-17:** user requests one GPU on node02. Pending116063 cancelled; replacement116487 submitted/running through scheduler + Slurm, no tmux. Scientific Stage8B v2 scope and sample unchanged; old two-GPU instructions below are historical.

**Active authorized stage: Stage8B v2** (2026-09-17). User-approved `plan/stage8b_retrieval_aligned_success_failure_mathvision_plan_v2.md` supersedes v1. Latest steering:2GPUs on node03 through scheduler-managed sbatch; no tmux. FreshT=1.0 protocol/transfer audit, cap-independent benchmark extraction and completion controls precede scaling. Slurm116063 pending; no intervention. [V2 checklist](../plan/stage8b_v2_execution_checklist.md). Earlier entries are historical.

2026-09-17 checkpoint: initial32-item batch/review complete, Gate1 passes;7 correct/3 wrong/22 no-final capped. GPUs released. Full census and later analyses remain pending; measured remaining-census projection30–33 days on two GPUs changes the feasibility assessment. Approved scope/protocol unchanged. [Results](../outputs/stage8b/summaries/transfer32_results.md).

**Stage8A COMPLETE / STOP — 2026-09-16.** The approved2B/MathVerse stage is finished. Gates0/1 pass; Gate2 fails (19/24 events); Gate3 passes conditionally (16/16 evaluable positive). No validated cheap transport gate. Exactly one recommendation: stop the Value-reinjection branch under this calibration and preserve the mechanistic boundary. No next action executed. Slurm115046 released immediately after final GPU validation. [Final report](../outputs/stage8a/summaries/stage8a_summary.md). All entries below are preserved historical scope/checkpoints, not active execution instructions.

# Current execution boundary — 2026-09-14T15:40:20.433983+09:00

**CURRENT — Stage8A resuming on node02 (2026-09-16).** User-authorized replacement is Slurm115046, two RTX A6000 GPUs/16 CPUs/100G in tmux10:1, ending2026-09-19 10:42:44KST. Existing-allocation CPU step and project input reads pass. Calibrationv2 retains the exact12 bases, model, decoding and source hashes of failedv1; the node03 failure remains preserved. All scientific gates are pending.

Earlier entries are historical.

**CURRENT — Stage8A BLOCKED before model loading (2026-09-16).** Input/model integrity,160 prior edit-bearing bases,12 calibration freeze and5 protocol tests are complete. Slurm114923.1 and a minimal CPU step114923.2 both failed with node03 launch socket timeouts; the task-directory probe from the allocated shell also stalled. Cause unknown; restore node03 Slurm/shared-path access before a versioned retry. Zero2B native traces/scientific events; all gates untested. Two GPUs remain reserved in actual tmux10:1. [Checkpoint](../outputs/stage8a/summaries/stage8a_calibration_checkpoint.md).

Earlier entries below are historical checkpoints.

**CURRENT — Stage8A authorized/in progress (2026-09-16).** Execute the new2B retrieval-proxy/transport-calibration plan using only114923/node03/tmux10 two GPUs. Existing Qwen3-VL-2B-Thinking weights verified against their complete content-addressed SHA256; MathVerse present, no download. Twelve disjoint calibration bases are frozen before fresh2B generation. Stage7A-Bench v2 remains complete; Stage8A is explicitly user-authorized and does not execute its earlier construction recommendation. No reinjection is authorized. [Checklist](../plan/stage8a_execution_checklist.md) · [Phase memory](phase_memory/phase_8a_retrieval_proxy_transport_calibration.md).

Earlier completed-stage entries below are historical.

**CURRENT — COMPLETE / STOP (2026-09-15T16:05:01.936417+09:00).** The reduced Stage7A-Bench v2 sweep is finished. Phantom/CharXiv preserved; gated MathWild, MMMU and MMLong reviews/pilots complete. Across 187 pilot events: 17 strong faithful, 66 weaker faithful, 3 strong wrong-source and 101 unresolved. MMLong contributes 2 strong wrong-source, 7 strong faithful, 14 weaker faithful and 19 unresolved across 42 events. All 25 figure requirements and 23 technical acceptance criteria are covered with explicit limitations.

Exactly one recommendation: **Controlled Confusable-Source Construction**, anchored to the MMLong table-field case; proposal only, not started. No natural primary benchmark is frozen. Sparse semantic-control coverage limits the negative interpretation. MathSight/MicroVQA/MedXpertQA-MM remain deferred; no new benchmark/model/cohort/monitor/intervention is active. Remaining authorized GPU work: zero. Two GPUs are now allocated in node03/tmux10 (Slurm114923), replacing user-cancelled114451 on2026-09-16; science remains finished.

[Final report](../outputs/stage7a_bench_v2/summaries/stage7a_bench_v2_summary.md) · [Acceptance](../outputs/stage7a_bench_v2/summaries/stage7a_bench_v2_acceptance.json) · [Recommendation](../outputs/stage7a_bench_v2/summaries/next_stage_recommendation.md).

The dated execution entries below are preserved history and do not authorize pending work.

**Current update 2026-09-15T09:12:47.921764+09:00:** User-authorized replacement allocation114451 is RUNNING on node02 in tmux10 pane%23: two A6000 GPUs,16 CPUs,100G through2026-09-18 08:35KST. The resource blocker is resolved. All native reviews and prior three pilots are complete. Preserve the42-event MMLong scientific seal; v15 verifies CPU cache-residency repair against the unchanged native document backend after preserving a failed dense-backend tensor comparison. Full-tensor equality and original single-query assay checks remain mandatory. Then finish the pilot, reduced comparison, exactly one recommendation and STOP. [Authorized action](../plan/stage7a_bench_v2_node02_two_gpu_completion_20260915.md).

**Execution update 2026-09-15T04:15:17+09:00:** Reduced scope is unchanged. Phantom/CharXiv preserved; gated MathWild and MMMU native reviews and eligible pilots complete; MMLong native run/reviews and42-event scientific selection complete. MMLong runtime/memory validation, pilot, final comparison and single recommendation remain. Existing113280 was cancelled; new resource authority is needed before replacement submission under the existing-allocation-only amendment. No strategic pivot or recommendation selected. [Evidence and remaining work](../outputs/stage7a_bench_v2/summaries/mmlong_review_complete_causal_pending_20260915.md). Earlier dated entries preserve execution history.

**2026-09-15T03:09:13.669043+09:00: existingGPUallocation113280 CANCELLED at03:00:11KST; CPU pilot preparation continues.** Allfour allocated GPUs observed94–99percent busy before cancellation; causeunknown, Slurm accounting disabled. No current user allocation exists. MathWild48-event andMMMU33-event pilots finished and rawhashesverified before cancellation; no effects-based selection expansion. MMLong11 source candidates compiled (oneT/Xoverlap), full-PDF local-control adapter passesactualCPUprocessor two-page geometry andfour corruptionguards; all37 historicalnative dependencies preserved. ContinueCPUsource/controlannotation andfreeze MMLong before requesting any infrastructure change. No replacementsubmitted under reduced-plan existing-allocation-only rule. Maintenance122.25seconds×4GPU≈0.136GPUh recorded separately fromscience. Evidence `outputs/stage7a_bench_v2/audit/existing_allocation_cancelled_20260915_0300.json`.


**2026-09-15T02:41:45.711174+09:00: MathWild48-event causal run COMPLETE; MMMU source preparation and runtime alignment active.** Full190/190 MMLong native reviews and report remain verified. MathWild frozen48/45base pilot completed in408.69seconds; raw results preserved without outcome-driven membership changes. MMMU packets01–04 add25 source/readout candidates to the prior6, with distinct fresh-demand and token-separation checks; packet05 adds source-viewed literal errors. The known MMMU short-prefill fix uses bounded_attention_v3, while old causalv6 usesv2. Select a versioned import-only causal execution chain with v3 for MMMU; preserve all old frozen scientific dependencies and original native reports. Verify scientific AST equivalence and existing backend regression checks, then freeze strict eligible source pool and actual-model mechanics before scoring. MMLong source pilot remains next within the already authorized reduced completion; no new experiment/allocation.


**2026-09-15T01:54:37.382214+09:00: MMLong native report verified; retained pilot preparation active.** All200 rows retained (190 fully reviewed,10 source/resource exclusions);89/169 final accuracy with21 unknown,103/189 local errors with1 unknown,70 F0 candidates. Recorded native wrapper cost33.86GPUh includes unique v8/v9 owners, startup andOOM work; successful-response outer time29.13GPUh. Original37 dependencies remain unchanged;51 reporting/continuation tests pass. Evidence `outputs/stage7a_bench_v2/audit/mmlong_native_report_v10_verified_20260915.json`. MathWild complete pre-score selection request now covers all264 reviews and49 prepared source events:19 eligible failure events/16 bases and29 control candidates, one fresh-demand ambiguity excluded. Freeze verification in progress. MMMU/MMLong source/readout preparation remains; no causal states assigned. Existing113280/node02 only.


**2026-09-15T01:39:23.600648+09:00: MMLong semantic review COMPLETE (190/190 generated responses).** Native generation completed00:44KST: all50 batches and all200 frozen rows accounted (190 generated,5 runtimeOOM,2 missingPDF,3 preflight-context exclusions),7 capped traces retained. Full2,122,005 response characters reviewed;190 input/token/claim validations and37 historical dependency hashes pass. Final correctness89 true/80 false/21 unknown; local claims86 correct/103 incorrect/1 unresolved. These are semantic screening results, not causal states. See `outputs/stage7a_bench_v2/audit/mmlong_review190_checkpoint_20260915.json`; one self-review source-scope correction at187 is archived separately. Next: versioned completed-native reporting compatible with explicit v9 predecessor ownership/OOMs, then frozen eligible retained pilots and reduced comparison. Existing113280/node02 allocation remains available; no native workers running. No new benchmark/allocation.

**2026-09-14T23:23:48.776140+09:00: user authorizes MMLong review now, waiting for unfinished generation if necessary, then completion of the reduced sweep.** Review saved full native responses/source evidence without touching live37 v9 dependencies; preserve caps, OOMs, original source ownership and family overrides. Then finish remaining native reviews, eligible MathWild/MMMU/MMLong pilots, reduced comparison, exactly one recommendation and STOP. Execution detail: `plan/stage7a_bench_v2_review_to_completion_20260914.md`. Existing113280/node02/tmux10 only; no new GPU, benchmark or downstream intervention.


**2026-09-14T16:51:14.757946+09:00: OOM skip/continue action VERIFIED; MMLong running unattended.** Existing113280/node02/tmux10 window `mmlong-v9` /pane%22 /step13; all four allocated GPUs observed busy. Three replacement GPU mechanics checks passed and 1 new response(s) completed; fourth replacement waits for the still-running v8 batch on its own GPU, then joins automatically. Coverage: 27 generated, 1 capped trace(s), 1 runtime OOM exclusion(s), plus five frozen preflight exclusions. Completed outputs and35 old dependencies verified unchanged. Native sample OOM now saves an exclusion and restarts a clean process without retrying the sample; other errors remain fatal.53 release CPU checks/15 final focused checks pass. Full evidence: `outputs/stage7a_bench_v2/audit/mmlong_v9_oom_continuation_handoff_20260914.json`. No new allocation, dataset or automatic next benchmark/pilot.


**2026-09-14T16:44:10.236537+09:00: user-authorized per-sample OOM continuation v9 launched in existing113280.13/node02, tmux10 window `mmlong-v9` /pane%22.** Preserve original v8 and its35 dependencies. Replacement workers wait for their own GPU's prior model process to exit; unstarted work is dispatched immediately on available allocated GPUs. Native sample CUDA OOM becomes an explicit unavailable result and causes a clean model-process restart; terminal outputs are reused and OOM samples are not retried. Other errors remain fatal.50 continuation batch registrations replace42 unstarted old queue entries; historical manifests/dispatch/results retained.53 CPU tests passed,15 focused recovery tests passed after the final narrow guard; scientific call ASTs unchanged. Startup verification is in progress. No new allocation or benchmark/pilot. Plan: `plan/stage7a_bench_v2_mmlong_oom_continuation_20260914.md`.

Earlier status entries below are historical and superseded by this continuation.


User-authorized MMLong launch and few-sample check are complete. Leave only the frozen MMLong v8 native dispatcher running in existing113280/node02/tmux10 four-GPU allocation. Allfour preflights and five complete samples verified; user will return when generation finishes. Stop agent monitoring; no automatic next benchmark or causal pilot. Handoff `outputs/stage7a_bench_v2/summaries/mmlong_v8_launch_handoff_20260914.md`. Earlier prelaunch pause is fulfilled/superseded; the reduced scope amendment remains authoritative over historical broader/single-GPU wording below.

# Active approved scope: Stage7A-Bench v2

User approved `plan/stage7a_benchmark_failure_enrichment_plan_v2_mirage_track.md` on2026-09-11, superseding v1. Execute Track A source-confusion and Track B mirage/prior inventory,64-example structural audits,200-example native screens, supported paired conditions, eligible causal pilots and separate track rankings. Select one primary family and one recommendation, then stop. Reuse verified v1 assets and audit evidence; at v2 approval, no native benchmark generation had started. Existing one GPU in tmux10 only; no additional allocation. User removed research-control and authorized /data/dataset writes.

Execution checklist: `plan/stage7a_bench_v2_execution_checklist.md`. Active phase memory: `workspace/phase_memory/phase_7a_bench_v2_mirage_track.md`.

# Research Plan

## Historical approved scope — Stage7A

The user approved `plan/stage7a_causal_visual_grounding_states_plan.md` on2026-09-10. Execute Stage7A only, using the existing single GPU in tmux10; no additional allocation. Fresh controlled cohorts and bounded feasibility probes are authorized by this plan. Stage6BR remains a stopped historical stage. Stop after exactly one next-stage recommendation. No Stage7B/7C execution is authorized.

Current execution: all Stage7A computation, feasibility/statistical checks and22 figures are complete. Final paper-claim interpretation and one next-stage recommendation remain pending the supplied-versus-checkout AGENTS clarification; no next stage is selected or executed. See `workspace/workflow_state.md`.

## Historical state before Stage7A

## Current approved scope and stop

The user approved `plan/stage6br_dynamic_demand_readout_panel_repair_plan.md`
on2026-09-10 using only one GPU in tmux10. Stage6BR is now
**STOP_REPAIR_INSUFFICIENT** under section39. Its constructed pool can supply
at most62 matched holds even if unfinished annotations all pass; the minimum
is64. This bound does not cover every possible readout in the unchanged C1 cohort.

CPU repair and the decisive early gate are documented; full section12 annotation
and downstream causal execution were not completed. No full technical-pass or
causal-state prevalence claim is made. The sole recommendation is to report this
identification boundary and stop; no next stage is authorized or running.

Slurm111485/node06/tmux10 started at2026-09-10 13:02:27 KST and was retained.
No new allocation or Stage6BR CUDA work. Existing109bases/1199traces, splits,
Stage6A/6B results and the discovery PCA basis remain unchanged. No rescue,
sink intervention, new cohort, head search, training or automatic next stage.

Summary: `outputs/stage6br/summaries/stage6br_summary.md`.
Phase memory: `workspace/phase_memory/phase_6br_dynamic_demand_readout_panel_repair.md`.
The original objective and historical stages follow.

## Objective

Determine when a Thinking MLLM causally depends on fresh visual evidence, what evidence it uses, what drives transitions in visual access, how acquired evidence supports later reasoning, and how these dynamics differ on incorrect trajectories.

## Primary Scope

- Primary model: Qwen3-VL-4B-Thinking.
- Primary benchmark: MathVerse.
- Initial scale: instrumentation validation on approximately 30–50 examples.
- Study type: analysis and mechanistic interpretability.
- Measurement principle: begin with continuous causal quantities, not raw-attention thresholds or discrete LOOK/THINK labels.

## Program Sequence

1. Instrumentation.
2. Baseline dynamics.
3. Paired MathVerse modality conditions.
4. Evidence-specific causal usage.
5. Tests of why visual-access transitions occur.
6. Handoff and carrier mechanisms.
7. Evidence lifecycle.
8. Failure analysis.

Only after this evidence program should the project decide whether a new intervention or method is justified.

## Fixed Methodological Boundaries

- Do not equate attention magnitude with causal usage.
- Do not infer visual memory from low direct-vision dependence alone.
- Separate explicit chain-of-thought memory from latent hidden/KV memory.
- Separate local teacher-forced effects from downstream free-rollout effects.
- Use matched controls for causal image or ROI interventions.
- Do not force the LOOK/THINK hypothesis if observations support a different mechanism.
- Do not begin by designing re-grounding, routing, pruning, or attention-control methods.

## Prior Work Disposition

The completed PIQD/FastV Phase 1–2b work is retained as engineering provenance and a source of instrumentation lessons. Its Phase 2 artifacts are `hook_smoke_only` because the FastV path used approximate static input-level pruning. Those artifacts are not evidence for the new project’s causal claims and do not determine the new primary model, measurements, or stages.

## Stage 0 Exit Gate

A formal Stage 0 specification must define the measurements, intervention/control pairs, validation checks, sample-selection rules, artifact schema, and stopping criteria before GPU execution begins. The pipeline must then be validated on the planned 30–50-example scale before Stage 1.

## Stage 0 Outcome

- The three-example baseline-faithfulness smoke gate passed.
- The fixed 30-example full run passes all eight acceptance criteria and independent artifact validation.
- Filtering outcome: 4 correct, 26 truncated, 0 wrong, and 0 invalid trajectories at the 2,048-token safety cap.
- Stage 1 was not started. Its plan must explicitly define eligibility and generation handling in light of the high truncation rate.

## Stage 1 Scope and Gates

- Stage 1A changes only the deterministic generation cap: test 4,096 on a fixed 20-example pilot, then test 8,192 only if required.
- Lock a cap only when pilot truncation is at most 10% and 3/3 paired instrumented/uninstrumented generations match exactly.
- Stage 1B targets 100 and requires at least 80 completed-correct trajectories from at most 200 raw MathVerse attempts.
- Preserve every raw outcome and perform only descriptive attention, normalized source-density, visual-focus, uncertainty, span, peak, temporal, and paired-variant analyses.
- Attention remains descriptive rather than causal evidence. No Stage 2 intervention is authorized.

## Stage 1 Outcome

- The prospective 4,096-token pilot completed 10/20 traces and truncated 10/20.
- The conditional 8,192-token pilot completed 5/10 traces and truncated 5/10; completed outcomes were 3 correct and 2 wrong.
- Both runs passed independent artifact validation, but neither cap met the at-most-10% truncation gate.
- No cap was locked, the selected-cap 3/3 faithfulness check was not applicable, and Stage 1B was not started.
- The approved stop condition was applied. A higher-cap pilot or any cohort/model/decoding change requires explicit approval.
- Stage 2 was not started.

## Stage 1A.2 Authorized Revision

- Preserve the historical 4,096/8,192 evidence and do not continue an incremental cap ladder.
- Use the same ten prior 8,192-pilot examples for 40,960-token greedy and official-style sampling conditions.
- Treat EOS as normal termination and 40,960 only as a runaway-generation safety ceiling.
- Prefer the official protocol when trajectories are valid/natural and instrumentation is faithful; do not select it merely for shorter output.
- Require at least 80% normal termination, with explicit extra justification between 80% and 90%, plus 3/3 selected-protocol token-exact faithfulness.
- If the gate passes, Stage 1B may attempt at most 200 raw MathVerse examples to obtain target 100/minimum 80 completed-correct trajectories, then perform descriptive analysis only and stop.

## Stage 1A.2 Outcome and Stage 1B Lock

- Official-style sampling achieved 10/10 normal EOS terminations; greedy achieved 8/10 and produced two severe 40,960-token repetition loops.
- The selected official protocol matched generated token IDs exactly on 3/3 instrumented/uninstrumented pairs spanning 6,135--18,081 tokens.
- Locked protocol: Qwen official-style sampling, seed 1,234, temperature 0.6, top-p 0.95, top-k 20, repetition penalty 1.0, A5000, EOS normal stop, and 40,960 safety ceiling.
- Stage 1B attempts are frozen before outcomes: 200 examples from 100 complete Vision Intensive/Vision Dominant pairs, selected without attention or correctness.
- Stage 1B remains descriptive; candidate attention peaks are not causal evidence.

## Stage 1B Outcome

- The frozen 200 attempts produced 82 completed-correct, 116 wrong, 2 safety-cap-hit, and 0 invalid trajectories. The target of 100 was missed, but the predeclared minimum of 80 passed without changing eligibility.
- Independent validation passed all 200 bundles and recomputed token text, semantic spans, candidate peaks, array shapes, cap classifications, and all 82 eligible timelines.
- The broad descriptive result is heterogeneous visual allocation with an average early-heavy tendency and recurrent modulation throughout reasoning time. Fixed-window checks preserve broad recurrence but show that exact peak count and timing are scale-sensitive.
- Candidate peaks have weak lexical/semantic alignment and lower, not higher, predictive entropy in the pooled descriptive analysis. These results do not identify a causal trigger.
- One hundred Vision Intensive/Vision Dominant base-problem pairs are aligned for possible later work; aggregate eligible-subset screens establish no robust shift in visual mass, peak count, or length.
- All 13 Stage 1 acceptance criteria pass. Stage 2 was not started and remains unauthorized.

## Stage 2A Authorized Scope

- Manually audit at least 10 seeded-random both-correct VI/VD pairs before full paired analysis.
- If interpretable, analyze all 36 both-correct pairs using within-problem statistics, normalized reasoning progress, and coarse semantic alignment.
- Screen existing completed-correct artifacts for 20–30 clean multi-evidence examples, map and manually sanity-check evidence ROIs, derive descriptive ROI curves, and nominate future intervention windows.
- Produce an explicit GO, CONDITIONAL GO, or NO-GO recommendation for Stage 2B based only on existing artifacts.
- Run no new inference and do not execute any causal intervention.

## Stage 2A Outcome

- The seeded 10-pair audit passed conditionally and the full 36 both-correct set was classified as 13 clear text-to-image information shifts, 22 no-effective-shift controls, and 1 mixed redistribution.
- The primary 13-pair within-problem analysis used 20-bin normalized progress and paired effects. It found no robust general VI/VD change in visual mass, visual density, previous-reasoning density, entropy, peak rate, or reasoning length.
- Prompt density increased under VD but is denominator-sensitive because VD questions remove nonvisual prompt tokens; total prompt mass was not reliably different.
- Visual-focus turnover increased descriptively but its magnitude is strongly dominated by base problem 139 and cannot support a general causal claim.
- Thirty completed-correct trajectories were screened without attention; 20 were accepted for A/B evidence annotation, and all 20 ROI mappings passed manual inspection.
- Ten of 20 frozen examples show an exploratory A-to-B density-alignment pattern; five of those also have high-confidence annotations (`699, 739, 2799, 3044, 3764`). Persistent and unclear negative patterns were retained.
- All 12 Stage 2A acceptance criteria pass, with a confidence caveat on the 20-example target. The Stage 2B recommendation is CONDITIONAL GO for a five-example controlled pilot only.
- No new inference or causal intervention was run. Stop before Stage 2B.

## Stage 2B--2C Outcome

- Stage 2B's generated-query→ROI blocking did not establish strong evidence-specific crossovers.
- Stage 2C found that 58/70 ROI-attention events were mention-centered and only 3/70 were pre-mention leads; 8/10 Stage 2B windows began after the fact was explicit in generated reasoning.
- Consequence: ROI attention timing is not treated as causal acquisition timing or as the primary target selector for later experiments.

## Stage 3A Outcome

- A frozen, attention-independent cohort of 49 unique base problems passed strict pre-E0 audit and matched counterfactual/sham validation.
- Full-vision counterfactual CE was positive for 49/49 bases; mean sham-controlled CE was 3.1864 nats per candidate token.
- The result establishes pre-E0 visual-content sensitivity but does not identify the V/Q/R carrier.

## Stage 3B.0 Authorized Scope and Outcome

- Use the frozen 49-base Stage 3A cohort for a generation-start all-visual cutoff and bidirectional all-layer KV patches of prospectively frozen `P_post-image`, `Q`, `T`, and `Q+T` groups.
- The technical gate passed 15/15 criteria. Cutoff CE remained positive for 42/49 bases, but retained only 14.5% on average and 6.1% at the median of full-vision Stage 3A CE.
- Broad `P_post-image` patching exactly transferred the surviving residual. Q-only patching recovered 0.9884 at the median and was source-consistent in both directions for 46/49 bases; T-only transfer was weak.
- Decision: **REDIRECT — Post-prefill acquisition timing.** The small prefill residual does not justify immediate layer-wise prefill localization. Stage 3B.1 and timing sweeps were not started.

## Stage 3B.1 Authorized Scope

- Use the same 49 frozen Stage 3A bases and exact strict pre-E0 prefixes.
- Freeze E0-relative (`E0-128` through `E0-1`) and normalized-progress (0% through 90%) all-visual cutoff checkpoints before cohort scoring.
- Measure continuous retention, threshold times, monotonicity, post-prefill gain, and only then the exact-overlap Stage 2C attention-timing comparison.
- Do not perform Q/R patching, layer/module/head/path analysis, or Stage 3B.2.
- Result: technical PASS (15/15) on 49 bases/489 checkpoints, but 0/49 reached rho>=0.80 and median E0-1 retention was 0.1114. Frozen recommendation: **REDIRECT — Persistent direct-vision dependence**.

## Stage 3B.2 Authorized Scope

- User authorization received 2026-08-31 to execute `plan/stage3b2_plan.md` after review of the Stage 3B.1 redirect.
- Use the same 49 frozen Stage 3A bases and prospectively freeze manual discriminative-event (`E_d`) annotations and switch schedules.
- Replace only all-layer visual-position K/V available to future generated queries; keep recipient prompt/question/reasoning history fixed and run bidirectional O→C/C→O, self, and sham controls.
- Attention remains secondary and post-freeze. No layer/Q/R/module/head/path localization, ROI-specific switching, or later experiment is authorized.
- A mandatory three-numeric-base smoke must pass before the cohort; after aggregation write one GO/REDIRECT decision and stop.

## Stage 3B.2 Outcome

- The corrected three-base smoke passed all ten mechanical checks. The frozen cohort covered 49/49 unique bases and 588/588 switch checkpoints with all-layer visual K/V, self-switch, sham, boundary, and finite-value audits passing.
- At E_d-1 and E_d, 49/49 bases were bidirectionally source-consistent. Median unnormalized BRI was 12.0118 and 9.0923; median normalized BRI was 0.9703 and 0.8022; median absolute sham/target ratios were 0.0107 and 0.0115.
- Secondary matched-seed rollouts also favored the donor identity: O→C overrides occurred in 40/46, 42/49, and 33/49 cases at E_d-16, E_d-4, and E_d; reciprocal C→O overrides occurred in 42/46, 44/49, and 36/49.
- Interpretation: future visual-source identity causally controls the frozen evidence decision immediately before and at E_d. This is evidence-specific late visual retrieval, not localization of an ROI, layer, module, head, path, or Q/R carrier.
- Limitation: 37/49 E_d coordinates are semantic teacher-forced candidate decisions rather than exact baseline-trace token continuations.
- Decision: technical PASS (16/16) and **GO — Layer-wise visual-to-reasoning transfer analysis** as a recommendation for review only. No follow-on experiment was started.

## Stage 3B.3 Authorized Scope

- User authorization received 2026-09-01 to execute `plan/stage3b3_plan.md` after review of the Stage 3B.2 GO result.
- Use the exact 49 frozen bases, primary coordinates E_d-1/E_d, six frozen 6-layer windows, bidirectional selective/restoration switches, cumulative lower/suffix sets, and current-query residual patches.
- Freeze the fine-localization gate before the coarse cohort; run 2-layer refinement only in qualifying/adjacent regions. Single-layer refinement and optional lens training are not required.
- Preserve the validated A5000 eager-attention path and require a three-numeric-base smoke before cohort execution.
- Attention is secondary only. No attention-vs-MLP, head/path, Q/R long-term carrier, ROI-specific, multi-evidence, or failure-analysis experiment is authorized.

## Stage 3B.3 Smoke Outcome

- The corrected three-base A5000 smoke exactly reproduced Stage 3B.2 all-layer and no-switch scores and passed all mechanical layer/query/residual audits.
- The all-layer sham/target ratio was 0.003517 and selective-window ratio 0.170285, but the prospectively frozen restoration sham/target ratio was 0.314949, above the 0.25 maximum.
- The one permitted diagnostic found median absolute target restoration 0.134651 and sham restoration 0.042408; the cause remains unknown rather than inferred.
- Per the plan's smoke stop condition, no 49-base cohort, cumulative cohort analysis, fine localization, exact-baseline robustness analysis, or later experiment was started.
- Decision: **REDESIGN** the restoration sham/control protocol prospectively before any new authorization.

## Stage 3B.3-R Outcome and Stage 3B.4 Authorization

- Stage 3B.3-R replaced the failed unpaired restoration control with prospectively frozen O/O_sham/C/C_sham semantic classes, passed an independent eight-base gate, and completed the reserved 41-base primary analysis on A5000s.
- W4 (layers 24--29) was the strongest coarse region; the retained two-layer targets are F28_29 within W4 and F32_33 within W5 at both `E_d-1` and `E_d`.
- User authorization received 2026-09-01 to execute `plan/stage3b4_plan.md` as one bounded current-position module decomposition.
- Primary family is fixed to Attention, MLP, Attention+MLP, and full Block at the two retained windows and two coordinates, with paired semantic restoration, self/sham controls, and an eight-base validation gate before the 41 primary bases.
- Attention magnitude cannot select the cohort, coordinates, layers, or modules. No head/path/ROI/Q-R/multi-evidence/failure experiment is authorized.

## Stage 3B.4 Outcome

- The independent eight-base A5000 method gate passed exact baseline, hook, self, finite, determinism, sham/render, and full-block bridge checks before primary scoring.
- The paired primary inference contains 37 unique numeric bases and all 592 expected coordinate/window/module rows. Four structural bases remain documented but were not substituted because no matched C_sham arm exists.
- Full-block restoration was robust in all four fixed cells. Fourteen of 16 total cells passed the frozen Holm/CI/bidirectionality/render/self rule; the two failures were MLP/W4.
- Attention/Block median ratios were 0.137--0.411, MLP/Block 0.040--0.143, and Joint/Block 0.329--0.539. None met a prespecified attribution rule in at least two cells.
- Decision: technical PASS (16/16) and **REDIRECT — Distributed block computation**. This does not uniquely establish a distributed mechanism; sequential residual/norm interactions, cross-layer dependence, and restoration non-additivity remain alternatives.
- Stage 3B.4 is stopped. No head/path/ROI/Q-R/multi-evidence/failure or other later experiment was started.

## Stage 3B.5 Authorized Scope

- User authorization received 2026-09-01 to execute `plan/stage3b5_plan.md` after review of the Stage 3B.4 distributed-block redirect.
- Reuse the frozen 37 paired numeric bases, eight disjoint validation bases, `E_d-1`/`E_d`, and W4/F28_29 plus W5/F32_33 targets.
- Prospectively capture and restore five exact current-position block boundaries at each individual target layer; allow downstream Attention/MLP computation to re-execute naturally after the patched boundary.
- Treat first-layer `h_pre` restoration as the two-layer entry-recompute arm as well as its corresponding member of the 40-test primary family; do not duplicate the physical intervention or inferential test.
- Require an independent eight-base A5000 validation gate before the primary cohort and compare only afterward with frozen Stage 3B.4 module-output arms.
- Attention magnitude is not a selector. Optional readout/attention analyses are not required. No head/path/ROI/Q-R/feature/neuron/multi-evidence/failure experiment is authorized.

## Stage 3B.5 Outcome

- The independent eight-base A5000 gate passed exact baseline/capture/patch/recompute/self/interface/determinism controls, 8/8 active bidirectional final references, and a pooled sham/all-layer ratio of 0.006147.
- The exact 37-base primary cohort produced all 1,480 boundary rows and 40 Holm-corrected tests; 26/40 met the frozen robustness rule. Artifact validation independently recomputed all 1,480 paired metrics and passed 20/20 checks.
- Qualifying post-Attention gains occur in 3/4 fixed cells: `E_d-1/W4`, `E_d-1/W5`, and `E_d/W4`. W5 at `E_d` alone meets the upstream-state rule (`h_pre`/Block 0.808); W5 at `E_d-1` is 0.786, below the frozen 0.80 cutoff.
- `h_pre` recomputation exceeds Stage 3B.4 Joint restoration only in W5. Source `h_post_attn` plus natural MLP recomputation exceeds precomputed MLP-output restoration in all four cells, but no cross-layer-necessity rule passes.
- R3 (`h_post_attn` plus recompute) and R5 (`h_post_block`) are exactly score-equivalent in all 296 base/coordinate/window/layer cases by deterministic positionwise construction. Zero `G_mlp` therefore cannot be interpreted as global MLP irrelevance.
- Decision: technical PASS (17/17) and **GO — Attention head/path localization** as a recommendation for review only. This does not authorize or start head/path analysis.

## Stage 3B.6 Outcome

- The GQA-aware hybrid intervention passed its mechanics smoke, ranked all 32 logical query heads on eight frozen discovery bases, froze candidates before primary scoring, and completed the exact 37-base paired confirmation family.
- Ten of 14 frozen head/set tests passed the Holm-corrected confirmation rule. `E_d-1/W4` is H-Sparse; `E_d/W4` and `E_d-1/W5` show partial recovery by the tested candidates.
- The gated source decomposition found two robust V-dominant targets: `E_d/W4` Top-4 (median V PRR 0.979) and `E_d-1/W4` Top-2 (0.885), while P and R were nonrobust. `E_d-1/W5` head-10 had V PRR 0.989 but failed the frozen sham-control rule (ratio 0.436), so that source attribution is inconclusive.
- The separate `E_d/W5` control preserved heterogeneity: W4-derived minimal targets did not transfer, whereas the `E_d-1/W5` head-10 set strongly transferred at the same W5 layer.
- Secondary base-level analyses used N=37 independent problems. Stage 3B.1 cutoff damage did not clearly correlate with V-path restoration; raw selected-head visual attention was moderately negatively, not positively, associated with causal restoration and remains a secondary descriptive measure.
- Decision: technical PASS (17/17), independent artifact validation PASS (20/20), and **GO — ROI-specific visual path + pattern/value decomposition** as a recommendation for review only. No recommended follow-on experiment was started.

## Stage 3B.7 / Stage 3B.7-R Outcome

- The original Stage 3B.7 protocol stopped at its fresh validation gate because Target B Top-2 exceeded the frozen sham/semantic threshold; its failure remains preserved and no original-protocol primary cohort was run.
- The separately authorized Stage 3B.7-R redesign froze paired-margin controls and revalidated two Top-4 late-W4 targets on 13 fresh bases before untouched primary scoring.
- On 37 primary bases, both targets were ROI-Local: Target A median target/complement/irrelevant PRR was 0.886/0.047/0.001; Target B-R was 0.848/0.115/0.005.
- Both targets were Value-Dominant: V-only reproduced the K+V causal effect while K-only was nonrobust. Stage 3B.7-R passed 20/20 criteria and stopped with **GO — Value-content mechanism** for review.

## Stage 3B.8 Outcome

- The exact two Stage 3B.7-R targets and 37-base confirmation cohort were preserved. A fresh 20-base discovery cohort was selected without attention or Stage 3B.8 outcomes, generated prospectively, and passed strict-`E_d` plus manual ROI review.
- An audited 512-dimensional selected-head pre-`W_O` causal Value-effect vector reproduced both historical V-only endpoints with zero score error. Earlier BF16-nonexact v1/v2 formulations remain preserved as failed audit evidence.
- Causal Value interpolation was graded for both targets. Median full-dose effects were 0.7758 (A) and 0.1537 (B-R), versus sham-dose effects 0.0828 and 0.0495; both frozen dose gates passed.
- Discovery-only uncentered SVD selected rank 8 for both targets, but untouched primary confirmation failed the low-dimensional rule: projected/full medians were 0.368 and 0.532, while orthogonal-complement/full medians were 0.472 and 0.348.
- The learned rank-8 basis nevertheless exceeded all 100 same-rank random controls for both targets (percentile 1.0; empirical one-sided `p=0.0099`) and exceeded the sham-derived basis. Secondary cross-target transfer was weak under ordinal head-coordinate mapping.
- Decision: technical PASS (20/20), but the robust shared low-dimensional causal-subspace claim is not supported. The sole recommendation is **GO — Distributed Value geometry** for review only. Stage 3B.8 is stopped; no follow-on experiment was started or authorized.

## Stage 3B.9 Authorized Scope

- User authorization received 2026-09-02 to execute `plan/stage3b9_plan.md` as the final single-evidence representation-geometry action.
- Use the exact two Stage 3B.8 W4 targets and exact audited v3 512D pre-`W_O` Value-effect representation. The 57 Stage 3B.8 geometry bases are training/design only.
- Phase A requires at least 24 fresh disjoint numeric bases and prospectively frozen ranks 1/2/4/8/16/24/32/48 with semantic, sham-derived, and 100 random bases per rank materialized before fresh causal scoring.
- Phase B requires at least 12 separate bases with one original plus four prospectively selected, manually valid counterfactual values; local ranks are limited to 1--3 and tested by leave-one-value-out causal generalization.
- Attention and clustering remain secondary and post-freeze. No vision-encoder/projector, MLP, Q/R, multi-evidence, failure, or further single-evidence rescue experiment is authorized.

## Stage 3C.2 Outcome

- Thirty-seven existing causal-valid numeric bases were screened without attention. Thirty-one unique bases passed manual `M != T`, exact token mapping, disjoint T/M/I, semantic-state, and temporal-history gates; six exclusions are preserved.
- Exact full-shape eager reconstruction and two A5000 instrumentation/repeat smokes passed with zero installed-attention and model-logit drift. The 31-base four-condition extraction produced 11,904 per-head rows and 248 raw tensor archives; the maximum source-mass closure error was 0.002774 under the frozen 0.005 tolerance.
- At retrieval, task ROI T exceeded mention ROI M in attention density, QK cosine, alpha-V norm, and post-`W_O` norm on all 62 target/base events. Forty events showed an alignment-then-retrieval temporal crossover and 22 were retrieval-only; no universal head mechanism is implied.
- At base level, all seven frozen contrasts pass Holm correction. Target-B head 6 remains a low-attention causal-ensemble outlier, preserving the lesson that attention magnitude is not a universal causal-importance score.
- Candidate-sink mass fell during retrieval in most cases: the median base-aggregated change was -0.2166, and 46/62 target/base events met the documented exploratory sink-release rule. This is natural probability reallocation, not evidence that the sink is causally useless or dispensable.
- Decision: technical PASS (20/20). The sole recommendation is **GO — Relevant-vs-Distractor Routing Causality** for review only. No query, QK, alpha, sink, source-state, Stage 4, multi-evidence, or failure experiment was started.

## Stage 3C.3 Authorized Scope

- User authorization received 2026-09-03 to execute `plan/stage3c3_plan.md` as one bounded relevant-vs-distractor routing-causality action.
- Preserve the exact 31 Stage 3C.2 bases, T/M/I definitions, Target A/B layers, causal heads, and frozen noncausal controls; split seven validation bases from 24 untouched primary bases without attention or Stage 3C.3 outcomes.
- Validate direct donor post-RoPE Q versus donor content-space Q under recipient-position RoPE and freeze one formulation from mechanical criteria before primary scoring.
- In Phase A change only selected logical query heads at the current recipient position; all visual/nonvisual K/V, other heads, and past states remain recipient-native.
- Run Phase B current-position `h_pre` patches only if the frozen Phase-A routing/Value/evidence/control gate passes. Optional alpha intervention is not prospectively required and cannot rescue a null query result.
- Candidate sink remains observational. Stop after one Stage 3C.3 classification and one review-only recommendation; do not start Stage 3C.4, Stage 4, multi-evidence refresh, or failure analysis.

## Stage 3C.3 Completion

- Stage 3C.3 completed on 2026-09-04 with seven validation and 24 primary bases.
- Query substitution causally redirected relevant-vs-mention routing and target Value influx, but neither target passed the required reciprocal evidence-preference gate.
- Phase B and optional alpha intervention were not run. The stage is stopped with **REDIRECT — Routing Intervention Not Behavioral**; any follow-up requires a new plan and explicit approval.

## Stage 3C.3-R Authorized Scope

- User authorization received 2026-09-04 to execute `plan/stage3c3r_plan.md` as one bounded target-ROI contribution-gain action.
- Reuse the exact Stage 3C.3 seven-base validation and 24-base primary cohorts, T/M/I definitions, Target A/B coordinates, causal heads, and frozen noncausal controls.
- Freeze the six-point selected-head target lambda grid, three-point M/I/noncausal controls, R0--R3 W4 scope family, gate aggregation, and primary test family before new scoring.
- Run R1--R3 only if selected-head lambda-zero retains substantial evidence under the prospective base-level gate. Do not extend beyond layers 28--29.
- Candidate sink remains untouched. No query, `h_pre`, Stage 3C.4, Stage 4, multi-evidence, or failure experiment is authorized.

## Stage 3C.3-R Completion

- Stage 3C.3-R completed on 2026-09-04 with seven disjoint validation and 24 primary bases; 20/20 technical and 20/20 independent artifact checks passed.
- The selected-head lambda-zero gate passed (`median E(0)/E(1)=0.996591`; 24/24 bases at least 0.80), prospectively authorizing R1--R3.
- Target B showed a small graded and target-specific gain effect, while Target A did not. Neither target showed substantial evidence collapse at zero gain.
- R3 all-head target-contribution removal across layers 28--29 retained median evidence 0.9864/0.9910 for Targets A/B, and no R1--R3 incremental contrast versus R0 survived Holm correction.
- Decision: **O4 — Broad Robustness Beyond W4** and exactly one review-only recommendation, **GO — Redundancy Localization Beyond W4**. No recommended follow-on was started.

## Stage 3C.4 Authorized Scope

- User authorization received 2026-09-04 to execute `plan/stage3c4_plan.md` as one bounded spatiotemporal target-ROI contribution-suppression action.
- Reuse the exact Stage 3C.3-R seven-base validation and 24-base primary cohorts, Target A/B coordinates, attention-independent T/M/I ROIs, and validated FP32 pre-`W_O` contribution semantics.
- Freeze L0--L4, T0/T1/T2/T4/T8/T16, C1--C4, reduced all-layer T0/T4 M/I controls, and the 14-test Holm family before scoring.
- Do not patch donor/nonvisual states, manipulate a sink, extend earlier than `t*-16`, or start Stage 4, multi-evidence refresh, or failure analysis.

## Stage 3C.4 Completion

- Stage 3C.4 completed on 2026-09-04 with seven disjoint validation bases and all 24 frozen primary bases; technical acceptance and independent artifact validation both passed 20/20.
- Same-time scope expansion was graded: base-aggregated median retention fell from 0.9859 at W4 (L0) to 0.8436 across all layers (L4), with exact 48/48 reproduction of Stage 3C.3-R R3.
- All-layer temporal expansion produced its largest added loss at T1: retention fell from 0.8436 at T0 to 0.6515 at T1, reaching 0.5519 at T16. The tested base-aggregate `w_80` is T1; no tested `w_50` was reached.
- Target suppression exceeded mention and irrelevant controls on 24/24 bases; all 14 frozen tests survived Holm correction. The interaction family showed additional layer breadth effects, but late-layer T4 already crossed below 0.80.
- Decision: **O2 — Temporal Redundancy** and exactly one review-only recommendation, **GO — Behaviorally Necessary Visual Window Mechanism**. No recommended follow-on was started.

## Stage 3C.5 Authorized Scope

- User authorization received 2026-09-04 to execute `plan/stage3c5_plan.md` as one bounded preceding-query necessity and nonvisual-state-handoff action.
- Reuse the exact Stage 3C.4 seven-base validation and 24-base primary cohorts, target coordinates, T/M/I ROIs, and FP32 pre-`W_O` contribution semantics.
- Freeze P0--P5, A0--A3, R_last1/Q/`h_pre`, gated R_last2/R_last4, patch controls, and the 15-test family before the corresponding effects are inspected.
- Do not manipulate a sink, search whole history, rescue earlier than `t_pre`, or start Stage 4, multi-evidence refresh, or failure analysis.

## Stage 3C.5 Completion

- Stage 3C.5 completed on 2026-09-04 with seven disjoint validation bases and all 24 frozen primary bases; technical acceptance and independent artifact validation both passed 20/20.
- Isolated `t_pre` target suppression was broad-depth: median evidence loss was 0.5172 at P4 (layers 16--35) and 0.4979 at P5, while W4/W5 scopes were weak. A1/A3 reproduced Stage 3C.4 exactly on 48/48 target/base cells.
- R_last1, Q, and `h_pre` transferred semantic identity directionally, but their median CRR values were 0.0719, 0.0109, and 0.1832; none passed the frozen pooled 0.20 rule. R_last2/R_last4 added only 0.0030/0.0091 median CRR.
- Target A `h_pre` recovery was 0.3226 versus 0.0205 for Target B. P4 target loss exceeded M/I controls on 23/24 bases. Prior QK/attention/alphaV/sink phenotypes weakly predicted causal P4 loss.
- Decision: **O5 — No Clean Carrier** and exactly one review-only recommendation, **GO — Current-Residual Mechanism**. No recommended follow-on was started.

## Stage 3C.6 Authorized Scope

- User-authorized plan: `plan/stage3c6_plan.md`.
- Reproduce the exact Stage 3C.5 P4 target-ROI suppression deficit at `t_pre`, then scan all 36 current-position `h_pre(t*)` layer boundaries for within-condition native residual rescue on the unchanged 24-base primary cohort.
- Gate within-block decomposition, residual-delta dose testing, and M/I controls prospectively and separately for Target A/B.
- Stop after one final classification and one recommendation. Token-type carriers, sink manipulation, learned residual features/subspaces, earlier-history search, Stage 4, multi-evidence, and failure analysis remain outside scope.

## Stage 3C.6 Completion

- Stage 3C.6 completed on 2026-09-04 with seven disjoint validation bases and all 24 frozen primary bases; technical acceptance and independent artifact validation both passed 20/20.
- Exact Stage 3C.5 P4 native/suppressed scores reproduced on 48/48 target/base cells. The post-RoPE past-token K/V audit was exact across 216 layer/candidate/boundary comparisons, including visual positions.
- Target A first met the robust RR 0.20 rule at layer 34; Target B did so at layer 35. Neither target met the robust RR 0.50 or 0.80 rule. Both broad profiles were classified late-only.
- Only Target A produced a valid prospectively selected four-layer region (31--34). Its strongest confirmed boundary was L33 `h_post_attn` (median gain 0.2014; median RR 0.4162), but no Attention or MLP transition increment was robust.
- The Target-A dose slope was positive on 22/24 bases, and target rescue exceeded M and I controls after Holm correction. These controls support target specificity but do not establish full residual mediation.
- Decision: **O4 — Residual Insufficiency** and exactly one review-only recommendation, **GO — Prior-Cache / Two-Query Interaction**. No recommended follow-on was started.

## Stage 3C.7 Authorized Scope

- User authorization received 2026-09-04 to execute `plan/stage3c7_plan.md` as one bounded within-condition prior-cache and current-residual joint-rescue action.
- Reuse the exact Stage 3C.6 seven-base validation and 24-base primary cohorts, Target A/B definitions, T ROI, P4 suppression, and A5000 runtime.
- Freeze K-only/V-only/K+V cache rescue, target-specific downstream-cache scopes, residual-only/full-cache/joint arms, target-specific 12-test Holm families, and recommendation rules before scoring.
- Run downstream joint K/V decomposition only if J4 is substantial; omit optional rollouts prospectively. Stop before token-type, sink, residual-feature, Stage 4, multi-evidence, or failure experiments.

## Stage 3C.7 Completion

- Stage 3C.7 completed on the frozen seven validation and 24 primary base problems with 20/20 acceptance criteria and 28/28 independent artifact checks passing.
- Native within-condition `t_pre` K+V rescue exactly recovered the tested P4 deficit for both targets. V-only rescue was robust and K-only rescue was not, while K+V exceeded V alone.
- Target A showed near-complete complementarity between its frozen L33 post-attention residual and L34--35 downstream cache (joint median RR 1.0006; O2). Target B's frozen L35 residual-plus-cache joint remained below the prospective 0.50 substantial threshold (median RR 0.4611; O1).
- The sole review-only recommendation is **GO — Token-Type Carrier Atlas**. No recommended follow-on, Stage 4, multi-evidence, sink, residual-feature, or failure experiment was started.

## Stage 3C.8 Authorized Scope

- User authorization received 2026-09-04 to execute `plan/stage3c8_plan.md` as one bounded Token-Type Carrier Atlas action.
- Reuse the exact 24 Stage 3C.7 primary bases only as historical anchors, use eight disjoint bases for mechanics, and obtain 64 target / 56 minimum fresh unique bases through an attention- and carrier-outcome-blind prospective screen.
- Run the frozen natural-`t_pre`, recent-reasoning, and prompt/question carrier atlases, with separate phase references and base-level inference. Run the long-horizon checkpoint extension only if its prospective carrier gate passes.
- Stop after one recommendation. No sink intervention, unconstrained history search, residual-feature learning, Stage 4, multi-evidence refresh, or failure analysis is authorized.


## Approved scope amendment —2026-09-13

The user narrows active Stage7A-Bench v2 to three mechanisms. Preserve completed Phantom/CharXiv. Continue MathWild only under the96-review semantic/source/readout A/B/C gate, then MMMU-Pro, then MMLongBench-Doc; complete eligible retained pilots and reduced comparison, give exactly one recommendation and STOP. Defer MathSight/MicroVQA/MedXpertQA-MM; no additional benchmark/model-scale/monitor/intervention/cohort work. Original broader plans/manifests remain historical. Binding amendment: `plan/stage7a_bench_v2_scope_amendment_20260913.md`. Existing Slurm113280/node02/tmux10 only. Resource estimate and active order are in phase memory/checklist.


## Stage14D request and G0 boundary — 2026-10-10T15:44:07.579363+00:00
User requests following `plan/stage14d_causal_evidence_acquisition_localization_plan.md`. Execute its preparation and explicit gates; no numeric GPU budget or predecessor-closure waiver has yet been approved. Concrete G0 package at `outputs/stage14d/reports/stage14d_g0_review_package.md`: Thinking300 outcome-stratified diagnostic families,120Instruct overlap; mainfivearms2100slots,≤144nestedcontinuations,≤24technicalcalls,≤150shortreadouts. CPUidentity/selection checks pass; genuineG1/G2/Qwen4Bprefix-maskvalidationpending. Proposedcalibration2GPUh, fullstage100GPUhproposalrequires actualcalibration/mainrelease. Stage14C-V rawC800complete butfinalclosureabsent. No14Dgenerationor14E/Faction.
