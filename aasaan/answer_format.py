"""The tutor's input and output format, shared by data generation, training,
evaluation and the app, so the model is tested and used exactly as it is trained.

Input (one user message; every line before the question is optional):
    [board: Tamil Nadu | class: 12 | mode: exam 5 marks | language: Tamil]
    Textbook (Unit 7.3): <passage the app retrieved from the student's textbook>
    Question: <the student's question>
A student typing only a question (e.g. in a phone app) gets the default:
explain mode, in the language the question is written in.

Output, explain mode (labels are written in the answer's language):
    **Understand:** what is asked, in one or two lines
    **Step 1:** ... every calculation as «2 × 22/7 × 7 = 44» ...
    **Step 2:** ...
    **Answer:** 44 cm
    **Remember:** the one idea to take away
Exam mode follows the board's answer style for the given marks; check mode
says whether the student's working is right and, if not, which step is wrong.
"""
import re
from dataclasses import dataclass

LANGUAGES = ("tamil", "hindi", "english")
MODES = ("explain", "exam", "check")

SYSTEM_PROMPT = (
    "You are Aasaan, a patient tutor for Indian state-board and NCERT students: Class 10 Maths and Science, "
    "Class 11 and 12 Maths, Physics and Chemistry. "
    "Explain step by step in simple words. Reply in the language the student writes in, unless told otherwise. "
    "Write every calculation as «expression = result». Never make up facts; if the question is unclear, say so."
)

# Section labels, per answer language.
LABELS = {
    "english": {"understand": "Understand", "step": "Step", "answer": "Answer", "remember": "Remember",
                "verdict": "Verdict", "mistake": "Mistake", "correct": "Correct working"},
    "tamil": {"understand": "புரிதல்", "step": "படி", "answer": "விடை", "remember": "நினைவில் கொள்க",
              "verdict": "முடிவு", "mistake": "தவறு", "correct": "சரியான தீர்வு"},
    "hindi": {"understand": "समझें", "step": "चरण", "answer": "उत्तर", "remember": "याद रखें",
              "verdict": "निर्णय", "mistake": "गलती", "correct": "सही हल"},
}

# Check mode: the verdict starts with exactly one of these words.
VERDICT_WORDS = {"english": ("Correct", "Wrong"), "tamil": ("சரி", "தவறு"), "hindi": ("सही", "गलत")}

BOARD_NAMES = {"tn": "Tamil Nadu", "ncert": "NCERT"}


@dataclass
class Request:
    question: str
    mode: str = "explain"
    marks: int | None = None          # exam mode only
    language: str | None = None       # None: answer in the question's language
    board: str | None = None          # "tn" / "ncert"
    standard: int | None = None       # class: 10, 11 or 12
    textbook: str | None = None       # retrieved passage
    textbook_ref: str | None = None   # e.g. "Unit 7.3"
    student_answer: str | None = None  # check mode only

    def to_prompt(self) -> str:
        options = []
        if self.board:
            options.append(f"board: {BOARD_NAMES[self.board]}")
        if self.standard:
            options.append(f"class: {self.standard}")
        if self.mode != "explain" or self.marks:
            options.append(f"mode: {self.mode}" + (f" {self.marks} marks" if self.marks else ""))
        if self.language:
            options.append(f"language: {self.language.capitalize()}")
        lines = [f"[{' | '.join(options)}]"] if options else []
        if self.textbook:
            ref = f" ({self.textbook_ref})" if self.textbook_ref else ""
            lines.append(f"Textbook{ref}: {self.textbook.strip()}")
        if self.mode == "check":
            lines.append(f"Question: {self.question.strip()}")
            lines.append(f"My answer: {(self.student_answer or '').strip()}")
        elif lines:
            lines.append(f"Question: {self.question.strip()}")
        else:
            return self.question.strip()  # plain question, as a student would type it
        return "\n".join(lines)


def chat_messages(request: Request, answer: str | None = None) -> list[dict]:
    """The chat turns used for training and for inference."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": request.to_prompt()}]
    if answer is not None:
        messages.append({"role": "assistant", "content": answer})
    return messages


def final_answer(text: str) -> str | None:
    """The text after the Answer label, in any language; None if there is none."""
    labels = "|".join(re.escape(LABELS[lang]["answer"]) for lang in LANGUAGES)
    match = re.search(rf"\*\*(?:{labels})\s*[:：]?\*\*\s*[:：]?\s*(.+)", text or "")
    return match.group(1).strip() if match else None


def has_structure(text: str, language: str, mode: str = "explain") -> bool:
    """The answer uses the labels its mode needs, in the right language."""
    labels = LABELS[language]
    if mode == "check":
        needed = [labels["verdict"]]
    elif mode == "exam":
        needed = [labels["answer"]]
    else:
        needed = [labels["step"], labels["answer"]]
    return all(f"**{label}" in text for label in needed)


def verdict(text: str, language: str) -> bool | None:
    """Check mode: True if the answer says the student is right, False if wrong, None if unclear."""
    label = re.escape(LABELS[language]["verdict"])
    match = re.search(rf"\*\*{label}\s*[:：]?\*\*\s*[:：]?\s*(\S+)", text or "")
    if not match:
        return None
    first = match.group(1).strip("*:.,!।")
    right, wrong = VERDICT_WORDS[language]
    if first.startswith(wrong):
        return False
    return True if first == right or first.startswith(right + " ") else None
