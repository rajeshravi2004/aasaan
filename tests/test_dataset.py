"""Dataset building: duplicates, test leaks, stable splits, chat format."""
import json
import tempfile
import unittest
from pathlib import Path

from aasaan import dataset
from aasaan.answer_format import SYSTEM_PROMPT


def example(qid, text, language="english", mode="explain", unit=5, plain=False):
    question = dict(id=qid, board="ncert", standard=10, subject="maths", unit=unit, unit_name="Arithmetic Progressions",
                    topic="sum of n terms", language=language, text=text, kind="numerical", marks=3,
                    answer="820", gold=[820])
    return dict(id=f"{qid}-{mode}", question=question, mode=mode, marks=3 if mode == "exam" else None,
                plain_prompt=plain, textbook="", student_answer="", student_correct=None,
                answer="**Step 1:** «10 × 82 = 820»\n**Answer:** 820", teacher="t")


class DatasetTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        rows = [
            example("a", "Find the sum of the first 20 terms of the AP 3, 7, 11, and so on."),
            example("a", "Find the sum of the first 20 terms of the AP 3, 7, 11, and so on.", mode="exam"),
            example("b", "Find the sum of the first 20 terms of the AP: 3, 7, 11, and so on."),  # near copy of a
            example("c", "A theatre has 25 seats in the first row and 2 more in each next row. How many seats?"),
            example("d", "Ram saves ₹ 135 in week one, ₹ 160 in week two and ₹ 185 in week three. Total?",
                    language="english", unit=5),
            example("e", "राम पहले सप्ताह में ₹ 135, दूसरे में ₹ 160 और तीसरे में ₹ 185 बचाता है। कुल?",
                    language="hindi", plain=True),
        ]
        (root / "gen").mkdir()
        (root / "gen" / "examples.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
        (root / "testset").mkdir()
        test_item = dict(id="ncert-maths-5.3-9", board="ncert", standard=10, subject="maths", unit=5, kind="numerical",
                         question="Savings grow: ₹ 135, ₹ 160, ₹ 185, ... Find the total after 12 weeks.",
                         answer="3270", gold=[3270], choices=None, marks=3, source="x")
        (root / "testset" / "ncert-maths.jsonl").write_text(json.dumps(test_item, ensure_ascii=False),
                                                           encoding="utf-8")
        self.stats = dataset.build([str(root / "gen")], str(root / "out"), str(root / "testset"))
        self.out = root / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def records(self):
        rows = []
        for name in ("train", "val", "test"):
            rows += [json.loads(l) for l in (self.out / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]
        return rows

    def test_drops_duplicates_and_leaks(self):
        self.assertEqual(self.stats["dropped"], {"near duplicate": 1, "matches a test question": 2})
        self.assertEqual(self.stats["leaked_test_items"], ["ncert-maths-5.3-9"])
        self.assertEqual(sorted(r["meta"]["id"] for r in self.records()), ["a-exam", "a-explain", "c-explain"])

    def test_chat_format(self):
        record = next(r for r in self.records() if r["meta"]["id"] == "a-exam")
        roles = [m["role"] for m in record["messages"]]
        self.assertEqual(roles, ["system", "user", "assistant"])
        self.assertEqual(record["messages"][0]["content"], SYSTEM_PROMPT)
        self.assertIn("mode: exam 3 marks", record["messages"][1]["content"])

    def test_split_is_by_question_and_stable(self):
        self.assertEqual(dataset.split_of("a"), dataset.split_of("a"))
        splits = [dataset.split_of(f"q{i}") for i in range(5000)]
        self.assertAlmostEqual(splits.count("train") / 5000, 0.92, delta=0.02)
        self.assertEqual(len({r["meta"]["question_id"] for r in self.records() if r["meta"]["id"].startswith("a-")}), 1)

    def test_common_small_numbers_are_not_leaks(self):
        self.assertFalse(dataset.distinctive(frozenset({1, 2, 3, 4})))
        self.assertTrue(dataset.distinctive(frozenset({135, 160, 185})))


if __name__ == "__main__":
    unittest.main()
