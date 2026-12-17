"""Run the teacher data generation (generation.py) against a llama-server.

Everything is written to JSON-lines files as it is produced, and finished work is
skipped on a rerun, so a run can stop (Kaggle's 12-hour limit) and continue in a
new session from the previous output.
"""
import json
import time
from dataclasses import fields
from pathlib import Path

from . import generation as gen

CHUNK = 64  # requests per batch; progress is saved after each


class JsonlStore:
    def __init__(self, path: Path):
        self.path = path
        self.rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def add(self, rows: list[dict]) -> None:
        with self.path.open("a", encoding="utf-8") as out:
            for row in rows:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
        self.rows += rows


class Generator:
    def __init__(self, server, out_dir: str, teacher: str, time_limit_hours: float = 11.0):
        self.server, self.teacher = server, teacher
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.deadline = time.time() + time_limit_hours * 3600
        self.questions = JsonlStore(self.out / "questions.jsonl")
        self.extras = JsonlStore(self.out / "extras.jsonl")       # textbook passages, student workings
        self.examples = JsonlStore(self.out / "examples.jsonl")   # accepted
        self.rejected = JsonlStore(self.out / "rejected.jsonl")

    def out_of_time(self) -> bool:
        return time.time() > self.deadline

    def _batches(self, items):
        for start in range(0, len(items), CHUNK):
            if self.out_of_time():
                print("Time limit reached; stopping. Rerun with this output to continue.", flush=True)
                return
            yield items[start:start + CHUNK]

    # -------------------------------------------------------------- stage A
    def write_questions(self, jobs: list[gen.TopicJob]) -> list[gen.Question]:
        done = {row["job"] for row in self.questions.rows}
        todo = [job for job in jobs if job.key not in done]
        print(f"Questions: {len(jobs) - len(todo)} of {len(jobs)} requests already done", flush=True)
        for batch in self._batches(todo):
            replies = self.server.chat_many([gen.question_messages(job) for job in batch],
                                            max_tokens=3000, temperature=0.8)
            rows = []
            for job, reply in zip(batch, replies):
                parsed = gen.parse_questions(job, reply.text)
                rows.append(dict(job=job.key, raw=reply.text if not parsed else "", error=reply.error,
                                 questions=[q.__dict__ for q in parsed]))
            self.questions.add(rows)
            print(f"  +{sum(len(r['questions']) for r in rows)} questions "
                  f"({len(self.questions.rows)}/{len(jobs)} requests)", flush=True)
        return self.all_questions()

    def all_questions(self) -> list[gen.Question]:
        names = {f.name for f in fields(gen.Question)}
        seen, questions = set(), []
        for row in self.questions.rows:
            for q in row["questions"]:
                key = (q["language"], q["text"].strip().lower())
                if key not in seen:  # the same question twice teaches nothing new
                    seen.add(key)
                    questions.append(gen.Question(**{k: v for k, v in q.items() if k in names}))
        return questions

    # -------------------------------------------------------------- stages C, D, B
    def answer(self, tasks: list[gen.Task]) -> None:
        extras = {row["id"]: row for row in self.extras.rows}
        finished = {row["id"] for row in self.examples.rows} | {
            row["id"] for row in self.rejected.rows if row.get("final")}
        todo = [t for t in tasks if t.id not in finished]
        print(f"Answers: {len(tasks) - len(todo)} of {len(tasks)} tasks already done", flush=True)
        for batch in self._batches(todo):
            self._prepare(batch, extras)
            self._answer_batch(batch)
            accepted = len(self.examples.rows)
            print(f"  accepted {accepted}, rejected {sum(1 for r in self.rejected.rows if r.get('final'))}",
                  flush=True)

    def _prepare(self, batch: list[gen.Task], extras: dict) -> None:
        """Textbook passages and student workings, reusing any made in an earlier session."""
        need_text = [t for t in batch if t.with_textbook and t.id not in extras]
        need_work = [t for t in batch if t.mode == "check" and t.id not in extras]
        new = []
        if need_text:
            for task, reply in zip(need_text, self.server.chat_many(
                    [gen.textbook_messages(t) for t in need_text], max_tokens=400, temperature=0.5)):
                new.append(dict(id=task.id, textbook=reply.text.strip()))
        if need_work:
            for task, reply in zip(need_work, self.server.chat_many(
                    [gen.student_messages(t) for t in need_work], max_tokens=500, temperature=0.8)):
                new.append(dict(id=task.id, student_answer=reply.text.strip()))
        if new:
            self.extras.add(new)
            extras.update({row["id"]: row for row in new})
        for task in batch:
            row = extras.get(task.id, {})
            task.textbook = row.get("textbook", task.textbook)
            task.student_answer = row.get("student_answer", task.student_answer)

    def _answer_batch(self, batch: list[gen.Task]) -> None:
        pending = [t for t in batch if t.mode != "check" or t.student_answer]
        for attempt, temperature in enumerate((0.3, 0.8)):
            if not pending:
                return
            replies = self.server.chat_many([gen.answer_messages(t) for t in pending], max_tokens=1800,
                                            temperature=temperature, seed=attempt + 1)
            accepted, rejected, retry = [], [], []
            for task, reply in zip(pending, replies):
                problems = [reply.error] if reply.error else gen.check_answer(task, reply.text)
                if not problems:
                    accepted.append(gen.example_record(task, reply.text, self.teacher))
                else:
                    final = attempt == 1
                    rejected.append(dict(id=task.id, attempt=attempt, problems=problems, final=final,
                                         answer=reply.text, mode=task.mode, language=task.question.language))
                    if not final:
                        retry.append(task)
            self.examples.add(accepted)
            self.rejected.add(rejected)
            pending = retry

    def summary(self) -> dict:
        from collections import Counter

        reasons = Counter(p for row in self.rejected.rows if row.get("final") for p in row["problems"])
        by_kind = Counter((r["question"]["language"], r["mode"]) for r in self.examples.rows)
        return dict(questions=len(self.all_questions()), examples=len(self.examples.rows),
                    rejected=sum(1 for r in self.rejected.rows if r.get("final")),
                    reject_reasons=dict(reasons), examples_by_language_mode={f"{k[0]}/{k[1]}": v
                                                                             for k, v in by_kind.items()})
