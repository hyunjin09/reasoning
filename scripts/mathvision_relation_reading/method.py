"""Render source regions and define the frozen MathVision comparison prompts."""

from itertools import product
import json

from PIL import Image, ImageDraw, ImageFont, ImageOps


ARMS = ("resample", "generic", "relation")
EXTRA_TOKENS = 40960
PLAN_TOKENS = 1024
READ_TOKENS = 2048
CHOOSE_TOKENS = 512
CHALLENGER_SEED = 137
PANEL_PIXELS = 576
TILES = tuple(row + col for row, col in product("ABCD", "1234"))


def schema(**properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


STRING = {"type": "string"}
TILE = {**STRING, "enum": ["NONE", "WHOLE", *TILES]}
PLAN_SCHEMA = schema(given=STRING, derive=STRING, read1=STRING, read2=STRING,
                     start1=TILE, end1=TILE, start2=TILE, end2=TILE)
READ_SCHEMA = schema(fact1=STRING, fact2=STRING, unclear=STRING)
CANDIDATE_NAMES = ("candidate_1", "candidate_2")
CANDIDATE = {**STRING, "enum": [*CANDIDATE_NAMES, "NONE"]}
CHOOSE_SCHEMA = schema(choice=CANDIDATE, refuted=CANDIDATE, witness=STRING)

PLAN_PROMPT = """

Plan what information you need to read directly from the figure to answer the question.
The additional copy has row bands A-D from top to bottom and column bands 1-4 from left to right, labeled outside the original pixels.
Return JSON. 'given' is a brief summary of what the question already supplies. 'derive' states the computation or decision without solving it.
In 'read1' and optionally 'read2' request the visible relationship or structured set of relationships that determines that computation. Name the roles or endpoints and the scope needed to distinguish them. Leave the value of every requested fact unknown. Request visual inputs to the computation, such as occupied and empty cells by row and column, instead of requesting its result. Use empty strings for unneeded reads.
Use 'start1' and 'end1' for the top-left and bottom-right band addresses of the first area needed, and 'start2' and 'end2' for an optional second area. Include both operands and any connections, axes or boundaries needed to read the relationship. Use WHOLE for both ends when the whole figure is needed, or NONE for both when the area is unneeded. Do not give a possible answer, solve the problem, or guess a visual value.
"""

READ_PROMPT = """

Make an independent visual inspection of the original figure using the question. The additional sheet contains two views drawn from the same original figure. Return JSON with directly visible information useful to solve the problem, in fact1 and fact2, and any unresolved information in unclear. Describe which entity, anchor, row, column, or endpoints a fact belongs to. An observation may list multiple related elements, including relevant empty cells or connecting edges. Report only what the figure shows; leave a fact empty if you cannot read it. Do not calculate or provide the final answer.
"""

RELATION_INSTRUCTIONS = """
Read the requested observations below. Use fact1 and fact2 in the same order as the requests. The requested facts have unknown values. Treat a requested entity not visible in the figure as unresolved rather than assuming it. Preserve the frame that distinguishes the related entities; a matching number alone is insufficient.
"""

SOLVE_CONTEXT = """

An independent read of the same source is supplied below. Use these observations where supported by the original figure. Keep uncertainty on any unresolved fact. Solve the original problem and follow its requested final answer format.
"""


def parse(raw, contract):
    try:
        value = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(value, dict) or set(value) != set(contract["required"]):
        return None
    for name, field in contract["properties"].items():
        if not isinstance(value[name], str) or ("enum" in field and value[name] not in field["enum"]):
            return None
    return value


def parse_targets(plan):
    if not plan:
        return [], []
    requests = [(f"fact{i}", plan[f"read{i}"].strip()) for i in (1, 2) if plan[f"read{i}"].strip()]
    scopes = []
    for i in (1, 2):
        start, end = plan[f"start{i}"], plan[f"end{i}"]
        if start == end == "NONE":
            continue
        if start == end == "WHOLE":
            scopes.append((start, end))
        elif start in TILES and end in TILES and start[0] <= end[0] and start[1] <= end[1]:
            scopes.append((start, end))
    if requests and not scopes:
        scopes.append(("WHOLE", "WHOLE"))
    return requests, scopes


def guide(source):
    margin = max(17, min(92, round(max(source.size) * 0.06)))
    width, height = source.size
    canvas = Image.new("RGB", (width + 2 * margin, height + 2 * margin), "white")
    canvas.paste(source, (margin, margin))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=max(10, round(margin * 0.65)))
    fill = (17, 66, 149)
    for band in range(4):
        x = margin + (band + 0.5) * width / 4
        y = margin + (band + 0.5) * height / 4
        for z in (margin / 2, height + 1.5 * margin):
            draw.text((x, z), str(band + 1), font=font, fill=fill, anchor="mm")
        for z in (margin / 2, width + 1.5 * margin):
            draw.text((z, y), "ABCD"[band], font=font, fill=fill, anchor="mm")
        if band:
            x = round(margin + band * width / 4)
            y = round(margin + band * height / 4)
            draw.line((x, margin // 2, x, margin - 1), fill=fill, width=2)
            draw.line((x, margin + height, x, height + 3 * margin // 2), fill=fill, width=2)
            draw.line((margin // 2, y, margin - 1, y), fill=fill, width=2)
            draw.line((margin + width, y, width + 3 * margin // 2, y), fill=fill, width=2)
    return canvas


def crop(source, start, end):
    if start == end == "WHOLE":
        return source, (0, 0, *source.size)
    width, height = source.size
    x0, x1 = int(start[1]) - 1, int(end[1])
    y0, y1 = ord(start[0]) - ord("A"), ord(end[0]) - ord("A") + 1
    # One eighth of a band keeps connectors and marks next to the selected border in view.
    bounds = (
        max(0, round((x0 - 0.125) * width / 4)),
        max(0, round((y0 - 0.125) * height / 4)),
        min(width, round((x1 + 0.125) * width / 4)),
        min(height, round((y1 + 0.125) * height / 4)),
    )
    return source.crop(bounds), bounds


def views(source, scopes):
    requested = (list(scopes) + [("WHOLE", "WHOLE")] * 2)[:2]
    canvas = Image.new("RGB", (PANEL_PIXELS * 2, PANEL_PIXELS), (243, 244, 246))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=20)
    locations = []
    for i, scope in enumerate(requested):
        view, bounds = crop(source, *scope)
        tile = ImageOps.contain(view, (PANEL_PIXELS - 24, PANEL_PIXELS - 42), Image.Resampling.LANCZOS)
        x = i * PANEL_PIXELS + (PANEL_PIXELS - tile.width) // 2
        y = 30 + (PANEL_PIXELS - 30 - tile.height) // 2
        canvas.paste(tile, (x, y))
        draw.text((i * PANEL_PIXELS + 12, 4), f"View {i + 1}", font=font, fill=(30, 46, 69))
        locations.append({"scope": list(scope), "bounds": list(bounds)})
    return canvas, locations


def observations(read):
    if not read:
        return {}
    facts = {k: v.strip() for k, v in read.items() if v.strip()}
    return facts if any(k in facts for k in ("fact1", "fact2")) else {}


def choose_prompt(ordered):
    lines = [f"{label}:\n{ordered[label]}" for label in CANDIDATE_NAMES]
    return "\n\n" + "\n\n".join(lines) + """

Compare these two answers using the original question and figure. Check the specific visual relationship or calculation that distinguishes the answers. Return JSON. Set choice to candidate_1 or candidate_2 only if its final answer is supported, or NONE if the difference cannot be resolved. Set refuted to the other candidate if you can show why its final answer is false, or NONE. In witness, identify the decisive fact or calculation concisely. Candidate identifiers are separate from the original question's answer choices. Do not generate a new answer.
"""
