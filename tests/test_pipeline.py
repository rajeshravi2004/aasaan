"""End-to-end test of teacher data generation against the fake llama-server."""
import tempfile
import unittest

from aasaan import generation as gen
from aasaan.pipeline import Generator
from tests.test_serving import FakeServer


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = FakeServer("fake", "no-model", parallel=4, port=8097, log_path=f"{cls.tmp.name}/server.log")
        cls.server.start(timeout=60)

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()
        cls.tmp.cleanup()

    def run_generator(self, out_dir):
        jobs = [j for j in gen.topic_jobs() if j.language == "english" and j.subject == "maths"][:3]
        generator = Generator(self.server, out_dir, teacher="fake")
        questions = generator.write_questions(jobs)
        generator.answer(gen.plan_tasks(questions))
        return generator, questions

    def test_generates_checks_and_resumes(self):
        out = f"{self.tmp.name}/run"
        generator, questions = self.run_generator(out)
        # The fake writes 3 questions per request, one a duplicate; every request writes the same
        # text, so de-duplication leaves exactly 2 distinct questions.
        self.assertEqual(len(questions), 2)
        summary = generator.summary()
        self.assertGreater(summary["examples"], 0)
        # The theory question's final answer is checked only for format, so it is accepted;
        # every recorded example has its metadata and the teacher's answer.
        for row in generator.examples.rows:
            self.assertEqual(row["teacher"], "fake")
            self.assertIn("**Answer:**", row["answer"])

        # A second run on the same output does no new work.
        again, _ = self.run_generator(out)
        self.assertEqual(len(again.examples.rows), len(generator.examples.rows))
        self.assertEqual(len(again.questions.rows), len(generator.questions.rows))

    def test_check_mode_verdicts(self):
        q = gen.Question("ap820", "tn", 10, "maths", 2, "Numbers and Sequences", "series", "english",
                         "Find the sum of the first 20 terms of the AP 3, 7, 11, ...", "numerical", 5, "820", [820])
        wrong = gen.Task(q, "check", student_correct=False)
        right = gen.Task(gen.Question(**{**q.__dict__, "id": "ap820b"}), "check", student_correct=True)
        generator = Generator(self.server, f"{self.tmp.name}/check", teacher="fake")
        generator.answer([wrong, right])
        # The fake teacher always says "Wrong": right for the planted mistake, wrong for the correct working.
        self.assertEqual([r["id"] for r in generator.examples.rows], [wrong.id])
        accepted = generator.examples.rows[0]
        self.assertEqual(accepted["student_answer"], "S = 20/2 × (2×3 + 20×4) = 860")
        self.assertIn(accepted["mistake"], gen.MISTAKES)
        final = [r for r in generator.rejected.rows if r["final"]]
        self.assertEqual([r["id"] for r in final], [right.id])
        self.assertIn("verdict disagrees with the planted mistake", final[0]["problems"])
        self.assertEqual(len(generator.rejected.rows), 2)  # first try, then the retry

    def test_rejects_wrong_final_answers(self):
        q = gen.Question("x", "tn", 10, "maths", 2, "Numbers and Sequences", "series", "english",
                         "Find the sum of the first 10 terms of 2, 5, 8, ...", "numerical", 5, "155", [155])
        task = gen.Task(q, "explain")
        good = "**Step 1:** «5 × 31 = 155»\n**Answer:** 155"
        self.assertEqual(gen.check_answer(task, good), [])
        self.assertIn("final answer disagrees", gen.check_answer(task, good.replace("155", "170")))
        self.assertIn("arithmetic error", gen.check_answer(task, "**Step 1:** «5 × 31 = 150»\n**Answer:** 155"))
        tamil = gen.Task(gen.Question(**{**q.__dict__, "language": "tamil"}), "explain")
        self.assertIn("wrong language", gen.check_answer(tamil, good))


if __name__ == "__main__":
    unittest.main()
