"""Choose self-contained scalar questions and map a committed value to its option."""

import argparse
import ast
from functools import lru_cache
import json
from pathlib import Path
import re

import sympy as math

from candidates import answer_key, final_segment
from data import read_test


CHOICES = "ABCDE"
NUMBER = r"[+-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)"
UNIT = r"(?:degrees?|deg|cm|mm|km|m|inches?|in|ft|feet|yards?|yd|miles?|mi|meters?|metres?|seconds?|sec|s|minutes?|min|hours?|hr|days?|dollars?|cents?|kg|g|ml|l|%|°)(?:\^?\{?[23]\}?)?"
REQUIRE_STEM = re.compile(r"\b(?:what|how|find|compute|calculate|determine|closest to|approximate|which number)\b", re.I)
CHOICE_DEPENDENT = re.compile(r"\b(?:which of|which one|following|among the|of these|which choice|which value|which option|could be|can be true|cannot be|not necessarily|except|statement is)\b", re.I)
NEAREST = re.compile(
    r"\b(?:closest|nearest)\s+to\s*(?:<image\d+>)?\s*[.?:]?$|"
    r"\bwhich\s+(?:whole\s+number|answer\s+choice)\s+is\s+(?:closest|nearest)\s+to\b",
    re.I,
)
INSTRUCTION = '\nSolve the question from its statement and image. Give the actual numerical quantity in the units asked for, using an exact value when possible. Put only the numerical value inside one \\boxed{}.'


def brace_group(text, start):
    if text[start:start+1] != "{":
        raise ValueError("Expected TeX braces")
    depth = 1
    for i in range(start+1,len(text)):
        depth += (text[i]=="{")-(text[i]=="}")
        if depth==0:
            return text[start+1:i],i+1
    raise ValueError("Unbalanced TeX braces")


def numeric_syntax(text):
    text = text.replace(r"\dfrac",r"\frac").replace(r"\tfrac",r"\frac")
    out = []
    i = 0
    while i < len(text):
        if text.startswith(r"\frac",i):
            a,j = brace_group(text,i+5)
            b,i = brace_group(text,j)
            out.append(f"(({numeric_syntax(a)})/({numeric_syntax(b)}))")
        elif text.startswith(r"\sqrt",i):
            a,i = brace_group(text,i+5)
            out.append(f"sqrt({numeric_syntax(a)})")
        else:
            out.append(text[i])
            i += 1
    syntax = "".join(out).replace(r"\pi","pi").replace(r"\cdot","*").replace(r"\times","*").replace(":","/")
    syntax = syntax.replace("{","(").replace("}",")").replace("^","**")
    return re.sub(r"(?<=[0-9)])(?=(?:sqrt|pi|\())|(?<=\))(?=\d)|(?<=pi)(?=[0-9(])","*",syntax)


def parse_numeric_node(node, text):
    if isinstance(node,ast.Constant) and type(node.value) in (float,int):
        literal = ast.get_source_segment(text,node)
        if re.fullmatch(NUMBER,literal):
            return math.Rational(literal)
    if isinstance(node,ast.Name) and node.id=="pi":
        return math.pi
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
        value = parse_numeric_node(node.operand,text)
        return -value if isinstance(node.op,ast.USub) else value
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="sqrt" and len(node.args)==1 and not node.keywords:
        return math.sqrt(parse_numeric_node(node.args[0],text))
    if isinstance(node,ast.BinOp):
        a,b = parse_numeric_node(node.left,text),parse_numeric_node(node.right,text)
        if isinstance(node.op,ast.Add):
            return a+b
        if isinstance(node.op,ast.Sub):
            return a-b
        if isinstance(node.op,ast.Mult):
            return a*b
        if isinstance(node.op,ast.Div) and b!=0:
            return a/b
        if isinstance(node.op,ast.Pow) and b.is_Integer and abs(b)<=12 and len(str(a))<=24:
            return a**b
    raise ValueError("Unsupported numeric expression")


@lru_cache(maxsize=12000)
def number(value):
    # Inspect the AST node-by-node. Model output is never executed.
    value = re.sub(r"\s+","",value)
    if len(value)>113 or re.search(r"\d{11}",value):
        return None
    try:
        if re.fullmatch(NUMBER,value):
            return math.Rational(value.replace(",",""))
        syntax = numeric_syntax(value)
        if not re.fullmatch(r"(?:[0-9+*/.()\-]|pi|sqrt)+",syntax):
            return None
        node = ast.parse(syntax, mode="eval").body
        if sum(1 for _ in ast.walk(node))>77:
            return None
        result = parse_numeric_node(node,syntax)
        if result.is_real is True and result.is_finite is True:
            return math.simplify(result)
    except (ValueError, SyntaxError, ZeroDivisionError, RecursionError):
        pass
    return None


def scalar(value):
    value = value.strip().strip("$").replace("−","-")
    value = re.sub(r"\\(?:text|mathrm|textrm|mbox)\{([^{}]*)\}",r"\1",value)
    value = re.sub(r"\\(?:left|right|displaystyle|,|;|!| )|[\s~]+","",value)
    value = re.sub(r"^(?:[A-Za-z]|\\[a-z]+)=","",value)
    value = value.replace(r"\%", "%").replace(r"^{\circ}","°").replace(r"^\circ","°")
    unit_match = re.search(f"({UNIT})$",value,re.I)
    units = unit_match.group(1).lower().replace("^","").replace("{","").replace("}","") if unit_match else ""
    if unit_match:
        value = value[:unit_match.start()]
    parsed = number(value)
    return (parsed, units) if parsed is not None else None


def prepare_prompt(prompt, question, options):
    if (len(options)!=5 or len(set(re.findall(r"<image\d+>",question)))>1 or not REQUIRE_STEM.search(question)
        or CHOICE_DEPENDENT.search(question)):
        return None
    parsed = [scalar(choice) for choice in options]
    if any(not v for v in parsed):
        return None
    if len({v[0] for v in parsed})!=5 or len({v[1] for v in parsed})!=1:
        return None
    # Clock displays and scale ratios can share ':' syntax; avoid guessing the meaning of clock notation.
    if any(":" in x and re.search(r":(?:00|[0-5]\d)\b",x) for x in options):
        return None
    if "\nQuestion: " not in prompt or "\nChoices:\n" not in prompt:
        raise ValueError("Canonical MC prompt does not have its expected sections")
    stem = prompt.split("\nQuestion: ",1)[1].rsplit("\nChoices:\n",1)[0]
    shown = "\nChoices:\n" + "\n".join(f"({label}) {choice}" for label,choice in zip(CHOICES,options,strict=True))
    return {"values":[str(v[0]) for v in parsed],"option_units":parsed[0][1],"nearest":bool(NEAREST.search(stem)),
            "visible":"Question: " + stem + shown + INSTRUCTION,"hidden":"Question: " + stem + INSTRUCTION}


def map_answer(raw, case):
    final = final_segment(raw)
    key = answer_key(final)
    parsed = scalar(key) if key else None
    if parsed is None:
        return "", "unparsed"
    numeric, unit = parsed
    options = [number(x) for x in case["values"]]
    if None in options:
        raise ValueError("Stored options must remain readable")
    if unit and case["option_units"] and unit != case["option_units"]:
        return "", "units_differ"
    if numeric in options:
        return f"\\boxed{{{CHOICES[options.index(numeric)]}}}", "exact"
    if case["nearest"]:
        distance = [abs(numeric-option).evalf(30) for option in options]
        one,two,*_ = sorted(range(5),key=lambda i:distance[i])
        if distance[two]-distance[one] > math.Float("1e-20"):
            return f"\\boxed{{{CHOICES[one]}}}", "nearest"
    return "", "no_match"


def prepare(run):
    inputs = json.loads((run / "inputs.json").read_text())
    docs = read_test()
    if len(inputs)!=3040 or {x["id"] for x in inputs}!=set(docs):
        raise ValueError("Incomplete original test split")
    cases = {}
    for row in inputs:
        doc = docs[row["id"]]
        result = prepare_prompt(row["prompt"], doc["question"], doc["options"])
        if result is not None:
            cases[row["id"]] = result
    (run/"declared_choices.json").write_text(json.dumps(cases,indent=2,ensure_ascii=False)+"\n")
    print(f"Eligible scalar questions {len(cases)}/3040, explicitly nearest {sum(x['nearest'] for x in cases.values())}.",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    prepare(parser.parse_args().run)
