"""Logged and checkpointed requests to the existing Sol vision endpoint via Codex."""
import json
from pathlib import Path
import re
import subprocess
from threading import Event
import time

from jsonschema import Draft202012Validator, ValidationError

from common import ROOT, indexed, now, read_json, read_rows, write, write_json

MODEL = "gpt-6.2-sol"
HERE = Path(__file__).parent
BOOL = {"type":"boolean"}
STRING = {"type":"string"}


def enum(*values):
    return {"type":"string","enum":list(values)}


def obj(**fields):
    return {"type":"object","properties":fields,"required":list(fields),"additionalProperties":False}


def array(struct):
    return {"type":"array","items":struct}


class ProviderLimit(RuntimeError):
    pass


class Sol:
    def __init__(self, run, deadline):
        self.run = run
        self.deadline = deadline
        self.stop = Event()
        self.context = run / "provider_context"
        self.context.mkdir(exist_ok=True)

    def call(self, directory, stage, instruction, rows, record_schema, view=None):
        """The callable validates the exact requested IDs on resume as well as after inference."""
        if not rows:
            return {}
        directory.mkdir(parents=True, exist_ok=True)
        ids = {r["id"] for r in rows}
        if len(ids) != len(rows):
            raise ValueError(f"Nonunique source IDs in {stage}")
        schema = obj(items=array(record_schema))
        validator = Draft202012Validator(schema)

        def validate(raw):
            data = read_json(raw)
            validator.validate(data)
            decisions = indexed(data["items"])
            if decisions.keys() != ids:
                raise ValueError("Missing, extra or mismatched response IDs")
            return decisions

        done = directory / f"{stage}.json"
        if done.exists():
            return validate(done)
        payload = []
        attachments = {}
        for row in rows:
            item = dict(row)
            if view is not None:
                image = str((ROOT / item.pop(view)).resolve())
                item["attachment"] = attachments.setdefault(image, len(attachments)+1)
            payload.append(item)
        prompt = instruction.rstrip()+"\n\nRecords (image attachments numbered from 1):\n"+json.dumps(payload, ensure_ascii=False)
        schema_path = directory / f"{stage}.schema.json"
        prompt_path = directory / f"{stage}.prompt.txt"
        write_json(schema_path, schema)
        write(prompt_path, prompt+"\n")
        for attempt in (1, 2):
            if self.stop.is_set() or time.time() >= self.deadline:
                raise ProviderLimit("Label budget or provider stopping condition reached")
            artifact = directory / f"{stage}.{attempt}"
            raw = artifact.with_suffix(f".{attempt}.response.json")
            raw.unlink(missing_ok=True)
            argv = ["codex","exec","--ignore-user-config","--ephemeral","--skip-git-repo-check",
                    "-C",str(self.context),"--sandbox","read-only","-m",MODEL,
                    "-c",'model_reasoning_effort="medium"',"-c",'web_search="disabled"',
                    "--json","--output-schema",str(schema_path),"-o",str(raw)]
            for img in attachments:
                argv.extend(["-i",img])
            argv.append("-")
            write_json(Path(str(artifact)+".call.json"),{"argv":argv,"prompt":str(prompt_path),"started_at":now(),"attachments":list(attachments)})
            log = Path(str(artifact)+".events.jsonl")
            stderr = Path(str(artifact)+".stderr")
            try:
                with prompt_path.open("rb") as inp,log.open("wb") as out,stderr.open("wb") as err:
                    status = subprocess.run(argv, stdin=inp, stdout=out, stderr=err, timeout=330).returncode
                events = read_rows(log)
                diagnostics = json.dumps([e for e in events if e.get("type") in {"error","turn.failed"}])+stderr.read_text(errors="replace")
                if status and re.search(r"usage limit|rate limit|insufficient.quota|too many requests|429 Too Many|out of credits|401 Unauthorized|403 Forbidden|model .*not supported|rate_limit_exceeded", diagnostics, re.I):
                    self.stop.set()
                    raise ProviderLimit(diagnostics[:450])
                if status or not any(e.get("type")=="turn.completed" for e in events):
                    raise ValueError(f"Codex status {status}: {diagnostics[:450]}")
                if any(e.get("item",{}).get("type") not in {None,"agent_message","reasoning"} for e in events):
                    raise ValueError("Unexpected tool use in a blinded labeling request")
                result = validate(raw)
                write_json(done,{"items":list(result.values())})
                return result
            except (subprocess.TimeoutExpired, ValueError, OSError, ValidationError) as exc:
                write_json(Path(str(artifact)+".failure.json"),{"reason":str(exc)[:900],"at":now()})
                if attempt == 2:
                    raise RuntimeError(f"{stage} failed twice: {str(exc)[:500]}") from exc
                time.sleep(2)
