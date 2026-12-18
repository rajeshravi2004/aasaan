"""The laptop app end to end: page, info, a streamed answer with textbook passage and calc checks."""
import json
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

from aasaan import app
from aasaan.textbook import Index, Passage
from tests.test_serving import FakeServer

PASSAGES = [
    Passage("tn", 10, "maths", 2, 69, "Sum to n terms of an arithmetic progression: the sum of the first n terms of an "
            "arithmetic progression with first term a and common difference d is n/2 times twice a plus n minus "
            "one times d. Arithmetic series add the terms of a progression."),
    Passage("tn", 10, "maths", 6, 240, "Trigonometry heights and distances: the angle of elevation is the angle "
            "between the horizontal and the line of sight to an object above the eye."),
]


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.llm = FakeServer("fake", "no-model", parallel=1, port=8094, log_path=f"{cls.tmp.name}/llm.log").start(60)
        tutor = app.Tutor(app.LlamaClient(cls.llm.url), Index(PASSAGES), min_score=0.5)  # tiny index, tiny scores
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(tutor))
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.llm.stop()
        cls.tmp.cleanup()

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return r.read().decode()

    def ask(self, **body):
        request = urllib.request.Request(self.base + "/api/ask", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as r:
            return [json.loads(chunk[5:]) for chunk in r.read().decode().split("\n\n") if chunk.startswith("data:")]

    def test_page_and_info(self):
        self.assertIn("ஆசான்", self.get("/"))
        info = json.loads(self.get("/api/info"))
        self.assertTrue(info["model_ready"])
        self.assertEqual(info["curriculum"]["tn"]["standards"]["10"]["maths"]["marks"], [1, 2, 5, 8])
        self.assertEqual(list(info["curriculum"]["ncert"]["standards"]["12"]), ["maths", "physics", "chemistry"])
        self.assertEqual(info["curriculum"]["ncert"]["standards"]["12"]["physics"]["marks"], [1, 2, 3, 4, 5])

    def test_tamil_question_streams_with_passage_and_checks(self):
        events = self.ask(question="3, 7, 11, ... என்ற கூட்டுத் தொடரின் முதல் 20 உறுப்புகளின் கூடுதல் என்ன?",
                          board="tn", subject="maths")
        kinds = [e["type"] for e in events]
        self.assertEqual(kinds[0], "passage")  # found through English keywords from the model
        self.assertEqual(events[0]["unit"], 2)
        self.assertEqual(kinds[-2:], ["done", "next"])
        self.assertGreater(kinds.count("text"), 3)  # streamed in pieces
        # suggestions in the answer's language only, without repeats
        self.assertEqual(events[-1]["steps"], ["கூட்டுத் தொடர்வரிசையின் n-ஆவது உறுப்பு எப்படி?",
                                               "பொது வித்தியாசம் என்றால் என்ன?"])
        done = events[-2]
        self.assertEqual(done["language"], "tamil")
        self.assertTrue(done["checks"] and all(c["ok"] for c in done["checks"]))

    def test_bad_requests_are_refused(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.ask(question="  ")
        self.assertEqual(caught.exception.code, 400)
        with self.assertRaises(urllib.error.HTTPError):
            self.ask(question="Check this", mode="check")  # no working given

    def test_follow_up_carries_the_last_two_turns(self):
        q = app.Question.from_json({"question": "Explain step 2 again", "history": [
            {"question": "q1", "answer": "a1"}, {"question": "q2", "answer": "a2"},
            {"question": "q3", "answer": "a3" * 5000}, {"question": "", "answer": "skipped"}, "junk"]})
        self.assertEqual([turn[0] for turn in q.history], ["q2", "q3"])
        self.assertEqual(len(q.history[1][1]), app.HISTORY_ANSWER_CHARS)

        class Recorder:
            def __init__(self):
                self.calls = []
            def stream(self, messages, max_tokens=1500):
                self.calls.append(messages)
                yield "«2 + 2 = 4»"
            def complete(self, messages, max_tokens=40):
                self.calls.append(messages)
                return '["Explain step 3", "Show another example"]'

        llm = Recorder()
        events = list(app.Tutor(llm, None).answer(q))
        roles = [m["role"] for m in llm.calls[0]]
        self.assertEqual(roles, ["system", "user", "assistant", "user", "assistant", "user"])
        self.assertEqual(llm.calls[0][1]["content"], "q2")
        self.assertTrue(llm.calls[0][-1]["content"].endswith("Question: Explain step 2 again"))
        # the suggestions request is a short prompt of its own with the question and the answer
        self.assertIn("Explain step 2 again", llm.calls[1][0]["content"])
        self.assertIn("«2 + 2 = 4»", llm.calls[1][0]["content"])
        self.assertEqual(events[-1], {"type": "next", "steps": ["Explain step 3", "Show another example"]})

    def test_off_topic_passage_is_dropped(self):
        class Judge:
            def __init__(self, verdict):
                self.verdict = verdict
            def complete(self, messages, max_tokens=40):
                return self.verdict
        q = app.Question.from_json({"question": "Find the sum of an arithmetic progression", "language": "english"})
        self.assertIsNotNone(app.Tutor(Judge("Yes."), Index(PASSAGES), min_score=0.5).passage(q, "english"))
        self.assertIsNone(app.Tutor(Judge("No"), Index(PASSAGES), min_score=0.5).passage(q, "english"))

    def test_next_steps_parsing(self):
        self.assertEqual(app.parse_next_steps("1. What is a sector?\n2. Area of a ring\n- x", "english"),
                         ["What is a sector?", "Area of a ring"])
        self.assertEqual(app.parse_next_steps('["समांतर श्रेढ़ी क्या है?", "What is AP?"]', "hindi"),
                         ["समांतर श्रेढ़ी क्या है?"])
        self.assertEqual(app.parse_next_steps('["Explain series circuits."]\n["What is resistance?"]', "english"),
                         ["Explain series circuits.", "What is resistance?"])
        self.assertEqual(app.parse_next_steps("", "english"), [])

    def test_marks_must_be_the_boards(self):
        q = app.Question.from_json({"question": "x", "board": "ncert", "subject": "maths", "mode": "exam", "marks": 8})
        self.assertIsNone(q.marks)  # NCERT has no 8-mark questions

    def test_class_and_subject_must_go_together(self):
        q = app.Question.from_json({"question": "x", "board": "ncert", "standard": "12", "subject": "physics",
                                    "mode": "exam", "marks": 4})
        self.assertEqual((q.standard, q.subject, q.marks), (12, "physics", 4))
        q = app.Question.from_json({"question": "x", "board": "tn", "standard": 12, "subject": "physics",
                                    "mode": "exam", "marks": 4})
        self.assertIsNone(q.marks)  # TN Higher Secondary has no 4-mark questions
        q = app.Question.from_json({"question": "x", "standard": 10, "subject": "physics"})
        self.assertEqual((q.standard, q.subject), (10, "maths"))  # Class 10 has Science, not Physics
        q = app.Question.from_json({"question": "x", "standard": 9})
        self.assertEqual(q.standard, 10)


if __name__ == "__main__":
    unittest.main()
