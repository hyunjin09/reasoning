"""Matched evidence-only read prompts and a shared image-backed solver."""

ARMS = ("generic", "structure")
READ_CAP = 512
SOLVE_CAP = 40448
SOLVE_SEED = 131

READ_INSTRUCTION = """

For this call, return a short inventory of observable visual evidence needed by the question. Do not solve the problem or choose an answer. Keep it within 180 words. Quote exact labels, values, and markings where readable. Use ? for anything you cannot resolve from the image. Report facts about the original image.
"""

READ_SUFFIX = {
    "generic": READ_INSTRUCTION + "Describe the visible evidence in concise bullets, organized in the natural reading order of the picture.",
    "structure": READ_INSTRUCTION + """Write the smallest complete structure relevant to the question. Use the format that matches the source:
- Path, map, or connected diagram: list nodes or named parts and their actual connections, with endpoints, crossings versus joins, branches, and the boundary if relevant.
- Grid, graph, table, or measured figures: use one shared frame. Record row and column, or axis and scale; bind each value, mark or object to its place. Include the neighboring reference when reading a tick or endpoint.
- Stacked symbols or arithmetic: transcribe every row in order, keeping alignment, signs, the dividing rule and the result row visible in the transcript.
- Other diagrams: name each relevant object and attach each label, marking, number or relation to its owner or both endpoints. Record which sides or parts meet.
Inventory the needed parts before writing their connections. Check that each needed row, endpoint or term is represented once. Keep an unresolved position explicit as ?. Report visual observations only.""",
}


def solve_suffix(observation):
    return (
        "\n\nA separate reading of the original picture is provided below. Use the source picture and the question to check it. "
        "Establish which objects or positions the facts refer to before calculating. Resolve a missing or conflicting fact from the original if possible. "
        "Then solve the original problem in its specified answer format.\n\n"
        "<visual_observations>\n" + observation.strip() + "\n</visual_observations>"
    )
