"""Real-exam evaluation: translation checks and grading."""
import json
import unittest

from aasaan import evaluate

NUMERICAL = dict(id="tn-maths-2.6-3", board="tn", standard=10, subject="maths", unit=2, kind="numerical",
                 question="Find the sum of the first 20 terms of the AP 3, 7, 11, ...", choices=None,
                 answer="820", gold=[820], marks=5, source="x")
MCQ = dict(id="tn-maths-2-mcq-4", board="tn", standard=10, subject="maths", unit=2, kind="mcq",
           question="The 10th term of the AP 2, 5, 8, ... is", choices=["29", "30", "32", "27"],
           answer="a", gold=None, marks=1, source="x")


class EvaluateTest(unittest.TestCase):
    def test_translation_must_keep_numbers(self):
        good = json.dumps({"question": "3, 7, 11, ... என்ற கூட்டுத் தொடரின் முதல் 20 உறுப்புகளின் கூடுதல் காண்க."},
                          ensure_ascii=False)
        bad = good.replace("20", "25")
        item = evaluate.parse_translation(NUMERICAL, "tamil", good)
        self.assertEqual(item["id"], "tn-maths-2.6-3-ta")
        self.assertEqual(item["gold"], [820])
        self.assertIsNone(evaluate.parse_translation(NUMERICAL, "tamil", bad))
        self.assertIsNone(evaluate.parse_translation(NUMERICAL, "tamil", '{"question": "Find the sum of 3, 7, 11 20"}'))

    def test_mcq_prompt_and_grading(self):
        prompt = evaluate.student_messages(MCQ, "english")[-1]["content"]
        self.assertIn("(a) 29", prompt)
        self.assertTrue(evaluate.grade(MCQ, "english", "**Step 1:** «2 + 9 × 3 = 29»\n**Answer:** (a) 29")["correct"])
        self.assertFalse(evaluate.grade(MCQ, "english", "**Answer:** (b) 30")["correct"])
        self.assertEqual(evaluate.mcq_letter("**விடை:** b) 30"), "b")

    def test_numerical_grading_and_summary(self):
        rows = [evaluate.grade(NUMERICAL, "english", "**Step 1:** «10 × 82 = 820»\n**Answer:** 820"),
                evaluate.grade(NUMERICAL, "tamil", "**படி 1:** «10 × 82 = 800»\n**விடை:** 800")]
        self.assertEqual([r["correct"] for r in rows], [True, False])
        self.assertFalse(rows[1]["arithmetic_ok"])
        summary = evaluate.summarize(rows)
        self.assertEqual(summary["accuracy"]["all/all"]["correct"], 0.5)
        self.assertEqual(summary["accuracy"]["tamil/numerical"]["n"], 1)

    def test_judge_parsing(self):
        self.assertEqual(evaluate.parse_judge('Sure: {"score": 2, "reason": "covers both points"}'), 2)
        self.assertIsNone(evaluate.parse_judge("no idea"))


class EvaluateRunTest(unittest.TestCase):
    """Against the fake llama-server, which answers every maths question with 820."""
    def test_answer_and_judge(self):
        import tempfile
        from tests.test_serving import FakeServer
        with tempfile.TemporaryDirectory() as tmp:
            server = FakeServer("fake", "no-model", parallel=2, port=8096, log_path=f"{tmp}/s.log").start(timeout=60)
            try:
                theory = dict(NUMERICAL, id="t1", kind="theory", gold=None, answer="adds terms quickly")
                items = evaluate.eval_items([NUMERICAL, MCQ, theory], [])
                rows = evaluate.answer_all(server, items, "fake")
                evaluate.judge_all(server, rows, items)
            finally:
                server.stop()
        by_id = {r["id"]: r for r in rows}
        self.assertTrue(by_id["tn-maths-2.6-3"]["correct"])
        self.assertFalse(by_id["tn-maths-2-mcq-4"]["correct"])
        self.assertIn("judge", by_id["t1"])  # the fake does not return JSON, so the score is None
        self.assertIsNone(by_id["t1"]["correct"])


if __name__ == "__main__":
    unittest.main()
