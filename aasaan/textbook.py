"""Search the English-medium textbooks, so answers can quote the student's own book.

    python -m aasaan.textbook build      # once: index the PDFs in data/raw/textbooks
    python -m aasaan.textbook search tn maths "sum of an arithmetic progression"

The Tamil- and Hindi-medium PDFs use legacy font encodings whose text cannot be
extracted cleanly, so search runs over the English editions. They have the same
units and sections. The tutor still answers in the student's language. The index is
built on the user's machine from their own copies of the books and is never
distributed.

Search is BM25 over passages of about 120 words. Each passage keeps its board,
subject, unit and page.
"""
import json
import math
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

TEXTBOOKS = Path("data/raw/textbooks")
INDEX = Path("data/cache/textbook-index.json")

# (board, subject) -> the English-medium source: one PDF, or a folder of chapter PDFs
SOURCES = {
    ("tn", "maths"): "tn-10th-maths-english-medium-2025.pdf",
    ("tn", "science"): "tn-10th-science-english-medium-2024.pdf",
    ("ncert", "maths"): "ncert-jemh1dd",
    ("ncert", "science"): "ncert-jesc1dd",
}
PASSAGE_WORDS = 120
STOPWORDS = set("""a an the of to in on for and or is are was were be been by with as at from that this
these those it its into than then which what when where how why who whom find show prove given let
if each also can will we our you your their there here not no""".split())

_FOOTER_UNIT = re.compile(r"(?:Chapter|Unit)[ _-]*0*(\d{1,2})(?!\d)", re.I)
_NOISE = re.compile(r"^(.*\.indd.*|\d{1,2}/\d{1,2}/\d{4}.*|10th Standard \w+|\d{1,3}|Reprint \d{4}-\d{2})$")


@dataclass
class Passage:
    board: str
    subject: str
    unit: int
    page: int
    text: str


def clean(page_text: str) -> str:
    lines = [line.strip() for line in page_text.splitlines()]
    lines = [line for line in lines if line and not _NOISE.match(line)]
    text = " ".join(lines)
    text = re.sub(r"[\t ]+", " ", text)
    return text.replace("¾ ", "• ").replace(" z ", " • ")


def _passages(text: str, **where) -> list[Passage]:
    words, out = text.split(), []
    for start in range(0, len(words), PASSAGE_WORDS):
        chunk = words[start:start + PASSAGE_WORDS]
        if len(chunk) >= 25:
            out.append(Passage(text=" ".join(chunk), **where))
    return out


def pages(board: str, subject: str):
    """(unit, page number, text) for every page of a book's units."""
    import pymupdf  # only needed to build the index

    pymupdf.TOOLS.mupdf_display_errors(False)
    source = TEXTBOOKS / SOURCES[(board, subject)]
    if source.is_dir():  # NCERT: one PDF per chapter, e.g. jemh105.pdf is chapter 5
        for pdf in sorted(source.glob("*.pdf")):
            match = re.search(r"1(\d\d)\.pdf$", pdf.name)
            if match:
                for number, page in enumerate(pymupdf.open(pdf), 1):
                    yield int(match.group(1)), number, page.get_text()
        return
    for number, page in enumerate(pymupdf.open(source), 1):  # TN: the footer names the unit
        text = page.get_text()
        match = _FOOTER_UNIT.search(text[-300:])
        if match:
            yield int(match.group(1)), number, text


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [_stem(w) for w in words if w not in STOPWORDS and len(w) > 1]


def _stem(word: str) -> str:
    for suffix in ("ations", "ation", "ings", "ing", "ies", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def _scattered(text: str) -> bool:
    words = text.split()
    return sum(len(w) == 1 for w in words) > 0.3 * max(1, len(words))


class Index:
    """BM25 over passages."""
    def __init__(self, passages: list[Passage], k1: float = 1.5, b: float = 0.75):
        self.passages, self.k1, self.b = passages, k1, b
        self.docs = [Counter(tokens(p.text)) for p in passages]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.average = sum(self.lengths) / max(1, len(self.lengths))
        # Formulas come out of the PDFs as scattered single characters; prefer readable prose.
        self.quality = [0.6 if _scattered(p.text) else 1.0 for p in passages]
        frequency = Counter(term for d in self.docs for term in d)
        n = len(passages)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in frequency.items()}

    def search(self, query: str, board: str, subject: str, unit: int | None = None,
               k: int = 2) -> list[tuple[float, Passage]]:
        # Numbers in a question are its data, not its topic: "radius 14 cm" must not match "questions 12, 13, 14".
        terms = {t for t in tokens(query) if not t.isdigit()}
        scored = []
        for i, passage in enumerate(self.passages):
            if (passage.board, passage.subject) != (board, subject) or (unit and passage.unit != unit):
                continue
            doc, score = self.docs[i], 0.0
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
            for t in terms & doc.keys():
                score += self.idf[t] * doc[t] * (self.k1 + 1) / (doc[t] + norm)
            if score > 0:
                scored.append((score * self.quality[i], passage))
        scored.sort(key=lambda pair: -pair[0])
        return scored[:k]

    def save(self, path: Path = INDEX) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([asdict(p) for p in self.passages], ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path = INDEX) -> "Index":
        return cls([Passage(**p) for p in json.loads(path.read_text(encoding="utf-8"))])


def build() -> Index:
    passages = []
    for board, subject in SOURCES:
        before = len(passages)
        for unit, number, text in pages(board, subject):
            passages += _passages(clean(text), board=board, subject=subject, unit=unit, page=number)
        print(f"{board} {subject}: {len(passages) - before} passages", flush=True)
    return Index(passages)


def main():
    if sys.argv[1:2] == ["build"]:
        build().save()
        print("saved", INDEX)
    elif sys.argv[1:2] == ["search"] and len(sys.argv) >= 5:
        board, subject, query = sys.argv[2], sys.argv[3], " ".join(sys.argv[4:])
        for score, p in Index.load().search(query, board, subject, k=3):
            print(f"[{score:.1f}] unit {p.unit}, page {p.page}: {p.text[:300]}\n")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
