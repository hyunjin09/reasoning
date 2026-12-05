"""Training-free MathVision lookback, single-premise checking, and comparison."""
import asyncio
import json

PLAN_TOKENS = 384
READ_TOKENS = 256
SOLVE_TOKENS = 40960

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "step": {"type": "string"},
        "premise": {"type": "string"},
        "alternative": {"type": "string"},
        "distinction": {"type": "string"},
    },
    "required": ["step", "premise", "alternative", "distinction"],
    "additionalProperties": False,
}
READ_SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["USE", "KEEP"]},
        "judgment": {"type": "string", "enum": ["A", "B", "NEITHER", "UNRESOLVED", "OBSERVATION"]},
        "observation": {"type": "string"},
    },
    "required": ["decision", "judgment", "observation"],
    "additionalProperties": False,
}

READ_CONTRACT = """
Report at most one visually supported fact needed in a concrete step of this problem.
Name the relevant entities and the reference or frame in the observation. Use only the
original image and stated facts. Diagram lengths/angles are not measured values without
an explicit scale or marking. Do not report the final answer. If the requested observation
is unreadable, irrelevant, or unsupported by the image, return KEEP, with an empty
observation. Return USE only when a definite, relevant source observation can be stated.
Return the requested JSON only."""


def values(raw, schema):
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    if not isinstance(data, dict) or set(data) != set(schema["properties"]):
        return {}
    if not all(isinstance(value, str) for value in data.values()):
        return {}
    return {key: value.strip() for key, value in data.items()}


def early_thinking(old):
    return old["prefix"].split("</think>", 1)[0].replace("<think>", "").strip()


def plan_prompt(prefix):
    return f"""

Identify the first explicit image-dependent premise used to justify a concrete
mathematical step in the provisional reasoning below. Use only parts actually
visible in the original image. If there is no identifiable premise, or it was
already given in the text or is a value to compute, return empty fields.
Write the step briefly. Give the premise as one sentence naming the relevant
objects and reference frame. Give a second plausible interpretation of those
same objects, only if visually distinguishable and it changes the calculation.
State what visual relation distinguishes the two, without saying which one is
correct. Leave alternative and distinction empty when there is no useful
alternative. Do not include a final answer, a calculation result, or answer
options. Return JSON with step, premise, alternative, and distinction.

Provisional reasoning excerpt:
{prefix}
"""


def read_prompt(arm, prefix, plan, flip):
    preamble = (
        "\n\nReview the original image before the next step. Treat any provisional "
        "reasoning as unverified.\n"
    )
    excerpt = f"Provisional reasoning excerpt:\n{prefix}\n"
    if arm == "lookback":
        return preamble + excerpt + "Reinspect the original image for one relation that would help solve the problem. Write OBSERVATION if you use it." + READ_CONTRACT
    if arm == "single":
        return preamble + f"""
The next mathematical step depends on this proposed visual premise.
Step: {plan['step']}
A: {plan['premise']}
Compare A to the original image. Write A only if supported by the image, or
NEITHER if the image clearly refutes it and you can state a specific correction.
Use UNRESOLVED when the image does not settle it.
""" + READ_CONTRACT
    a, b = (plan["alternative"], plan["premise"]) if flip else (plan["premise"], plan["alternative"])
    return preamble + f"""
Two tentative interpretations of the same image relation are shown in arbitrary order.
Mathematical step affected: {plan['step']}
A: {a}
B: {b}
What to distinguish: {plan['distinction']}
Report A or B only if the image provides distinguishing support.
Write NEITHER if both are visibly incorrect. Write UNRESOLVED if both are possible
or the source cannot settle the matter.
""" + READ_CONTRACT


async def run_methods(worker, entry, image_input, old, arms):
    key = entry["id"]
    prefix = early_thinking(old)
    plan_result = {"raw": "", "tokens": 0}
    if prefix and any(arm != "lookback" for arm in arms):
        plan_result = await worker.generate(
            image_input, plan_prompt(prefix), f"{key}:plan", PLAN_TOKENS, auxiliary=True, schema=PLAN_SCHEMA
        )
    plan = values(plan_result["raw"], PLAN_SCHEMA)
    premise_present = bool(plan.get("premise") and plan.get("step"))
    comparison_present = bool(
        premise_present and plan.get("alternative") and plan.get("distinction")
        and plan["alternative"].casefold() != plan["premise"].casefold()
    )

    async def run_arm(arm):
        record = {
            **old, "arm": arm, "decision": "no_premise", "source": "baseline",
            "new_tokens": 0, "shared_plan_tokens": plan_result["tokens"],
            "plan": plan, "plan_raw": plan_result["raw"],
        }
        if arm != "lookback" and not premise_present:
            return record
        if arm == "compare" and not comparison_present:
            return {**record, "decision": "no_alternative"}
        flip = bool(int(key) % 2)
        read = await worker.generate(
            image_input, read_prompt(arm, prefix, plan, flip), f"{key}:{arm}:read",
            READ_TOKENS, auxiliary=True, schema=READ_SCHEMA
        )
        checked = values(read["raw"], READ_SCHEMA)
        allowed = {"lookback": {"OBSERVATION"}, "single": {"A", "NEITHER"}, "compare": {"A", "B"}}[arm]
        record.update({
            "decision": "keep" if checked else "invalid_read", "read": checked,
            "read_raw": read["raw"], "read_finish": read["finish_reason"],
            "read_prompt_tokens": read["prompt_tokens"], "new_tokens": read["tokens"],
            "flipped_candidates": arm == "compare" and flip,
        })
        if (
            checked.get("decision") != "USE" or checked.get("judgment") not in allowed
            or not checked.get("observation")
        ):
            return record
        hint = (
            "\n\nA reading of the original image suggested the following observation. "
            "Check that it agrees with the original and use it where relevant.\n"
            + checked["observation"]
        )
        repaired = await worker.generate(image_input, hint, f"{key}:{arm}:solve", SOLVE_TOKENS)
        if not repaired["raw"].rpartition("</think>")[2].strip() or "</think>" not in repaired["raw"]:
            return {
                **record, "decision": "repair_uncommitted",
                "repair": repaired, "new_tokens": read["tokens"] + repaired["tokens"],
            }
        return {
            **record, **repaired, "decision": "used", "source": "new",
            "new_tokens": read["tokens"] + repaired["tokens"],
        }

    return await asyncio.gather(*(run_arm(arm) for arm in arms))
