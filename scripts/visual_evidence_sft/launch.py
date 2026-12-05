"""Submit independent Slurm fits and release them once their shared inputs are verified."""
import argparse
from datetime import timedelta
from getpass import getuser
from importlib.metadata import version
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

from records import ARMS, CHECKPOINT, DIAGNOSTIC, REVISION, ROOT
from common import digest, now, read_json, write_json
from evaluate import PROTOCOL_DIR, VENDOR

HERE = Path(__file__).resolve().parent
SCORER = "c969af54173a5b5393a6dfe8304dd87423fc9388"
DIAGNOSTIC_JOB = "15128"
REAUDIT = ROOT / "runs/visual_evidence_preference_20261205_reaudit_v5/diagnostics"
MIN_BACKFILL_MINUTES = 180


def invocation(run, action, minutes, flags=()):
    return ["sbatch", "--parsable", "--partition=gpu", "--qos=gpu-large", "--nodes=1", "--ntasks=8",
            "--cpus-per-task=8", "--gres=gpu:h100:8", "--mem=150G", f"--time={minutes}",
            "--no-requeue", f"--chdir={ROOT}", f"--job-name=ve-sft2b-{action}",
            f"--output={run}/logs/{action}-%j.log", *flags,
            str(run / "code/visual_evidence_sft/slurm.sh"), str(run), action]


def group_job(run, arm, minutes, archived_diagnostic=False):
    if arm not in ARMS:
        raise ValueError(arm)
    flags = ["--hold"]
    if not archived_diagnostic:
        flags.extend([f"--dependency=afterok:{DIAGNOSTIC_JOB}", "--kill-on-invalid-dep=yes"])
    if minutes > MIN_BACKFILL_MINUTES:
        flags.append(f"--time-min={MIN_BACKFILL_MINUTES}")
    return invocation(run, arm, minutes, flags)


def repo_head(path):
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def digest_code(code):
    return {str(path.relative_to(code)): digest(path) for path in sorted(code.glob("*/*")) if path.is_file()}


def freeze_code(run):
    code = run / "code"
    code.mkdir()
    for sub, files in {
        "visual_evidence_sft": sorted(HERE.glob("*.py")) + [HERE / "slurm.sh"],
        "visual_evidence_preference": [HERE.parent / "visual_evidence_preference/common.py"],
    }.items():
        (code / sub).mkdir()
        for source in files:
            shutil.copy2(source, code / sub / source.name)
    return digest_code(code)


def environment(run):
    from train import ALPHA, FIT_SETTINGS, LORA_DROPOUT, RANK
    from verify import WEIGHTS_SHA256

    scorer = VENDOR / "lmms_eval/tasks/mathvision"
    if repo_head(VENDOR) != SCORER:
        raise ValueError("The LMMS-Eval scorer revision is not the historical pinned revision")
    packages = {name: version(name) for name in ("torch", "transformers", "peft", "vllm", "accelerate",
                                                   "pillow", "qwen-vl-utils", "pyarrow")}
    if (packages["peft"], packages["transformers"], packages["vllm"]) != ("0.18.0", "4.57.1", "0.11.0"):
        raise ValueError("The resolved Qwen/PEFT/vLLM versions changed")
    path = run / "candidates.jsonl"
    if digest(path) != read_json(run / "frozen_data.json")["candidates_sha256"]:
        raise ValueError("Frozen candidates changed")
    return {"seed": 42, "checkpoint": str(CHECKPOINT), "checkpoint_revision": REVISION, "checkpoint_sha256": WEIGHTS_SHA256,
            "harmonized_fit_settings": FIT_SETTINGS | {"dtype": "bf16", "optimizer": "adamw_torch_fused", "world_size": 8,
                                                       "lora_r": RANK, "lora_alpha": ALPHA, "lora_dropout": LORA_DROPOUT},
            "dev_candidates_sha256": digest(path), "mathvision_inputs_sha256": digest(PROTOCOL_DIR / "inputs.json"),
            "lmms_eval": {"revision": SCORER, "files": {n: digest(scorer / n) for n in ("utils.py", "eval_utils.py")}},
            "environment": packages}


def require_diagnosis(directory):
    raw_path, summary_path = (directory / name for name in ("full_receipt.json", "summary.json"))
    raw, summary = read_json(raw_path), read_json(summary_path)
    if raw["items"] != 5625 or raw["arms"] != {"free": 5625, "with_image": 5629, "text_only": 5629}:
        raise ValueError("Full 4B inference coverage did not match the frozen diagnostic")
    if summary["n"] != 5625 or sum(summary["free"].values()) != 5625 or summary["comparison"]["pairs"] != 5629:
        raise ValueError("The full diagnostic output audit has incomplete coverage")
    return {"diagnostic_items": raw["items"], "comparisons": summary["comparison"]["pairs"],
            "diagnostic_raw_sha256": digest(raw_path), "diagnostic_audit_sha256": digest(summary_path)}


def require_archived_reaudit(base, archive):
    summary_path = archive / "summary.json"
    receipt_path = archive / "audit_verification.json"
    summary, receipt = read_json(summary_path), read_json(receipt_path)
    comparisons = digest(base / "pair_outcomes.jsonl")
    if (summary["n"] != 5625 or sum(summary["answer"].values()) != 5625 or receipt["coverage"] != 5625
            or not summary["literal_full_output"] or not summary["parent_ab_unchanged"]
            or summary["parent_comparison_sha256"] != comparisons or receipt["unchanged_base_ab_sha256"] != comparisons
            or receipt["audit_sha256"] != digest(archive / "item_audit.jsonl")):
        raise ValueError("The archived full-output re-audit did not match the completed 4B diagnosis")
    return {"reaudit_summary_sha256": digest(summary_path), "reaudit_receipt_sha256": digest(receipt_path),
            "diagnostic_comparisons_sha256": comparisons}


def require_fit_data(run, archived_diagnostic=False):
    from train import independent_data
    from verify import WEIGHTS_SHA256

    diagnostic = require_diagnosis(DIAGNOSTIC / "diagnostics")
    if archived_diagnostic:
        diagnostic.update(require_archived_reaudit(DIAGNOSTIC / "diagnostics", REAUDIT))
    receipt = read_json(run / "answers/verified_loader.json")
    rows = independent_data(run, False)
    data_sha = digest(run / "answers/reviewed.jsonl")
    render_code = {name: digest(HERE / name) for name in ("train.py", "records.py")}
    if (receipt["phase"] != "full" or receipt["rows"] != len(rows) or receipt["shared_data_sha256"] != data_sha
            or set(receipt["full_tensor_loads"]) != set(ARMS) or set(receipt["supervised_tokens"]) != set(ARMS)):
        raise ValueError("The exact training data needs a full native Qwen loader verification")
    if receipt["checkpoint_sha256"] != WEIGHTS_SHA256 or receipt["render_code_sha256"] != render_code:
        raise ValueError("Verified model or training code changed")
    return diagnostic | {"training_rows": len(rows), "training_data_sha256": data_sha, "loader_receipt": receipt}


def persist_once(path, payload):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")


def send(job, receipt_path):
    result = subprocess.run(job, text=True, capture_output=True, check=False)
    receipt = {"at": now(), "argv": job, "returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
    job_id = result.stdout.strip().split(";")[0]
    if result.returncode == 0 and job_id.isdecimal():
        receipt["job_id"] = job_id
    write_json(receipt_path, receipt)
    if "job_id" not in receipt:
        raise RuntimeError(f"Slurm did not accept a job: {result.stderr.strip()} {result.stdout.strip()}")
    return job_id


def submit(run, action, minutes, preview, archived_diagnostic=False):
    if minutes <= 0 or run.parent != ROOT / "runs":
        raise ValueError("Use a positive wall-time cap and a project run directory")
    commands = {arm: group_job(run, arm, minutes, archived_diagnostic) for arm in ARMS} if action == "fit" else {
        action: invocation(run, action, minutes)}
    if preview:
        print(f"Per job: 8 H100s × at most {timedelta(minutes=minutes)}")
        for cmd in commands.values():
            print(shlex.join(cmd))
        return

    code = run / "code"
    (run / "logs").mkdir(exist_ok=True)
    evidence = environment(run)
    if action == "fit":
        lifecycle = run / "launch.json"
        if lifecycle.exists():
            raise FileExistsError(f"A fit submission is already recorded: {lifecycle}")
        if archived_diagnostic:
            evidence.update(require_fit_data(run, archived_diagnostic=True))
        evidence["code"] = freeze_code(run)
    else:
        lifecycle = run / f"launch-{action}.json"
        original = read_json(run / "launch.json")
        evidence["code"] = digest_code(code)
        if evidence["code"] != original["code"]:
            raise ValueError("The frozen runner changed since training")
        for arm in ARMS:
            artifact = run / "fit" / arm
            if digest(artifact / "adapter/adapter_model.safetensors") != read_json(artifact / "complete.json")["adapter_sha256"]:
                raise ValueError(f"Adapter {arm} lacks a verified fit receipt")
        if action == "mathvision":
            evidence["dev_results_sha256"] = digest(run / "evaluation/dev/results.json")
    lock = {"at": now(), "action": action, "workdir": str(ROOT), "commands": commands, "git_commit": repo_head(ROOT),
            "maximum_wall_minutes_per_job": minutes, "maximum_gpu_hours_group": len(commands) * 8 * minutes / 60,
            "release_after_gpu_job": None if archived_diagnostic or action != "fit" else DIAGNOSTIC_JOB,
            "archived_diagnostic": archived_diagnostic, **evidence}
    persist_once(lifecycle, lock)
    results = {}
    for arm, cmd in commands.items():
        results[arm] = send(cmd, run / f"submission-{arm}.json")
        print(arm, results[arm], flush=True)
    write_json(run / f"jobs-{action}.json", results)


def live_jobs():
    result = subprocess.check_output(["squeue", "-u", getuser(), "-h", "-o", "%i|%T|%r|%Q"], text=True)
    parsed = (line.split("|", 3) for line in result.splitlines())
    return {job: (state, reason, int(priority)) for job, state, reason, priority in parsed}


def release(run, watch):
    manifest = read_json(run / "launch.json")
    attested = run / "fit_ready.json"
    finished = run / "fit_release.json"
    if finished.exists():
        return
    jobs = read_json(run / "jobs-fit.json")
    if set(jobs) != set(ARMS) or len(set(jobs.values())) != len(ARMS) or not all(x.isdecimal() for x in jobs.values()):
        raise ValueError("Expected exactly three independent training job IDs")
    needed = (DIAGNOSTIC / "diagnostics/full_receipt.json", DIAGNOSTIC / "diagnostics/summary.json",
              run / "answers/verified_loader.json")
    archived = manifest.get("archived_diagnostic", False)
    if archived:
        needed += (DIAGNOSTIC / "diagnostics/pair_outcomes.jsonl", REAUDIT / "summary.json",
                   REAUDIT / "audit_verification.json", REAUDIT / "item_audit.jsonl")
    previous_missing = []
    while missing := [path for path in needed if not path.is_file()]:
        if not watch:
            raise FileNotFoundError(", ".join(str(path) for path in missing))
        current = live_jobs()
        if not any(job in current for job in jobs.values()):
            raise RuntimeError("The held fit jobs are no longer in the queue")
        if missing != previous_missing:
            print(f"{now()} waiting for {', '.join(str(path.name) for path in missing)}", flush=True)
            previous_missing = missing
        time.sleep(60)

    proof = require_fit_data(run, archived_diagnostic=archived)
    if archived and any(manifest[key] != value for key, value in proof.items()):
        raise ValueError("Archived fit inputs changed since submission")
    if digest_code(run / "code") != manifest["code"]:
        raise ValueError("Frozen fit runner no longer matches the submission")
    if not attested.exists():
        write_json(attested, {"at": now(), "jobs": jobs, "launch_sha256": digest(run / "launch.json"), **proof})
    check = read_json(attested)
    if check["jobs"] != jobs or any(check[key] != value for key, value in proof.items()):
        raise ValueError("Readiness evidence changed since the initial release check")
    states = live_jobs()
    results = {}
    for arm, job in jobs.items():
        state, reason, priority = states.get(job, ("terminal", "not in live queue", -1))
        if state == "PENDING" and priority == 0 and reason != "JobHeldAdmin":
            subprocess.run(["scontrol", "release", job], check=True)
            results[arm] = {"job": job, "released": True}
        else:
            results[arm] = {"job": job, "state": state, "reason": reason}
    write_json(finished, {"at": now(), "jobs": results, "release_inputs_sha256": digest(attested)})
    print(f"{now()} fit release {results}", flush=True)


def check_fit(run, arm, job_id):
    attestation = read_json(run / "fit_ready.json")
    manifest = read_json(run / "launch.json")
    if attestation["jobs"][arm] != job_id or attestation["launch_sha256"] != digest(run / "launch.json"):
        raise ValueError("Job ID or frozen launch differs from the verified release")
    if digest_code(run / "code") != manifest["code"]:
        raise ValueError("The frozen runner changed after queueing")
    evidence = require_fit_data(run, archived_diagnostic=manifest.get("archived_diagnostic", False))
    if any(attestation[key] != val for key, val in evidence.items()):
        raise ValueError("A fit input changed after the three-way comparison was frozen")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("action", choices=("fit", "dev", "mathvision", "release", "check-fit"))
    parser.add_argument("--minutes", type=int)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--archived-diagnostic", action="store_true",
                        help="Fit using transferred completed 4B receipts, with independent local Slurm job IDs")
    parser.add_argument("--arm", choices=ARMS)
    args = parser.parse_args()
    if args.archived_diagnostic and args.action != "fit":
        parser.error("--archived-diagnostic is specified only on fit submission")
    try:
        run = args.run.resolve()
        if args.action == "release":
            release(run, args.watch)
        elif args.action == "check-fit":
            check_fit(run, args.arm, os.environ["SLURM_JOB_ID"])
        else:
            if args.minutes is None:
                parser.error("--minutes is required for a submission")
            submit(run, args.action, args.minutes, args.preview, args.archived_diagnostic)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
