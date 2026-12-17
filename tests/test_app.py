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
    Passage("tn", "maths", 2, 69, "Sum to n terms of an arithmetic progression: the sum of the first n terms of an "
            "arithmetic progression with first term a and common difference d is n/2 times twice a plus n minus "
            "one times d. Arithmetic series add the terms of a progression."),
    Passage("tn", "maths", 6, 240, "Trigonometry heights and distances: the angle of elevation is the angle "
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
        self.assertEqual(info["curriculum"]["tn"]["marks"]["maths"], [1, 2, 5, 8])

    def test_tamil_question_streams_with_passage_and_checks(self):
        events = self.ask(question="3, 7, 11, ... என்ற கூட்டுத் தொடரின் முதல் 20 உறுப்புகளின் கூடுதல் என்ன?",
                          board="tn", subject="maths")
        kinds = [e["type"] for e in events]
        self.assertEqual(kinds[0], "passage")  # found through English keywords from the model
        self.assertEqual(events[0]["unit"], 2)
        self.assertEqual(kinds[-1], "done")
        self.assertGreater(kinds.count("text"), 3)  # streamed in pieces
        done = events[-1]
        self.assertEqual(done["language"], "tamil")
        self.assertTrue(done["checks"] and all(c["ok"] for c in done["checks"]))

    def test_bad_requests_are_refused(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            self.ask(question="  ")
        self.assertEqual(caught.exception.code, 400)
        with self.assertRaises(urllib.error.HTTPError):
            self.ask(question="Check this", mode="check")  # no working given

    def test_marks_must_be_the_boards(self):
        q = app.Question.from_json({"question": "x", "board": "ncert", "subject": "maths", "mode": "exam", "marks": 8})
        self.assertIsNone(q.marks)  # NCERT has no 8-mark questions


if __name__ == "__main__":
    unittest.main()
