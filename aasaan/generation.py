"""Teacher-written training data: questions, answers, checks.

Stages, each a batch of chat requests to the teacher model:
  A. questions   For every (board, class, subject, unit, topic, language): K original exam-style
                 questions as JSON, each with its short final answer.
  B. answers     An answer for each question in explain, exam or check mode, in the
                 board's style. A numerical answer is kept only if its final answer
                 matches the one written with the question (two independent workings
                 agree) and every «» calculation is right; otherwise one retry.
  C. student     For check mode: a student's working with one realistic mistake (or,
                 sometimes, fully correct working), which the teacher then marks.
  D. textbook    For some explain items: a short English textbook-style passage, so the
                 student model learns to use the passage the app retrieves.
Every accepted example keeps its metadata; splitting and final filtering happen later
in dataset.py, so data decisions can be changed without asking the teacher again.
"""
import hashlib
import json
import random
from dataclasses import asdict, dataclass, field

from . import calc, language
from .answer_format import Request, has_structure, verdict
from .curriculum import BOARDS, COURSES, course_name, courses, topics
from .grading import numbers_in, numeric_correct
from .teacher_prompts import LANGUAGE_RULES, teacher_system_prompt

# ------------------------------------------------------------------ plan

# Questions to write per (class, subject, language), spread evenly over that course's topics.
# Class 10 Tamil and Hindi get more than English: they are what small models handle worst and
# what these students need most. Class 11 and 12 get equal shares: many of those students
# study in English medium. English is split across both boards.
TARGET_QUESTIONS = {
    (10, "maths", "tamil"): 1000, (10, "maths", "hindi"): 1000, (10, "maths", "english"): 600,
    (10, "science", "tamil"): 800, (10, "science", "hindi"): 800, (10, "science", "english"): 600,
    **{(standard, subject, lang): 500 for standard in (11, 12) for subject in COURSES[standard]
       for lang in ("tamil", "hindi", "english")},
}
MAX_PER_REQUEST = 8  # longer lists from one request repeat themselves
BATCH_FOCUS = (      # each extra request for the same topic asks for a different emphasis
    "a balanced mix", "real-life applications", "harder, multi-step questions",
    "common exam-style questions", "questions that test understanding of the concept",
)
MODE_SHARE = {"explain": 0.6, "exam": 0.25, "check": 0.15}
TEXTBOOK_SHARE = 0.15       # of explain items: answered with a retrieved-passage context
CORRECT_CHECK_SHARE = 0.25  # of check items: the student's working is right


@dataclass
class TopicJob:
    board: str
    standard: int
    subject: str
    unit: int
    unit_name: str
    topic: str
    language: str
    count: int
    batch: int = 0

    @property
    def key(self) -> str:
        return f"{self.board}|{self.standard}|{self.subject}|{self.unit}|{self.topic}|{self.language}|{self.batch}"


def topic_jobs(scale: float = 1.0, shard: int = 0, shards: int = 1) -> list[TopicJob]:
    """Every question-writing request, optionally one shard of them (for several Kaggle sessions).
    `scale` shrinks or grows all targets, e.g. 0.05 for a quick trial run."""
    slots = {}  # (class, subject, language) -> every (board, unit, topic) it covers
    for board, standard, subject in courses():
        for unit, topic in topics(board, standard, subject):
            for lang in BOARDS[board].languages:
                slots.setdefault((standard, subject, lang), []).append((board, unit, topic))
    jobs = []
    for (standard, subject, lang), places in slots.items():
        per_topic = max(1, round(TARGET_QUESTIONS[(standard, subject, lang)] * scale / len(places)))
        for board, unit, topic in places:
            for batch, start in enumerate(range(0, per_topic, MAX_PER_REQUEST)):
                count = min(MAX_PER_REQUEST, per_topic - start)
                jobs.append(TopicJob(board, standard, subject, unit.number, unit.name, topic, lang, count, batch))
    return [job for i, job in enumerate(jobs) if i % shards == shard]


# ------------------------------------------------------------------ stage A: questions

QUESTION_RULES = """QUESTION WRITING
Write {count} original {course} exam questions in {language_name} for the topic below.
- Board: {board}. Class {standard}, {subject}. Unit {unit}: {unit_name}. Topic: {topic}.
- Mix difficulties (easy, medium, hard) and the board's mark values {marks}. Focus: {focus}.
- {kind_rule}
- Each question must be complete on its own, solvable with Class {standard} methods, and use clean numbers.
- Do not copy textbook exercises word for word. Vary names, objects and settings (Indian contexts).
- "answer" is the short final answer: numbers with units, or roots / values ("x = 3, x = 1/2").
  For theory questions, give the 2 to 4 key points the answer must contain, in {language_name}.
Return only a JSON array, no other text:
[{{"question": "...", "kind": "numerical" | "theory" | "proof", "marks": 2, "answer": "..."}}]"""

KIND_RULES = {
    "maths": "Mostly numerical problems; at most one proof or reasoning question.",
    "science": "About half numerical problems where the topic has formulas or calculations; "
               "otherwise theory questions (explain, compare, give reasons, describe a process).",
    "physics": "Mostly numerical problems where the topic has formulas; otherwise theory questions "
               "(state a law, derive a result, explain a principle or an experiment, give reasons).",
    "chemistry": "Numerical problems where the topic has calculations (moles, concentration, gas laws, energy, "
                 "rate, pH, cell potential); otherwise theory questions (reactions with balanced equations, "
                 "mechanisms, structures, named reactions, tests to distinguish compounds, give reasons).",
}


def question_messages(job: TopicJob) -> list[dict]:
    rules = QUESTION_RULES.format(
        count=job.count, language_name=job.language.capitalize(), board=BOARDS[job.board].name,
        course=course_name(job.standard, job.subject), standard=job.standard,
        subject=job.subject.capitalize(), unit=job.unit, unit_name=job.unit_name, topic=job.topic,
        marks=", ".join(map(str, BOARDS[job.board].marks_for(job.standard, job.subject))),
        kind_rule=KIND_RULES[job.subject], focus=BATCH_FOCUS[job.batch % len(BATCH_FOCUS)])
    system = (f"You write Class {job.standard} exam questions for Indian students. "
              f"Language: {LANGUAGE_RULES[job.language]}")
    return [{"role": "system", "content": system}, {"role": "user", "content": rules}]


@dataclass
class Question:
    id: str
    board: str
    standard: int
    subject: str
    unit: int
    unit_name: str
    topic: str
    language: str
    text: str
    kind: str
    marks: int
    answer: str
    gold: list = field(default_factory=list)  # numbers the final answer must contain

    @property
    def numerical(self) -> bool:
        return self.kind == "numerical" and bool(self.gold)


def _json_array(text: str):
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, list) else None


def parse_questions(job: TopicJob, text: str) -> list[Question]:
    """Questions from the teacher's JSON; drops malformed items and wrong-language ones."""
    questions = []
    allowed_marks = set(BOARDS[job.board].marks_for(job.standard, job.subject))
    for item in _json_array(text) or []:
        if not isinstance(item, dict):
            continue
        question, answer = str(item.get("question", "")).strip(), str(item.get("answer", "")).strip()
        kind = str(item.get("kind", "theory")).strip().lower()
        if len(question) < 15 or not answer or kind not in ("numerical", "theory", "proof"):
            continue
        if not language.is_in(question, job.language):
            continue
        try:
            marks = int(item.get("marks", 2))
        except (TypeError, ValueError):
            marks = 2
        if marks not in allowed_marks:
            marks = min(allowed_marks, key=lambda m: abs(m - marks))
        gold = [value for value, _ in numbers_in(answer)] if kind == "numerical" else []
        digest = hashlib.sha1(f"{job.key}|{question}".encode()).hexdigest()[:12]
        questions.append(Question(digest, job.board, job.standard, job.subject, job.unit, job.unit_name, job.topic,
                                  job.language, question, kind, marks, answer, gold))
    return questions


# ------------------------------------------------------------------ stage B/C/D: tasks

@dataclass
class Task:
    """One training example to produce: a question answered in one mode."""
    question: Question
    mode: str
    marks: int | None = None
    with_textbook: bool = False
    student_correct: bool | None = None  # check mode: should the student's working be right?
    plain_prompt: bool = False           # no header: the question alone, as a student types it
    textbook: str = ""
    student_answer: str = ""

    @property
    def mistake(self) -> str | None:
        """Check mode: the mistake planted in the student's working (fixed per task, so reruns agree)."""
        if self.mode != "check" or self.student_correct:
            return None
        return random.Random(self.id).choice(MISTAKES)

    @property
    def id(self) -> str:
        return f"{self.question.id}-{self.mode}"

    def request(self) -> Request:
        q = self.question
        if self.plain_prompt:
            return Request(q.text)
        return Request(
            q.text, mode=self.mode, marks=self.marks, language=q.language, board=q.board, standard=q.standard,
            textbook=self.textbook or None, textbook_ref=f"Unit {q.unit}" if self.textbook else None,
            student_answer=self.student_answer or None)


def plan_tasks(questions: list[Question], seed: int = 42) -> list[Task]:
    """Give each question one mode (and, for some, a second: exam answers reuse explain questions)."""
    tasks = []
    for q in questions:
        rng = random.Random(f"{seed}-{q.id}")  # per question: resuming never reshuffles earlier ones
        roll = rng.random()
        mode = "explain" if roll < MODE_SHARE["explain"] else (
            "exam" if roll < MODE_SHARE["explain"] + MODE_SHARE["exam"] else "check")
        if mode == "check" and q.kind == "theory":
            mode = "exam"  # checking working needs working: maths and numerical science only
        task = Task(q, mode, marks=q.marks if mode == "exam" else None)
        if mode == "explain":
            task.with_textbook = rng.random() < TEXTBOOK_SHARE
            # A student typing a bare question in their own language gets explain mode by default.
            task.plain_prompt = not task.with_textbook and rng.random() < 0.5
        if mode == "check":
            task.student_correct = rng.random() < CORRECT_CHECK_SHARE
        tasks.append(task)
    return tasks


TEXTBOOK_PROMPT = """Write a short passage (80 to 150 words) in English, in the style of a {board}
{course} textbook section, that explains the idea needed for this question. Explain the concept and the
formula; do not solve the question itself. Plain text only.

Unit {unit}: {unit_name}. Topic: {topic}.
Question: {question}"""

STUDENT_PROMPT = """Write how a Class {standard} student might write the working for this question, in {language_name},
in 3 to 6 short lines of plain text (no headings, no «» marks), like a student's notebook.
{instruction}
Return only the student's working.

Question: {question}"""

MISTAKES = ("uses a wrong formula", "makes a sign error", "makes an arithmetic slip in one step",
            "forgets to convert units", "substitutes a value into the wrong place",
            "stops one step early and gives an intermediate value as the answer")


def textbook_messages(task: Task) -> list[dict]:
    q = task.question
    content = TEXTBOOK_PROMPT.format(board=BOARDS[q.board].name, course=course_name(q.standard, q.subject), unit=q.unit,
                                     unit_name=q.unit_name, topic=q.topic, question=q.text)
    return [{"role": "user", "content": content}]


def student_messages(task: Task) -> list[dict]:
    q = task.question
    instruction = ("The working is fully correct." if task.student_correct else
                   f"The student {task.mistake}; everything else is right. Do not point out the mistake.")
    content = STUDENT_PROMPT.format(standard=q.standard, language_name=q.language.capitalize(),
                                    instruction=instruction, question=q.text)
    return [{"role": "user", "content": content}]


def answer_messages(task: Task) -> list[dict]:
    q = task.question
    system = teacher_system_prompt(q.language, q.board, q.standard, q.subject, task.mode, task.marks)
    if task.plain_prompt:  # the teacher must still know the board and class; the student model will not
        system += f"\n\nThe student is preparing for the {BOARDS[q.board].name} Class {q.standard} exam."
    return [{"role": "system", "content": system}, {"role": "user", "content": task.request().to_prompt()}]


# ------------------------------------------------------------------ acceptance

def check_answer(task: Task, text: str) -> list[str]:
    """Reasons to reject a teacher answer; empty list = accept."""
    q = task.question
    problems = []
    if not text or len(text) < 40:
        return ["empty"]
    if not language.is_in(text, q.language):
        problems.append("wrong language")
    if not has_structure(text, q.language, task.mode):
        problems.append("missing labels")
    if calc.arithmetic_ok(text) is False:
        problems.append("arithmetic error")
    if q.numerical and not numeric_correct(text, q.gold):
        problems.append("final answer disagrees")
    if task.mode == "check" and verdict(text, q.language) != bool(task.student_correct):
        problems.append("verdict disagrees with the planted mistake")
    if len(text) > 6000:
        problems.append("too long")
    return problems


def example_record(task: Task, answer: str, teacher: str) -> dict:
    """What gets saved for one accepted example (the prompt is rebuilt later from the fields)."""
    return dict(id=task.id, question=asdict(task.question), mode=task.mode, marks=task.marks,
                plain_prompt=task.plain_prompt, textbook=task.textbook, student_answer=task.student_answer,
                student_correct=task.student_correct, mistake=task.mistake, answer=answer, teacher=teacher)
