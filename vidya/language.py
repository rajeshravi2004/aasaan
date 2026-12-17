"""Which language (script) a piece of text is written in.

Maths, numbers and the «...» calculations are ignored, so an answer full of
formulas still counts as Tamil when its words are Tamil. Tanglish and Hinglish
(Tamil or Hindi typed in Latin letters) count as English script; the student
then gets their answer in English script unless they ask otherwise.
"""
import re

SCRIPTS = {
    "tamil": ("஀", "௿"),
    "hindi": ("ऀ", "ॿ"),   # Devanagari
}
_IGNORED = re.compile(r"«[^»]*»|\$[^$]*\$|[0-9]")


def script_shares(text: str) -> dict[str, float]:
    """Fraction of letters in each script: tamil, hindi (Devanagari), english (Latin)."""
    counts = {"tamil": 0, "hindi": 0, "english": 0}
    for ch in _IGNORED.sub(" ", text or ""):
        if not ch.isalpha():
            continue
        for language, (low, high) in SCRIPTS.items():
            if low <= ch <= high:
                counts[language] += 1
                break
        else:
            if ch.isascii():
                counts["english"] += 1
    total = sum(counts.values())
    return {k: (v / total if total else 0.0) for k, v in counts.items()}


def detect(text: str) -> str:
    """Main language of the text. Tamil or Hindi wins once a fifth of the letters
    are in that script, because answers mix in English terms and variable names."""
    shares = script_shares(text)
    for language in ("tamil", "hindi"):
        if shares[language] >= 0.2:
            return language
    return "english"


def is_in(text: str, language: str) -> bool:
    """Is the answer written in the expected language?"""
    if language == "english":
        shares = script_shares(text)
        return shares["english"] >= 0.8
    return detect(text) == language
