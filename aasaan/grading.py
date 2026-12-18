"""Grade a tutor answer against a known final answer.

Numerical questions are graded exactly: every number in the gold answer must
appear in the model's final answer (in any order, allowing rounding to the
digits the model wrote). Theory questions need a judge model instead.
"""
import math
import re

from . import calc
from .answer_format import final_answer

_DIGITS = str.maketrans("०१२३४५६७८९௦௧௨௩௪௫௬௭௮௯", "01234567890123456789")
_NUMBER = re.compile(r"[-−]?\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?")
_SPACED_MINUS = re.compile(r"[-−]\s+(\d+(?:\.\d+)?)(?![\d.]|\s*/)")
# Exact answers with π or a root: 3π/4, 2√3, √3/2, 1/√2, −π/3, 5√(2)/2
_ROOT = r"√\(?\d+(?:\.\d+)?\)?"
_NUM = r"\d+(?:\.\d+)?"
_EXACT = re.compile(rf"[-−]?(?:(?:{_NUM})?\s*(?:π|{_ROOT})|{_NUM}\s*/\s*{_ROOT})(?:\s*/\s*(?:{_NUM}|{_ROOT}))?")


_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
_EXPONENT = r"\(?\s*([-−⁻]?\s*[0-9⁰¹²³⁴⁵⁶⁷⁸⁹]+)\s*\)?"
# 2 × 10⁸, 1.6 x 10^-19, 3*10**5 ... and a bare power of ten: 10⁻², 10^-2
_SCIENTIFIC = re.compile(
    rf"([-−]?\d+(?:\.\d+)?)\s*[×xX*]\s*10\s*(?:\^|\*\*)?\s*{_EXPONENT}"
    rf"|(?<![\d.])10\s*(?:\^|\*\*)\s*{_EXPONENT}|(?<![\d.])10([⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)")


def _scientific(text: str) -> tuple[str, list[tuple[float, str]]]:
    """Numbers written with powers of ten, and the text with them blanked out."""
    found = []

    def take(match):
        mantissa = match.group(1) or "1"
        exponent = next(g for g in match.groups()[1:] if g)
        exponent = exponent.translate(_SUPERSCRIPTS).replace("−", "-").replace(" ", "")
        mantissa = mantissa.replace("−", "-")
        try:
            found.append((float(mantissa) * 10 ** int(exponent), f"{mantissa}e{int(exponent)}"))
        except (ValueError, OverflowError):
            return match.group(0)
        return " "

    return _SCIENTIFIC.sub(take, text), found


def numbers_in(text: str) -> list[tuple[float, str]]:
    """Numbers in a piece of text, with how they were written (fractions kept as values,
    powers of ten written as "1.6e-19")."""
    text = (text or "").translate(_DIGITS)
    text, found = _scientific(text)
    for symbol, fraction in calc.UNICODE_FRACTIONS.items():
        text = text.replace(symbol, f" {fraction} ")
    text = re.sub(r"(\d),(\d{3})(?!\d)", r"\1\2", text)
    text = re.sub(r"[a-zA-Z]+\d+", " ", text)  # drop labels like x1, a20, H2O
    for match in _NUMBER.finditer(text):
        written = match.group(0).replace("−", "-").replace(" ", "")
        try:
            found.append((calc.evaluate(written), written))
        except calc.CalcError:
            continue
    return found


def _significant_figures(written: str) -> int:
    if "/" in written or written == "exact":
        return 0  # a fraction is exact: only the value test applies
    digits = written.split("e")[0].lstrip("-").replace(".", "").lstrip("0")
    return len(digits)


def _half_unit(written: str) -> float:
    """Half a unit in the last digit shown: the rounding the writer may have done."""
    mantissa, _, exponent = written.partition("e")
    return 0.5 * 10 ** (-calc._decimals(mantissa)) * 10 ** int(exponent or 0)


def _matches(gold: float, candidates: list[tuple[float, str]], ignore_sign: bool = False) -> bool:
    """Within 1%, or the gold value rounded to the digits shown (at least 2 significant)."""
    for value, written in candidates:
        if ignore_sign:
            gold, value = abs(gold), abs(value)
        if math.isclose(gold, value, rel_tol=0.01):
            return True
        if _significant_figures(written) >= 2 and abs(gold - value) <= _half_unit(written) * (1 + 1e-9):
            return True
    return False


def numeric_correct(answer_text: str, gold: list[float], ignore_sign: bool = False) -> bool:
    """True if the answer's final line contains every gold number.
    `ignore_sign` is for answers whose sign is a convention, such as optical distances
    ("30 cm in front of the mirror" and "v = −30 cm" are the same answer)."""
    line = final_answer(answer_text)
    if line is None:
        return False
    candidates = numbers_in(line)
    # A spaced minus is also a sign: "2 − 7i" has imaginary part −7, "x = 3 − 2" still has 2 and 3.
    for match in _SPACED_MINUS.finditer(line.translate(_DIGITS)):
        candidates.append((-float(match.group(1)), "-" + match.group(1)))
    for match in _EXACT.finditer(line):
        try:
            candidates.append((calc.evaluate(match.group(0).replace("−", "-")), "exact"))
        except calc.CalcError:
            continue
    return all(_matches(g, candidates, ignore_sign) for g in gold)


_LATEX_FRACTION = re.compile(r"\\[dt]?frac\{([^{}]+)\}\{([^{}]+)\}")
_LATEX_ROOT = re.compile(r"\\sqrt\{([^{}]+)\}")


def right_at_the_end(answer_text: str, gold: list[float], ignore_sign: bool = False) -> bool:
    """True if the gold numbers stand in the closing lines, with or without an "Answer:" line.

    Fair to models that were never taught our format, so untrained and trained models can be
    compared on what they know. More forgiving than numeric_correct: never use it to accept
    training data."""
    text = _LATEX_FRACTION.sub(r"\1/\2", answer_text or "")
    text = _LATEX_ROOT.sub(r"√\1", text).replace("$", " ").replace("*", "")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return numeric_correct("**Answer:** " + " ; ".join(lines[-6:]), gold, ignore_sign)


def number_signature_ok(original: str, translated: str) -> bool:
    """A translation keeps every number of the original, and adds none."""
    def values(text):
        return sorted(round(v, 6) for v, _ in numbers_in(text))
    return values(original) == values(translated)
