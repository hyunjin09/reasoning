"""Submit the full diagnostic only after verified labels and code are frozen."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess

from common import ROOT, digest, now, read_json, write_json, write

def submit(run, gpus, minutes):
    if gpus!=8 or not 0 < minutes <= 180:
        raise SystemExit("GPU resources are outside the approved mode")
    manifest=run/"diagnostics/manifest.json"
    if not manifest.exists() or not (run/"initial_delivery/verification.json").exists():
        raise SystemExit("Initial delivery and diagnostic manifest are required")
    if (run/"diagnostics/slurm_submission.json").exists():
        raise SystemExit("There is already a submission receipt; inspect Slurm before any supported resumption")
    mm=f"{minutes//60}:{minutes%60:02d}:00"
    code=run/"code"
    hashed=[code/"common.py",code/"infer.py",code/"slurm.sh",run/"diagnostics/requests.json",run/"diagnostics/smoke_ids.json"]
    write(run/"gpu_code_input.sha256","".join(f"{digest(p)}  {p}\n" for p in hashed))
    (run/"logs").mkdir(exist_ok=True)
    argv=[
        "sbatch","--parsable","--partition=gpu",f"--qos={'gpu-normal' if minutes<=120 else 'gpu-large'}",
        "--nodes=1",f"--ntasks={gpus}","--cpus-per-task=8",f"--gres=gpu:h100:{gpus}","--mem=150G",
        f"--time={mm}",f"--chdir={ROOT}","--job-name=ve-pref-qwen4b",f"--output={run}/logs/slurm-%j.log",
        str(code/"slurm.sh"),str(run),
    ]
    write_json(run/"diagnostics/slurm_launch_config.json",{
        "at":now(),"argv":argv,"command":shlex.join(argv),"gpus":gpus,"wall_minutes":minutes,
        "gpu_hour_cap":gpus*minutes/60,"input_manifest_sha256":digest(manifest),
        "config":read_json(manifest),
    })
    completed=subprocess.run(argv,text=True,capture_output=True,check=True,cwd=ROOT)
    raw=completed.stdout.strip()
    job=raw.split(";",1)[0]
    if not job.isdecimal():
        raise RuntimeError(f"Unrecognized Slurm submission receipt: {raw}")
    write_json(run/"diagnostics/slurm_submission.json",{"at":now(),"job_id":job,"raw":raw,"argv":argv,
                                                       "raw_error":completed.stderr})
    print(job)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("--gpus",type=int,required=True)
    p.add_argument("--minutes",type=int,required=True)
    a=p.parse_args()
    submit(a.run.resolve(),a.gpus,a.minutes)
