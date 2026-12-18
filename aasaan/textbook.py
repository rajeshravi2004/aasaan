"""Search the English-medium textbooks, so answers can quote the student's own book.

    python -m aasaan.textbook build      # once: index the PDFs in data/raw/textbooks
    python -m aasaan.textbook search tn 10 maths "sum of an arithmetic progression"

The Tamil- and Hindi-medium PDFs use legacy font encodings whose text cannot be
extracted cleanly, so search runs over the English editions. They have the same
units and sections. The tutor still answers in the student's language. The index is
built on the user's machine from their own copies of the books and is never
distributed.

Search is BM25 over passages of about 120 words. Each passage keeps its board,
class, subject, unit and page.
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

@dataclass(frozen=True)
class Volume:
    """One volume of a Tamil Nadu Higher Secondary book. Unit pages come from its contents page:
    `starts` maps each unit to the printed page it starts on, `end` is the printed page where the
    units end (answers, appendix or practicals follow), and `offset` is PDF page minus printed page."""
    pdf: str
    offset: int
    starts: dict
    end: int


# (board, class, subject) -> the English-medium source. It is one of:
# - a TN Class 10 PDF, whose page footers name the unit;
# - a tuple of TN Volumes;
# - a tuple of NCERT folders of chapter PDFs (part 1, part 2), numbered on from each other.
# A course without a source here is answered without textbook passages.
SOURCES = {
    ("tn", 10, "maths"): "tn-10th-maths-english-medium-2025.pdf",
    ("tn", 10, "science"): "tn-10th-science-english-medium-2024.pdf",
    ("tn", 11, "maths"): (
        Volume("tn-11th-maths-english-medium-volume-1-2025.pdf", 8, {1: 1, 2: 52, 3: 87, 4: 155, 5: 202, 6: 237}, 290),
        Volume("tn-11th-maths-english-medium-volume-2-2025.pdf", 4, {7: 1, 8: 47, 9: 86, 10: 135, 11: 182, 12: 232}, 271)),
    ("tn", 11, "physics"): (
        Volume("tn-11th-physics-english-medium-volume-1-2024.pdf", 8, {1: 1, 2: 41, 3: 105, 4: 167, 5: 208}, 266),
        Volume("tn-11th-physics-english-medium-volume-2-2024.pdf", 8, {6: 1, 7: 49, 8: 95, 9: 164, 10: 188, 11: 224}, 281)),
    ("tn", 11, "chemistry"): (
        Volume("tn-11th-chemistry-english-medium-volume-1-2024.pdf", 10,
               {1: 1, 2: 38, 3: 68, 4: 100, 5: 125, 6: 158, 7: 186}, 229),
        Volume("tn-11th-chemistry-english-medium-volume-2-2024.pdf", 4,
               {8: 1, 9: 30, 10: 67, 11: 110, 12: 161, 13: 178, 14: 225, 15: 259}, 281)),
    ("tn", 12, "maths"): (
        Volume("tn-12th-maths-english-medium-volume-1-2025.pdf", 8, {1: 1, 2: 52, 3: 97, 4: 129, 5: 172, 6: 221}, 282),
        Volume("tn-12th-maths-english-medium-volume-2-2025.pdf", 4, {7: 1, 8: 58, 9: 90, 10: 144, 11: 179, 12: 224}, 254)),
    ("tn", 12, "physics"): (
        Volume("tn-12th-physics-english-medium-volume-1-2024.pdf", 8, {1: 1, 2: 80, 3: 125, 4: 195, 5: 266}, 286),
        Volume("tn-12th-physics-english-medium-volume-2-2024.pdf", 10, {6: 1, 7: 53, 8: 108, 9: 141, 10: 195, 11: 253}, 285)),
    ("tn", 12, "chemistry"): (
        Volume("tn-12th-chemistry-english-medium-volume-1-2024.pdf", 10,
               {1: 1, 2: 26, 3: 56, 4: 100, 5: 130, 6: 176, 7: 204}, 234),
        Volume("tn-12th-chemistry-english-medium-volume-2-2024.pdf", 4,
               {8: 1, 9: 33, 10: 69, 11: 104, 12: 145, 13: 196, 14: 237, 15: 272}, 297)),
    ("ncert", 10, "maths"): ("ncert-jemh1dd",),
    ("ncert", 10, "science"): ("ncert-jesc1dd",),
    ("ncert", 11, "maths"): ("ncert-kemh1dd",),
    ("ncert", 11, "physics"): ("ncert-keph1dd", "ncert-keph2dd"),
    ("ncert", 11, "chemistry"): ("ncert-kech1dd", "ncert-kech2dd"),
    ("ncert", 12, "maths"): ("ncert-lemh1dd", "ncert-lemh2dd"),
    ("ncert", 12, "physics"): ("ncert-leph1dd", "ncert-leph2dd"),
    ("ncert", 12, "chemistry"): ("ncert-lech1dd", "ncert-lech2dd"),
}
PASSAGE_WORDS = 120
STOPWORDS = set("""a an the of to in on for and or is are was were be been by with as at from that this
these those it its into than then which what when where how why who whom find show prove given let
if each also can will we our you your their there here not no""".split())

# A side-box heading the PDF repeats: "Intext Questions Intext Questions Intext Questions"
_REPEATED = re.compile(r"\b((?:[A-Za-z]+ ){1,3}?)\1{2,}")
_FOOTER_UNIT = re.compile(r"(?:Chapter|Unit)[ _-]*0*(\d{1,2})(?!\d)", re.I)
_NOISE = re.compile(r"^(.*\.indd.*|\d{1,2}[/-]\d{1,2}[/-]\d{4}.*|1[0-2]th (?:Standard|Std) \w+|XI+[-_ ]\w+|\d{1,3}|Reprint \d{4}-\d{2})$")


@dataclass
class Passage:
    board: str
    standard: int
    subject: str
    unit: int
    page: int
    text: str


def clean(page_text: str) -> str:
    lines = [line.strip() for line in page_text.splitlines()]
    lines = [line for line in lines if line and not _NOISE.match(line)]
    text = " ".join(lines)
    text = re.sub(r"[\t ]+", " ", text)
    text = _REPEATED.sub(r"\1", text + " ").strip()
    return text.replace("¾ ", "• ").replace(" z ", " • ")


def _passages(text: str, **where) -> list[Passage]:
    words, out = text.split(), []
    for start in range(0, len(words), PASSAGE_WORDS):
        chunk = words[start:start + PASSAGE_WORDS]
        if len(chunk) >= 25:
            out.append(Passage(text=" ".join(chunk), **where))
    return out


def pages(board: str, standard: int, subject: str):
    """(unit, page number, text) for every page of a book's units. The page number is the PDF
    page in the volume or chapter file it comes from."""
    import pymupdf  # only needed to build the index

    pymupdf.TOOLS.mupdf_display_errors(False)
    source = SOURCES[(board, standard, subject)]
    if isinstance(source, str):  # TN Class 10: the footer names the unit
        for number, page in enumerate(pymupdf.open(TEXTBOOKS / source), 1):
            text = page.get_text()
            match = _FOOTER_UNIT.search(text[-300:])
            if match:
                yield int(match.group(1)), number, text
        return
    if isinstance(source[0], Volume):
        for volume in source:
            document = pymupdf.open(TEXTBOOKS / volume.pdf)
            bounds = sorted(volume.starts.items()) + [(None, volume.end)]
            for (unit, start), (_, stop) in zip(bounds, bounds[1:]):
                for number in range(start + volume.offset, stop + volume.offset):
                    yield unit, number, document[number - 1].get_text()
        return
    chapter = 0  # NCERT: one PDF per chapter (jemh105.pdf is chapter 5); part 2 numbers on from part 1
    for folder in source:
        for pdf in sorted((TEXTBOOKS / folder).glob("*.pdf")):
            if re.search(r"[12]\d\d\.pdf$", pdf.name):
                chapter += 1
                for number, page in enumerate(pymupdf.open(pdf), 1):
                    yield chapter, number, page.get_text()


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

    def search(self, query: str, board: str, standard: int, subject: str, unit: int | None = None,
               k: int = 2) -> list[tuple[float, Passage]]:
        # Numbers in a question are its data, not its topic: "radius 14 cm" must not match "questions 12, 13, 14".
        terms = {t for t in tokens(query) if not t.isdigit()}
        scored = []
        for i, passage in enumerate(self.passages):
            if (passage.board, passage.standard, passage.subject) != (board, standard, subject) or (
                    unit and passage.unit != unit):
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
    for board, standard, subject in SOURCES:
        before = len(passages)
        for unit, number, text in pages(board, standard, subject):
            passages += _passages(clean(text), board=board, standard=standard, subject=subject, unit=unit, page=number)
        print(f"{board} class {standard} {subject}: {len(passages) - before} passages", flush=True)
    return Index(passages)


def main():
    if sys.argv[1:2] == ["build"]:
        build().save()
        print("saved", INDEX)
    elif sys.argv[1:2] == ["search"] and len(sys.argv) >= 6:
        board, standard, subject, query = sys.argv[2], int(sys.argv[3]), sys.argv[4], " ".join(sys.argv[5:])
        for score, p in Index.load().search(query, board, standard, subject, k=3):
            print(f"[{score:.1f}] unit {p.unit}, page {p.page}: {p.text[:300]}\n")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
