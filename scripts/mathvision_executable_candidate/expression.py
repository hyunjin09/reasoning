"""Interpret a bounded calculator expression over JSON facts, without executing Python code."""

import ast
import itertools
import json
import math
import operator
import re


MAX_STEPS = 80_000
MAX_ITEMS = 20_000
MAX_VALUE = 10**15
MAX_ARTIFACT = 12_000
OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
COMPARISONS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le,
    ast.Gt: operator.gt, ast.GtE: operator.ge, ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
}
ARTIFACT = re.compile(r"<calc>\s*(.*?)\s*</calc>", re.DOTALL)


def numeric(x):
    if type(x) not in (int, float) or not math.isfinite(x) or abs(x) > MAX_VALUE:
        raise ValueError("numeric_limits")
    return x


def bounded(iterator):
    values = list(itertools.islice(iterator, MAX_ITEMS + 1))
    if len(values) > MAX_ITEMS:
        raise ValueError("sequence_limits")
    return tuple(values)


def option(index):
    if type(index) is not int or not 0 <= index < 5:
        raise ValueError("invalid_option")
    return "ABCDE"[index]


def polygon_area(points):
    if len(points) < 3:
        raise ValueError("invalid_polygon")
    cyclic = (*points[1:], points[0])
    return abs(sum(x * v - y * u for (x, y), (u, v) in zip(points, cyclic, strict=True))) / 2


FUNCTIONS = {
    "abs": abs, "sqrt": math.sqrt, "gcd": math.gcd, "lcm": math.lcm, "comb": math.comb,
    "sum": sum, "min": min, "max": max, "len": len, "round": round,
    "sorted": lambda x: tuple(sorted(x)), "range": lambda *args: bounded(iter(range(*args))),
    "distinct": lambda x: tuple(dict.fromkeys(x)), "enumerate": lambda x: bounded(enumerate(x)),
    "zip": lambda *args: bounded(zip(*args)), "unique_count": lambda x: len(set(x)),
    "combinations": lambda x, r: bounded(itertools.combinations(x, r)),
    "permutations": lambda x, r: bounded(itertools.permutations(x, r)),
    "product": lambda *args: bounded(itertools.product(*args)),
    "option": option, "polygon_area": polygon_area,
}


def validate_facts(value, level=0):
    if level > 6:
        raise ValueError("input_depth")
    if type(value) in (int, float):
        return numeric(value)
    if isinstance(value, str) and len(value) <= 40:
        return value
    if isinstance(value, list) and len(value) <= 512:
        return tuple(validate_facts(x, level + 1) for x in value)
    raise ValueError("unsupported_fact_type")


class Evaluator:
    def __init__(self):
        self.steps = 0

    def step(self):
        self.steps += 1
        if self.steps > MAX_STEPS:
            raise ValueError("operation_limits")

    def bind(self, target, value, env):
        if isinstance(target, ast.Name) and not target.id.startswith("_"):
            env[target.id] = value
        elif isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, tuple) and len(target.elts) == len(value):
            for nested, item in zip(target.elts, value, strict=True):
                self.bind(nested, item, env)
        else:
            raise ValueError("unsupported_binding")

    def generate(self, node, env, index=0):
        if index == len(node.generators):
            yield self.visit(node.elt, env)
            return
        rule = node.generators[index]
        for value in self.visit(rule.iter, env):
            self.step()
            local = dict(env)
            self.bind(rule.target, value, local)
            if all(self.visit(test, local) for test in rule.ifs):
                yield from self.generate(node, local, index + 1)

    def visit(self, node, env):
        self.step()
        if isinstance(node, ast.Constant):
            return validate_facts(node.value)
        if isinstance(node, ast.Name) and node.id in env:
            return env[node.id]
        if isinstance(node, (ast.List, ast.Tuple)):
            return tuple(self.visit(x, env) for x in node.elts)
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            a, b = numeric(self.visit(node.left, env)), numeric(self.visit(node.right, env))
            if isinstance(node.op, ast.Pow) and not -16 <= b <= 16:
                raise ValueError("exponent_limits")
            return numeric(OPERATORS[type(node.op)](a, b))
        if isinstance(node, ast.UnaryOp):
            x = self.visit(node.operand, env)
            if isinstance(node.op, ast.Not):
                return not x
            if isinstance(node.op, (ast.UAdd, ast.USub)):
                return numeric(x) if isinstance(node.op, ast.UAdd) else -numeric(x)
        if isinstance(node, ast.Compare) and all(type(x) in COMPARISONS for x in node.ops):
            left = self.visit(node.left, env)
            for op, right in zip(node.ops, node.comparators, strict=True):
                right = self.visit(right, env)
                if not COMPARISONS[type(op)](left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.BoolOp):
            checks = (self.visit(x, env) for x in node.values)
            return all(checks) if isinstance(node.op, ast.And) else any(checks)
        if isinstance(node, ast.IfExp):
            return self.visit(node.body if self.visit(node.test, env) else node.orelse, env)
        if isinstance(node, ast.Subscript):
            data = self.visit(node.value, env)
            if not isinstance(data, (tuple, str)):
                raise ValueError("unsupported_index")
            if isinstance(node.slice, ast.Slice):
                parts = [self.visit(n, env) if n is not None else None for n in (node.slice.lower, node.slice.upper, node.slice.step)]
                return data[slice(*parts)]
            return data[self.visit(node.slice, env)]
        if isinstance(node, (ast.ListComp, ast.GeneratorExp)) and len(node.generators) <= 3:
            return bounded(self.generate(node, env))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords:
            args = [self.visit(x, env) for x in node.args]
            if node.func.id == "comb" and (len(args) != 2 or not 0 <= args[0] <= 300):
                raise ValueError("combination_limits")
            if node.func.id in ("combinations", "permutations") and (len(args) != 2 or not 0 <= args[1] <= 12):
                raise ValueError("combinatoric_limits")
            if node.func.id == "round" and len(args) == 2 and not -15 <= args[1] <= 15:
                raise ValueError("round_limits")
            result = FUNCTIONS[node.func.id](*args)
            return numeric(result) if type(result) in (int, float) else result
        raise ValueError("unsupported_expression")


def execute(final, option_count):
    matches = list(ARTIFACT.finditer(final))
    if not matches:
        return final, {"status": "missing"}
    candidate = ARTIFACT.sub("", final).strip()
    if len(matches) != 1 or len(matches[0][1]) > MAX_ARTIFACT:
        return candidate, {"status": "invalid", "reason": "artifact_limits"}
    try:
        program = json.loads(matches[0][1])
        if not isinstance(program, dict) or set(program) != {"facts", "origins", "expression"}:
            raise ValueError("invalid_schema")
        data, origins, source = (program[k] for k in ("facts", "origins", "expression"))
        if not isinstance(data, dict) or not 0 < len(data) <= 32 or not isinstance(origins, dict) or set(origins) != set(data):
            raise ValueError("invalid_facts")
        if not isinstance(source, str) or not 0 < len(source) <= 1024:
            raise ValueError("expression_limits")
        for k, v in origins.items():
            if not k.isidentifier() or k.startswith("_") or k == "pi" or not isinstance(v, str) or not v.strip():
                raise ValueError("invalid_origins")
        root = ast.parse(source.strip(), mode="eval").body
        tree = list(ast.walk(root))
        if len(tree) > 256 or not any(isinstance(x, ast.Name) and x.id in data for x in tree):
            raise ValueError("expression_requires_facts")
        facts = {k: validate_facts(v) for k, v in data.items()}
        result = Evaluator().visit(root, {"pi": math.pi, **facts})
        if option_count:
            if not isinstance(result, str) or result not in tuple("ABCDE"[:option_count]):
                raise ValueError("invalid_option_result")
            answer = result
        else:
            result = numeric(result)
            answer = str(int(result)) if result == int(result) else format(result, ".12g")
        return candidate, {"status": "computed", "answer": answer, "program": program}
    except (ArithmeticError, IndexError, SyntaxError, TypeError, ValueError, RecursionError) as error:
        return candidate, {"status": "invalid", "reason": str(error)[:140]}
