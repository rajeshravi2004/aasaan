"""Evaluate a model on the real-exam test set (docs/testset.md).

Each test item is asked as a student would ask it, in English and in the board's other
language. The Tamil and Hindi versions are translations made by the teacher and kept
only when every number survives translation unchanged. Grading:
- numerical: every gold number in the final answer (grading.numeric_correct)
- mcq: the letter in the final answer matches the key
- theory: a judge model scores coverage of the book's key points (0, 1 or 2)
plus, for every answer: arithmetic in «» tags, reply language, and the format labels.
"""
import json
import re
from collections import defaultdict

from . import calc, language
from .answer_format import Request, chat_messages, final_answer, has_structure
from .curriculum import BOARDS, course_name
from .grading import number_signature_ok, numeric_correct, right_at_the_end

OTHER_LANGUAGE = {"tn": "tamil", "ncert": "hindi"}


# ------------------------------------------------------------------ questions

def question_text(item: dict, text: str | None = None) -> str:
    text = text or item["question"]
    if item["kind"] == "mcq":
        choices = item.get("choices_translated") or item["choices"]
        text += "\n" + "\n".join(f"({letter}) {choice}" for letter, choice in zip("abcd", choices))
    return text


def request_for(item: dict, lang: str, question: str | None = None) -> Request:
    return Request(question_text(item, question), mode="explain", language=lang, board=item["board"],
                   standard=item["standard"])


def student_messages(item: dict, lang: str, question: str | None = None) -> list[dict]:
    return chat_messages(request_for(item, lang, question))


# ------------------------------------------------------------------ translation

TRANSLATE_PROMPT = """Translate this {course} exam question into {language_name}, the way a {board}
textbook in {language_name} would write it. Use the standard school terms. Keep every number,
unit symbol and formula exactly as written. Do not solve it.
Return only JSON: {{"question": "...", "choices": [...]}} ("choices" only if the question has them).

Question: {question}{choices}"""


def translate_messages(item: dict, lang: str) -> list[dict]:
    choices = ("\nChoices: " + json.dumps(item["choices"], ensure_ascii=False)) if item["kind"] == "mcq" else ""
    content = TRANSLATE_PROMPT.format(course=course_name(item["standard"], item["subject"]),
                                      language_name=lang.capitalize(),
                                      board=BOARDS[item["board"]].name, question=item["question"], choices=choices)
    return [{"role": "user", "content": content}]


def parse_translation(item: dict, lang: str, text: str) -> dict | None:
    """The translated item, or None if it is unusable (bad JSON, wrong script, numbers changed)."""
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1])
    except (json.JSONDecodeError, ValueError):
        return None
    question = str(data.get("question", "")).strip()
    if not question or not language.is_in(question, lang) or not number_signature_ok(item["question"], question):
        return None
    translated = dict(item, id=f"{item['id']}-{lang[:2]}", question=question, language=lang,
                      source_id=item["id"])
    if item["kind"] == "mcq":
        choices = data.get("choices")
        if not isinstance(choices, list) or len(choices) != len(item["choices"]):
            return None
        translated["choices_translated"] = [str(c) for c in choices]
    return translated


# ------------------------------------------------------------------ grading

def mcq_letter(text: str) -> str | None:
    line = final_answer(text) or ""
    match = re.search(r"\(([a-dA-D])\)|\b([a-dA-D])\)|^\s*([a-dA-D])\b", line)
    if match:
        return next(g for g in match.groups() if g).lower()
    return None


JUDGE_PROMPT = """You grade a Class {standard} student's answer against the textbook's key points.
Question: {question}
Key points: {answer}
Student's answer:
{reply}

Score 2 if it covers the key points correctly, 1 if partly or with a minor error, 0 if wrong or missing.
The answer may be in Tamil, Hindi or English; judge the content only.
Return only JSON: {{"score": 0, "reason": "..."}}"""


def judge_messages(item: dict, reply: str) -> list[dict]:
    content = JUDGE_PROMPT.format(standard=item["standard"], question=item["question"], answer=item["answer"],
                                  reply=reply[:4000])
    return [{"role": "user", "content": content}]


def parse_judge(text: str) -> int | None:
    match = re.search(r'"score"\s*:\s*([012])', text or "")
    return int(match.group(1)) if match else None


def grade(item: dict, lang: str, reply: str) -> dict:
    """Everything gradable without a judge."""
    row = dict(id=item["id"], source_id=item.get("source_id", item["id"]), board=item["board"],
               standard=item["standard"], subject=item["subject"], unit=item["unit"], kind=item["kind"], language=lang,
               in_language=language.is_in(reply, lang), structured=has_structure(reply, lang, "explain"),
               arithmetic_ok=calc.arithmetic_ok(reply), has_answer=final_answer(reply) is not None,
               length=len(reply))
    if item["kind"] == "numerical":
        row["correct"] = numeric_correct(reply, item["gold"], ignore_sign=item.get("sign_free", False))
        row["right_at_end"] = right_at_the_end(reply, item["gold"], ignore_sign=item.get("sign_free", False))
    elif item["kind"] == "mcq":
        row["correct"] = mcq_letter(reply) == item["answer"]
    else:
        row["correct"] = None  # filled in by the judge: score 2 counts as correct
    return row


def summarize(rows: list[dict]) -> dict:
    """Accuracy by language x kind and by course, and the quality rates, for one model."""
    def rate(items, key):
        values = [r[key] for r in items if r.get(key) is not None]
        return round(sum(map(bool, values)) / len(values), 3) if values else None

    groups = defaultdict(list)
    for r in rows:
        groups[(r["language"], r["kind"])].append(r)
        groups[(r["language"], "all")].append(r)
        groups[("all", r["kind"])].append(r)
        groups[("all", "all")].append(r)
    table = {f"{lang}/{kind}": dict(n=len(items), correct=rate(items, "correct"),
                                    judge_mean=_mean([r.get("judge") for r in items]))
             for (lang, kind), items in sorted(groups.items())}
    by_course = defaultdict(list)
    for r in rows:
        by_course[f"class {r['standard']} {r['subject']}"].append(r)
    courses = {name: dict(n=len(items), correct=rate(items, "correct")) for name, items in sorted(by_course.items())}
    return dict(accuracy=table, by_course=courses, in_language=rate(rows, "in_language"),
                structured=rate(rows, "structured"),
                right_at_end=rate(rows, "right_at_end"),  # numerical, format ignored: fair to untrained models
                arithmetic_ok=rate(rows, "arithmetic_ok"), has_answer=rate(rows, "has_answer"))


def _mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 2) if values else None


# ------------------------------------------------------------------ running

def eval_items(testset: list[dict], translations: list[dict]) -> list[dict]:
    """Every English test item plus every kept translation, each with its language."""
    return [dict(item, language="english") for item in testset] + translations


def translate_all(server, testset: list[dict]) -> tuple[list[dict], int]:
    """Translations of each item into its board's other language; returns (kept, dropped)."""
    langs = [OTHER_LANGUAGE[item["board"]] for item in testset]
    replies = server.chat_many([translate_messages(i, l) for i, l in zip(testset, langs)],
                               max_tokens=800, temperature=0.2)
    kept = [t for t in (parse_translation(i, l, r.text) for i, l, r in zip(testset, langs, replies)) if t]
    return kept, len(testset) - len(kept)


def answer_all(server, items: list[dict], model: str, max_tokens: int = 1500) -> list[dict]:
    replies = server.chat_many([student_messages(item, item["language"]) for item in items],
                               max_tokens=max_tokens, temperature=0.0)
    rows = []
    for item, reply in zip(items, replies):
        row = grade(item, item["language"], reply.text)
        row.update(model=model, reply=reply.text, error=reply.error)
        rows.append(row)
    return rows


def judge_all(server, rows: list[dict], items: list[dict]) -> None:
    """Score theory answers in place (judge 0-2; correct = full marks)."""
    by_id = {item["id"]: item for item in items}
    todo = [r for r in rows if r["kind"] == "theory" and r.get("judge") is None]
    replies = server.chat_many([judge_messages(by_id[r["id"]], r["reply"]) for r in todo],
                               max_tokens=200, temperature=0.0)
    for row, reply in zip(todo, replies):
        row["judge"] = parse_judge(reply.text)
        row["correct"] = None if row["judge"] is None else row["judge"] == 2
