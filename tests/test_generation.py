"""Teacher-output parsing and task planning (no server needed)."""
import json
import unittest

from aasaan import generation as gen


def job(language="tamil", subject="maths", board="tn", standard=10):
    return next(j for j in gen.topic_jobs()
                if (j.language, j.subject, j.board, j.standard) == (language, subject, board, standard))


class PlanTopicsTest(unittest.TestCase):
    def test_every_course_and_language_gets_jobs(self):
        covered = {(j.board, j.standard, j.subject, j.language) for j in gen.topic_jobs()}
        self.assertIn(("tn", 12, "physics", "tamil"), covered)
        self.assertIn(("ncert", 11, "chemistry", "hindi"), covered)
        self.assertIn(("ncert", 12, "maths", "english"), covered)
        self.assertNotIn(("tn", 12, "science", "tamil"), covered)
        self.assertNotIn(("tn", 12, "physics", "hindi"), covered)

    def test_question_prompt_names_the_class(self):
        j = job("hindi", "physics", "ncert", 12)
        prompt = gen.question_messages(j)[1]["content"]
        self.assertIn("Class 12 Physics", prompt)
        self.assertIn("1, 2, 3, 4, 5", prompt)


class ParseQuestionsTest(unittest.TestCase):
    def test_keeps_good_items_and_drops_bad_ones(self):
        items = [
            {"question": "ஒரு கூம்பின் ஆரம் 7 செ.மீ, சாயுயரம் 25 செ.மீ. வளைபரப்பைக் காண்க.",
             "kind": "numerical", "marks": 5, "answer": "550 செ.மீ²"},
            {"question": "Find the curved surface area of a cone of radius 7 cm.",  # English in a Tamil job
             "kind": "numerical", "marks": 2, "answer": "550"},
            {"question": "சிறியது", "kind": "numerical", "marks": 2, "answer": "1"},     # too short
            {"question": "ஒரு கூம்பின் கன அளவு என்றால் என்ன? விளக்குக.", "kind": "essay",  # unknown kind
             "marks": 2, "answer": "..."},
            "not an object",
        ]
        text = "Sure! Here they are:\n```json\n" + json.dumps(items, ensure_ascii=False) + "\n```"
        questions = gen.parse_questions(job(), text)
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0].gold, [550])
        self.assertTrue(questions[0].numerical)

    def test_marks_snap_to_the_boards_values(self):
        item = {"question": "दो संख्याओं का योग 10 है और अंतर 2 है। संख्याएँ ज्ञात कीजिए।",
                "kind": "numerical", "marks": 4, "answer": "6 और 4"}
        [q] = gen.parse_questions(job("hindi", board="ncert"), json.dumps([item], ensure_ascii=False))
        self.assertIn(q.marks, (3, 5))  # NCERT has no 4-mark questions
        self.assertEqual(sorted(q.gold), [4, 6])

    def test_unparseable_output_gives_nothing(self):
        self.assertEqual(gen.parse_questions(job(), "I cannot help with that."), [])
        self.assertEqual(gen.parse_questions(job(), "[{broken json"), [])


class PlanTest(unittest.TestCase):
    def questions(self, n=400):
        return [gen.Question(f"q{i}", "tn", 10, "maths", 1, "Relations", "t", "tamil", f"கேள்வி {i}",
                             "numerical" if i % 2 else "theory", 5, "1", [1]) for i in range(n)]

    def test_mode_mix_and_rules(self):
        tasks = gen.plan_tasks(self.questions())
        modes = [t.mode for t in tasks]
        self.assertAlmostEqual(modes.count("explain") / len(tasks), gen.MODE_SHARE["explain"], delta=0.08)
        for t in tasks:
            if t.mode == "check":
                self.assertEqual(t.question.kind, "numerical")  # theory has no working to check
                self.assertIsNotNone(t.student_correct)
            if t.mode == "exam":
                self.assertEqual(t.marks, t.question.marks)
            if not t.student_correct and t.mode == "check":
                self.assertIn(t.mistake, gen.MISTAKES)

    def test_plan_is_stable_when_questions_are_added(self):
        before = {t.id: t for t in gen.plan_tasks(self.questions(100))}
        after = {t.id: t for t in gen.plan_tasks(self.questions(400))}
        for task_id, task in before.items():
            self.assertEqual(task, after[task_id])

    def test_scaled_jobs_cover_every_topic(self):
        full, trial = gen.topic_jobs(), gen.topic_jobs(scale=0.05)
        topics = {j.key.rsplit("|", 1)[0] for j in full}
        self.assertEqual(topics, {j.key.rsplit("|", 1)[0] for j in trial})
        self.assertTrue(all(j.count <= gen.MAX_PER_REQUEST for j in full))
        shards = [gen.topic_jobs(shard=i, shards=3) for i in range(3)]
        self.assertEqual(sum(map(len, shards)), len(full))


if __name__ == "__main__":
    unittest.main()
