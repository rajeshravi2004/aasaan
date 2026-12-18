"""Turn the teacher's accepted examples into training files.

    python -m aasaan.dataset data/incoming/generated-1 data/incoming/generated-2 --out data/processed

Steps:
1. Load every examples.jsonl and rebuild each example as the student model's chat:
   Aasaan's own short system prompt, the request, the teacher's answer.
2. Drop near-duplicate questions (same language and topic, overlapping wording).
3. Drop anything that leaks a real-exam test question (data/private/testset): the
   same wording, or the same set of numbers in the same unit.
4. Split by question, so the explain, exam and check versions of one question all
   land in the same split. The split is a hash of the question id, so adding data
   later never moves an existing example to another split.
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .answer_format import chat_messages
from .generation import Question, Task
from .grading import numbers_in

SPLITS = (("val", 0.04), ("test", 0.04))  # the rest is train
NEAR_DUPLICATE = 0.8  # word 3-gram overlap (Jaccard) above which two questions count as one
MIN_SHARED_NUMBERS = 3  # a generated question sharing this many of a test question's numbers,
SHARED_SHARE = 0.75     # and at least this share of them, is treated as a copy of it


# ------------------------------------------------------------------ loading

def load_examples(dirs: list[str]) -> list[dict]:
    rows, seen = [], set()
    for directory in dirs:
        path = Path(directory) / "examples.jsonl"
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["id"] not in seen:  # a resumed run can repeat a shard's output
                seen.add(row["id"])
                rows.append(row)
    return rows


def to_task(row: dict) -> Task:
    question = Question(**row["question"])
    return Task(question, row["mode"], marks=row.get("marks"), plain_prompt=row.get("plain_prompt", False),
                with_textbook=bool(row.get("textbook")), textbook=row.get("textbook", ""),
                student_answer=row.get("student_answer", ""), student_correct=row.get("student_correct"))


def training_record(row: dict) -> dict:
    task = to_task(row)
    q = task.question
    return dict(messages=chat_messages(task.request(), row["answer"]),
                meta=dict(id=row["id"], question_id=q.id, board=q.board, standard=q.standard, subject=q.subject, unit=q.unit,
                          topic=q.topic, language=q.language, mode=row["mode"], kind=q.kind,
                          plain_prompt=task.plain_prompt, textbook=bool(task.textbook), teacher=row.get("teacher")))


# ------------------------------------------------------------------ duplicates and leaks

def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def shingles(text: str, n: int = 3) -> set:
    words = _words(text)
    return {" ".join(words[i:i + n]) for i in range(max(1, len(words) - n + 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def number_signature(text: str) -> frozenset:
    return frozenset(round(value, 4) for value, _ in numbers_in(text))


def distinctive(numbers: frozenset) -> bool:
    """Enough numbers, and enough unusual ones, that sharing them all is no coincidence."""
    unusual = [n for n in numbers if abs(n) > 12 or n != int(n)]
    return len(numbers) >= MIN_SHARED_NUMBERS and len(unusual) >= 2


def near_duplicates(questions: list[Question]) -> set[str]:
    """Ids of questions that repeat an earlier one (compared within language and topic)."""
    groups = defaultdict(list)
    for q in questions:
        groups[(q.language, q.board, q.standard, q.subject, q.unit, q.topic)].append(q)
    dropped = set()
    for group in groups.values():
        kept = []
        for q in group:
            grams = shingles(q.text)
            if any(jaccard(grams, other) >= NEAR_DUPLICATE for other in kept):
                dropped.add(q.id)
            else:
                kept.append(grams)
    return dropped


def load_testset(directory: str) -> list[dict]:
    items = []
    for path in sorted(Path(directory).glob("*.jsonl")):
        items += [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return items


def leaks(questions: list[Question], testset: list[dict]) -> dict[str, str]:
    """Generated question id -> the test item it copies.

    Wording is compared for English questions. For every language, a question from the
    same unit that shares most of a test question's numbers, several of them unusual,
    is treated as a translation or paraphrase of it.
    """
    by_unit = defaultdict(list)
    for item in testset:
        by_unit[(item["board"], item["standard"], item["subject"], item["unit"])].append(
            (item["id"], shingles(item["question"]), number_signature(item["question"])))
    found = {}
    for q in questions:
        grams, numbers = shingles(q.text), number_signature(q.text)
        for test_id, test_grams, test_numbers in by_unit[(q.board, q.standard, q.subject, q.unit)]:
            same_words = q.language == "english" and jaccard(grams, test_grams) >= 0.5
            shared = test_numbers & numbers
            same_numbers = distinctive(shared) and len(shared) >= SHARED_SHARE * len(test_numbers)
            if same_words or same_numbers:
                found[q.id] = test_id
                break
    return found


# ------------------------------------------------------------------ split

def split_of(question_id: str) -> str:
    position = int(hashlib.sha1(question_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    start = 0.0
    for name, share in SPLITS:
        if position < start + share:
            return name
        start += share
    return "train"


def build(dirs: list[str], out_dir: str, testset_dir: str = "data/private/testset") -> dict:
    rows = load_examples(dirs)
    questions = {}
    for row in rows:
        q = Question(**row["question"])
        questions.setdefault(q.id, q)
    duplicate_ids = near_duplicates(list(questions.values()))
    testset = load_testset(testset_dir) if Path(testset_dir).exists() else []
    leaked = leaks(list(questions.values()), testset)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = {name: (out / f"{name}.jsonl").open("w", encoding="utf-8") for name in ("train", "val", "test")}
    counts, dropped = Counter(), Counter()
    try:
        for row in rows:
            qid = row["question"]["id"]
            if qid in duplicate_ids:
                dropped["near duplicate"] += 1
                continue
            if qid in leaked:
                dropped["matches a test question"] += 1
                continue
            record = training_record(row)
            split = split_of(qid)
            files[split].write(json.dumps(record, ensure_ascii=False) + "\n")
            meta = record["meta"]
            counts[(split, meta["language"], f'{meta["standard"]}-{meta["subject"]}', meta["mode"])] += 1
    finally:
        for f in files.values():
            f.close()

    stats = dict(
        examples=len(rows), questions=len(questions), dropped=dict(dropped),
        leaked_test_items=sorted(set(leaked.values())), testset_items=len(testset),
        splits={s: sum(v for k, v in counts.items() if k[0] == s) for s in ("train", "val", "test")},
        by_split_language_subject_mode={"/".join(map(str, k)): v for k, v in sorted(counts.items())})
    (out / "stats.json").write_text(json.dumps(stats, indent=1, ensure_ascii=False), encoding="utf-8")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("dirs", nargs="+", help="generation output folders (each has examples.jsonl)")
    parser.add_argument("--out", default="data/processed")
    parser.add_argument("--testset", default="data/private/testset")
    args = parser.parse_args()
    stats = build(args.dirs, args.out, args.testset)
    print(json.dumps({k: v for k, v in stats.items() if k != "by_split_language_subject_mode"},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
