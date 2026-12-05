#!/usr/bin/env bash
set -euo pipefail
run="${1:?run directory required}"
cd /home/hyunjin/projects/reasoning
export PYTHONUNBUFFERED=1
exec > >(tee -a "$run/post_diagnostic.log") 2>&1
exec 8>"$run/post_diagnostic.lock"
flock -n 8
job=$(.venv/bin/python -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["job_id"])' "$run/diagnostics/slurm_submission.json")
while true; do
    test ! -e "$run/STOP" || exit 0
    state=$(sacct -j "$job" -X -n -P --format=JobID,State | awk -F'|' -v job="$job" '$1==job{print $2}')
    case "$state" in
      COMPLETED) break ;;
      FAILED*|CANCELLED*|TIMEOUT*|OUT_OF_MEMORY*|NODE_FAIL*|BOOT_FAIL*|PREEMPTED*|DEADLINE*|REVOKED*)
        printf 'Slurm %s stopped before post-processing: %s\n' "$job" "$state"
        exit 2 ;;
    esac
    sleep 60
done
test ! -e "$run/STOP" || exit 0
sacct -j "$job" -X -P --format=JobID,State,ExitCode,Elapsed,AllocTRES,Timelimit,Start,End > "$run/diagnostics/slurm_terminal.tsv"
.venv/bin/python -B "$run/code/infer.py" "$run" full --verify
.venv/bin/python -B "$run/code/diagnose.py" "$run"
test ! -e "$run/STOP" || exit 0
.venv/bin/python -B "$run/code/annotate.py" "$run" expand
.venv/bin/python -B "$run/code/delivery.py" "$run" final
