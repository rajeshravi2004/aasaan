"""Check the arithmetic inside a tutor answer.

Aasaan writes every calculation as «expression = result», for example
«2 × 22/7 × 7 = 44». This module evaluates each expression with a small, safe
evaluator (Python's ast with a whitelist; no eval) and says whether the stated
result is right. The app shows a tick or a warning next to each step, and the
data pipeline drops teacher answers whose arithmetic is wrong.

Class 10 conventions: trigonometric functions take degrees; ^ means power.
"""
import ast
import math
import operator
import re
from dataclasses import dataclass

CALC_TAG = re.compile(r"«([^«»]+?)»")

_SYMBOLS = {
    "×": "*", "✕": "*", "·": "*", "÷": "/", "−": "-", "–": "-", "^": "**",
    "√": "sqrt", "π": "pi", "²": "**2", "³": "**3", "，": ",",
    "½": "(1/2)", "⅓": "(1/3)", "⅔": "(2/3)", "¼": "(1/4)", "¾": "(3/4)",
}
UNICODE_FRACTIONS = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4"}
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {
    "sqrt": math.sqrt, "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
    "sin": lambda d: math.sin(math.radians(d)), "cos": lambda d: math.cos(math.radians(d)),
    "tan": lambda d: math.tan(math.radians(d)), "log": math.log10, "ln": math.log, "abs": abs,
}
_CONSTANTS = {"pi": math.pi}
MAX_POWER = 100  # keeps a hostile or broken expression from hanging the checker


class CalcError(ValueError):
    pass


def normalize(text: str) -> str:
    """Turn the way people write maths into Python syntax."""
    text = text.replace("°", "")                                    # degrees are the default
    text = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"sqrt(\1)", text)       # √200 -> sqrt(200)
    text = re.sub(r"\b(sin|cos|tan)\s+(\d+(?:\.\d+)?)", r"\1(\2)", text)  # sin 30 -> sin(30)
    for symbol, replacement in _SYMBOLS.items():
        text = text.replace(symbol, replacement)
    text = re.sub(r"(\d),(\d{3})(?!\d)", r"\1\2", text)          # 1,000 -> 1000
    text = text.replace("[", "(").replace("]", ")").replace("{", "(").replace("}", ")")
    text = re.sub(r"(\d|\))\s*(\(|sqrt|pi|sin|cos|tan)", r"\1*\2", text)  # 2(3) / 2pi -> 2*(3) / 2*pi
    text = re.sub(r"\)\s*(\d)", r")*\1", text)                     # (20 - 1)4 -> (20 - 1)*4
    text = re.sub(r"(\d)%", r"(\1/100)", text)                     # 5% -> (5/100)
    return text.strip()


def evaluate(expression: str) -> float:
    """Value of an arithmetic expression; CalcError if it is not plain arithmetic."""
    source = normalize(expression)
    if len(source) > 200:
        raise CalcError("expression too long")
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise CalcError(f"cannot read {expression!r}") from exc
    return float(_eval(tree.body))


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_POWER:
            raise CalcError("power too large")
        try:
            return _BINARY[type(node.op)](left, right)
        except ZeroDivisionError as exc:
            raise CalcError("division by zero") from exc
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _FUNCTIONS and len(node.args) == 1 and not node.keywords):
        try:
            return _FUNCTIONS[node.func.id](_eval(node.args[0]))
        except ValueError as exc:
            raise CalcError(str(exc)) from exc
    raise CalcError(f"not plain arithmetic: {ast.dump(node)[:60]}")


def _decimals(number_text: str) -> int:
    match = re.search(r"\.(\d+)", number_text)
    return len(match.group(1)) if match else 0


def close_enough(value: float, stated: float, stated_text: str, approximate: bool = False) -> bool:
    """Is `stated` a correct result for `value`?

    - Exact results always pass: 2 × 22/7 × 7 = 44.
    - Decimal results may be rounded to the digits shown: 22/7 = 3.14, √2 = 1.41 (not π = 3.2).
    - Whole-number results must be exact (7/2 = 3 is a mistake), unless the step marks
      them as approximate with ≈ (√200 ≈ 14).
    """
    if math.isclose(value, stated, rel_tol=1e-9, abs_tol=1e-9):
        return True
    places = _decimals(stated_text)
    if places == 0 and not approximate:
        return False
    rounding = 0.5 * 10 ** (-places)
    return abs(value - stated) <= rounding + 1e-9 * max(1.0, abs(value))


@dataclass
class Check:
    tag: str
    ok: bool | None   # None when the tag is not something we can evaluate
    value: float | None
    note: str = ""


_NUMBER = r"[-−]?\d+(?:[.,]\d+)*(?:\.\d+)?"
# A name before the first "=" ("Area", "d", "மொத்தம்"): words only, no digits or operators.
_LABEL = re.compile(r"[^\d+\-−*/×÷^√()\[\]{}.,'\"]+")


def check_tag(tag_text: str) -> Check:
    """Check one «expression = result». Several '=' signs are checked in a chain;
    ≈ before the result allows rounding."""
    approximate = "≈" in tag_text
    parts = [p.strip() for p in re.split(r"[=≈]", tag_text) if p.strip()]
    while len(parts) > 1 and _LABEL.fullmatch(parts[0]):
        parts = parts[1:]  # "Sum = 10 × 82 = 820": the name is not part of the arithmetic
    if len(parts) < 2:
        return Check(tag_text, None, None, "no '=' in calculation")
    # The stated result is the last part; units after the number are allowed ("= 44 cm").
    match = re.match(rf"^\s*({_NUMBER}(?:\s*/\s*\d+)?)", parts[-1])
    if not match:
        return Check(tag_text, None, None, "result is not a number")
    result_text = match.group(1)
    try:
        stated = evaluate(result_text)
        values = [evaluate(p) for p in parts[:-1]]
    except CalcError as exc:
        return Check(tag_text, None, None, str(exc))
    ok = all(close_enough(v, stated, result_text, approximate) for v in values)
    return Check(tag_text, ok, values[0], "" if ok else f"should be {values[0]:.6g}")


def check_answer(text: str) -> list[Check]:
    """Check every «...» calculation in an answer."""
    return [check_tag(m.group(1)) for m in CALC_TAG.finditer(text or "")]


def arithmetic_ok(text: str) -> bool | None:
    """True if every checkable calculation is right, False if any is wrong, None if none can be checked."""
    results = [c.ok for c in check_answer(text) if c.ok is not None]
    if not results:
        return None
    return all(results)
