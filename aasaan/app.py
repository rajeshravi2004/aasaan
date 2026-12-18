"""Aasaan on a laptop: a small local web app in front of llama-server.

    # with llama-server already running the Aasaan GGUF on port 8080:
    python -m aasaan.app
    # or let the app start it:
    python -m aasaan.app --model models/aasaan-qwen3.5-4b-Q4_K_M.gguf --llama-server path/to/llama-server

Then open http://127.0.0.1:8000. Everything stays on this machine: the app listens on
127.0.0.1 only, and the only server it talks to is the local llama-server.

For each question it:
1. finds the student's language (or uses the one chosen),
2. looks up the closest passage in the English edition of the student's textbook (asking
   the model for English search words first when the question is in Tamil or Hindi),
3. streams the answer,
4. recomputes every «calculation» in it and marks each right or wrong,
5. asks the model for a few related things to learn next, which the page shows as buttons.

A follow-up question carries the last two questions and answers, so "explain that step again"
works.
"""
import argparse
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import calc, language
from .answer_format import MODES, Request, chat_messages
from .curriculum import BOARDS, COURSES, STANDARDS, SYLLABUS, course_name
from .textbook import INDEX, Index

STATIC = Path(__file__).parent / "static"
FONTS = {f"/fonts/{path.name}": path for path in (STATIC / "fonts").iterdir()}  # only these files are served
MIN_PASSAGE_SCORE = 11.0  # BM25 score on the full index: unrelated questions score up to ~10
MAX_QUESTION_CHARS = 4000

KEYWORDS_PROMPT = ("Give 3 to 8 English keywords a student would look up in an English {course} "
                   "textbook to answer this question. Reply with the keywords only, separated by spaces.\n\n"
                   "Question: {question}")
# Keyword search alone matches pages that share words but not the topic; the model confirms the match.
RELEVANCE_PROMPT = ("Question: {question}\n\nTextbook passage: {passage}\n\nDoes this passage explain the topic "
                    "or method needed to answer the question? Answer yes or no.")
# A short prompt of its own: re-reading the whole conversation would take several seconds longer.
NEXT_STEPS_PROMPT = ("A {course} student asked a tutor:\n{question}\n\nThe tutor answered:\n{answer}\n\n"
                     "Suggest 3 things the student could ask next to keep learning: a related idea the answer used, "
                     "the topic that comes next in this chapter, or a common mistake to avoid. Name the actual idea "
                     "in each one (say \"Explain the area of a sector\", not \"Explain the next topic\"). Write each "
                     "as a short request from the student to the tutor, under 12 words, in {language}. "
                     "Reply with a JSON array of 3 strings and nothing else.")
NEXT_STEPS_ANSWER_CHARS = 1500
HISTORY_TURNS = 2           # earlier questions and answers sent with a follow-up
HISTORY_ANSWER_CHARS = 2000


class LlamaClient:
    def __init__(self, url: str):
        self.url = url.rstrip("/")

    def _post(self, body: dict, timeout: int):
        body = dict(body, chat_template_kwargs={"enable_thinking": False})
        request = urllib.request.Request(f"{self.url}/v1/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        return urllib.request.urlopen(request, timeout=timeout)

    def complete(self, messages: list[dict], max_tokens: int = 40) -> str:
        with self._post({"messages": messages, "max_tokens": max_tokens, "temperature": 0.0}, 120) as response:
            return json.loads(response.read())["choices"][0]["message"].get("content") or ""

    def stream(self, messages: list[dict], max_tokens: int = 1500):
        """Yield the answer text piece by piece."""
        body = {"messages": messages, "max_tokens": max_tokens, "temperature": 0.2, "stream": True}
        with self._post(body, 600) as response:
            for raw in response:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                choices = json.loads(data).get("choices") or [{}]
                piece = (choices[0].get("delta") or {}).get("content")
                if piece:
                    yield piece

    def healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.url}/health", timeout=3) as response:
                return response.status == 200
        except (urllib.error.URLError, TimeoutError, OSError):
            return False


@dataclass
class Question:
    text: str
    board: str = "tn"
    standard: int = 10
    subject: str = "maths"
    mode: str = "explain"
    marks: int | None = None
    language: str | None = None   # None: the language the question is written in
    unit: int | None = None
    student_answer: str | None = None
    use_textbook: bool = True
    history: tuple = ()           # earlier (question, answer) pairs in this conversation, oldest first

    @classmethod
    def from_json(cls, data: dict) -> "Question":
        text = str(data.get("question", "")).strip()[:MAX_QUESTION_CHARS]
        if not text:
            raise ValueError("Type a question first.")
        board = data.get("board") if data.get("board") in BOARDS else "tn"
        standard = _int(data.get("standard"))
        standard = standard if standard in STANDARDS else 10
        subject = data.get("subject") if data.get("subject") in COURSES[standard] else "maths"
        mode = data.get("mode") if data.get("mode") in MODES else "explain"
        marks = _int(data.get("marks")) if mode == "exam" else None
        if marks is not None and marks not in BOARDS[board].marks_for(standard, subject):
            marks = None
        lang = data.get("language") if data.get("language") in ("tamil", "hindi", "english") else None
        student_answer = str(data.get("student_answer") or "").strip()[:MAX_QUESTION_CHARS] or None
        if mode == "check" and not student_answer:
            raise ValueError("Paste your working to have it checked.")
        return cls(text, board, standard, subject, mode, marks, lang, _int(data.get("unit")), student_answer,
                   bool(data.get("use_textbook", True)), _history(data.get("history")))


def _history(raw) -> tuple:
    if not isinstance(raw, list):
        return ()
    turns = []
    for turn in raw[-20:]:
        if isinstance(turn, dict) and str(turn.get("question") or "").strip() and str(turn.get("answer") or "").strip():
            turns.append((str(turn["question"]).strip()[:MAX_QUESTION_CHARS],
                          str(turn["answer"]).strip()[:HISTORY_ANSWER_CHARS]))
    return tuple(turns[-HISTORY_TURNS:])


def parse_next_steps(reply: str, lang: str, limit: int = 3) -> list[str]:
    """The model's suggestions as short strings in the answer's language; [] if unusable."""
    match = re.search(r"\[.*\]", reply or "", re.S)
    items = None
    if match:
        try:
            items = json.loads(match.group(0))
        except json.JSONDecodeError:
            items = None
    if not isinstance(items, list):  # several small arrays, or quoted strings, or one suggestion per line
        items = (re.findall(r'"([^"\n]{3,})"', reply or "")
                 or [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line) for line in (reply or "").splitlines()])
    steps = []
    for item in items:
        if not isinstance(item, str):
            continue
        item = item.strip().strip('"').strip()
        if 3 <= len(item) <= 120 and language.detect(item) == lang and item not in steps:
            steps.append(item)
    return steps[:limit]


def _int(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class Tutor:
    def __init__(self, llm: LlamaClient, index: Index | None, min_score: float = MIN_PASSAGE_SCORE):
        self.llm, self.index, self.min_score = llm, index, min_score

    def search_words(self, q: Question, lang: str) -> str:
        # A follow-up ("explain that step again") is about the question before it.
        text = f"{q.history[-1][0]}\n{q.text}" if q.history else q.text
        if lang == "english" and language.detect(text) == "english":
            return text
        try:
            words = self.llm.complete([{"role": "user", "content": KEYWORDS_PROMPT.format(
                course=course_name(q.standard, q.subject), question=text)}])
        except (urllib.error.URLError, TimeoutError, OSError):
            return ""
        latin = re.findall(r"[A-Za-z][A-Za-z-]+", words)
        return " ".join(latin[:12])

    def passage(self, q: Question, lang: str):
        if not (self.index and q.use_textbook):
            return None
        query = self.search_words(q, lang)
        hits = self.index.search(query, q.board, q.standard, q.subject, unit=q.unit, k=1) if query else []
        if not (hits and hits[0][0] >= self.min_score):
            return None
        passage = hits[0][1]
        try:
            verdict = self.llm.complete([{"role": "user", "content": RELEVANCE_PROMPT.format(
                question=q.text if not q.history else f"{q.history[-1][0]}\n{q.text}", passage=passage.text)}],
                max_tokens=3)
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError):
            return passage
        return None if re.match(r"\W*no\b", verdict.strip().lower()) else passage

    def answer(self, q: Question):
        """Events for the page: passage, text pieces, then the calculation checks."""
        lang = q.language or language.detect(q.text)
        passage = self.passage(q, lang)
        if passage:
            yield dict(type="passage", unit=passage.unit, page=passage.page, text=passage.text,
                       unit_name=_unit_name(q.board, q.standard, q.subject, passage.unit))
        request = Request(q.text, mode=q.mode, marks=q.marks, language=lang, board=q.board, standard=q.standard,
                          textbook=passage.text if passage else None,
                          textbook_ref=f"Unit {passage.unit}" if passage else None,
                          student_answer=q.student_answer)
        messages = chat_messages(request)
        earlier = [turn for question, answer in q.history
                   for turn in ({"role": "user", "content": question}, {"role": "assistant", "content": answer})]
        messages = messages[:1] + earlier + messages[1:]
        text = ""
        for piece in self.llm.stream(messages):
            text += piece
            yield dict(type="text", text=piece)
        checks = [dict(tag=c.tag, ok=c.ok, note=c.note) for c in calc.check_answer(text)]
        yield dict(type="done", language=lang, checks=checks)
        steps = self.next_steps(q, text, lang)
        if steps:
            yield dict(type="next", steps=steps)

    def next_steps(self, q: Question, answer: str, lang: str) -> list[str]:
        """Short follow-up requests the student can click, related to the answer just given."""
        prompt = NEXT_STEPS_PROMPT.format(course=course_name(q.standard, q.subject), question=q.text,
                                          language=lang.capitalize(),
                                          answer=answer.strip()[:NEXT_STEPS_ANSWER_CHARS])
        try:
            return parse_next_steps(self.llm.complete([{"role": "user", "content": prompt}], max_tokens=200), lang)
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError):
            return []


def _unit_name(board: str, standard: int, subject: str, number: int) -> str:
    return next((u.name for u in SYLLABUS[(board, standard, subject)] if u.number == number), "")


def curriculum_json() -> dict:
    """For the page: board -> name, languages and, per class and subject, the mark values and units."""
    return {board.key: dict(name=board.name, languages=list(board.languages),
                            standards={str(standard): {
                                subject: dict(marks=list(board.marks_for(standard, subject)),
                                              units=[dict(number=u.number, name=u.name)
                                                     for u in SYLLABUS[(board.key, standard, subject)]])
                                for subject in COURSES[standard]} for standard in STANDARDS})
            for board in BOARDS.values()}


def make_handler(tutor: Tutor):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._file(STATIC / "index.html", "text/html; charset=utf-8")
            elif self.path in FONTS:
                self._file(FONTS[self.path], "text/css" if self.path.endswith(".css") else "font/woff2")
            elif self.path == "/api/health":
                self._json(200, dict(model_ready=tutor.llm.healthy()))
            elif self.path == "/api/info":
                self._json(200, dict(curriculum=curriculum_json(), model_ready=tutor.llm.healthy(),
                                     textbook=tutor.index is not None))
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/api/ask":
                return self._json(404, {"error": "not found"})
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length > 64_000:
                    raise ValueError("That is too long.")
                question = Question.from_json(json.loads(self.rfile.read(length) or b"{}"))
            except (ValueError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc)})
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            events = tutor.answer(question)
            try:
                for event in events:
                    self._event(event)
            except ConnectionError:
                pass  # the student pressed Stop or closed the page; closing `events` stops the model too
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                try:
                    self._event(dict(type="error", error=f"The model is not answering ({exc})."))
                except OSError:
                    pass
            finally:
                events.close()

        def _event(self, event: dict):
            self.wfile.write(f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode())
            self.wfile.flush()

        def _json(self, status: int, data: dict):
            body = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _file(self, path: Path, content_type: str):
            body = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # keep the console quiet
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Aasaan local tutor app")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--llm", default="http://127.0.0.1:8080", help="a running llama-server")
    parser.add_argument("--model", help="a GGUF to serve (starts llama-server)")
    parser.add_argument("--llama-server", help="path to the llama-server program (with --model)")
    args = parser.parse_args()

    server = None
    if args.model:
        from .serving import Server
        server = Server(args.llama_server or "llama-server", args.model, parallel=1, context_per_slot=8192,
                        port=8080, log_path="llama-server.log").start(timeout=300)
        args.llm = server.url
    index = Index.load() if INDEX.exists() else None
    if index is None:
        print(f"No textbook index ({INDEX}); answering without textbook passages. "
              "Build it with: python -m aasaan.textbook build")
    app = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(Tutor(LlamaClient(args.llm), index)))
    print(f"Aasaan is ready: http://127.0.0.1:{args.port}")
    try:
        app.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.server_close()
        if server:
            server.stop()


if __name__ == "__main__":
    main()
