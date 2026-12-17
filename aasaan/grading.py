"""Grade a tutor answer against a known final answer.

Numerical questions are graded exactly: every number in the gold answer must
appear in the model's final answer (in any order, allowing rounding to the
digits the model wrote). Theory questions need a judge model instead.
"""
import re

from . import calc
from .answer_format import final_answer

_DIGITS = str.maketrans("०१२३४५६७८९௦௧௨௩௪௫௬௭௮௯", "01234567890123456789")
_NUMBER = re.compile(r"[-−]?\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?")


def numbers_in(text: str) -> list[tuple[float, str]]:
    """Numbers in a piece of text, with how they were written (fractions kept as values)."""
    text = (text or "").translate(_DIGITS)
    for symbol, fraction in calc.UNICODE_FRACTIONS.items():
        text = text.replace(symbol, f" {fraction} ")
    text = re.sub(r"(\d),(\d{3})(?!\d)", r"\1\2", text)
    text = re.sub(r"[a-zA-Z]+\d+", " ", text)  # drop labels like x1, a20, H2O
    found = []
    for match in _NUMBER.finditer(text):
        written = match.group(0).replace("−", "-").replace(" ", "")
        try:
            found.append((calc.evaluate(written), written))
        except calc.CalcError:
            continue
    return found


def _matches(gold: float, candidates: list[tuple[float, str]]) -> bool:
    return any(calc.close_enough(gold, value, written, approximate=True)
               or abs(gold - value) <= 0.01 * max(1.0, abs(gold))
               for value, written in candidates)


def numeric_correct(answer_text: str, gold: list[float]) -> bool:
    """True if the answer's final line contains every gold number."""
    line = final_answer(answer_text)
    if line is None:
        return False
    candidates = numbers_in(line)
    return all(_matches(g, candidates) for g in gold)


def number_signature_ok(original: str, translated: str) -> bool:
    """A translation keeps every number of the original, and adds none."""
    def values(text):
        return sorted(round(v, 6) for v, _ in numbers_in(text))
    return values(original) == values(translated)
