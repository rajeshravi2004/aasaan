import unittest

from aasaan import calc, language
from aasaan.answer_format import Request, final_answer, has_structure
from aasaan.curriculum import SYLLABUS, topics


class CalcTest(unittest.TestCase):
    def test_correct_calculations(self):
        for tag in ["2 × 22/7 × 7 = 44", "3^2 + 4^2 = 25", "√(144) = 12", "π × 7² = 153.94",
                    "1,200 × 5% = 60", "sin(30°) = 0.5", "tan(45) = 1", "√200 ≈ 14", "√2 ≈ 1.414",
                    "(5 + 3) ÷ 2 = 4", "22/7 = 3.14", "100 − 37 = 63", "2(3 + 4) = 14", "2 + 2 = 4 cm"]:
            with self.subTest(tag=tag):
                self.assertTrue(calc.check_tag(tag).ok, calc.check_tag(tag))

    def test_wrong_calculations(self):
        for tag in ["2 × 22/7 × 7 = 45", "3^2 + 4^2 = 24", "π = 3.2", "12 × 12 = 124", "7/2 = 3", "√200 = 14"]:
            with self.subTest(tag=tag):
                self.assertFalse(calc.check_tag(tag).ok)

    def test_chain_and_fraction_results(self):
        self.assertTrue(calc.check_tag("6/8 = 3/4 = 0.75").ok)
        self.assertFalse(calc.check_tag("6/8 = 0.75 = 0.9").ok)

    def test_named_results_and_brackets(self):
        self.assertTrue(calc.check_tag("d = 7 - 3 = 4").ok)
        self.assertTrue(calc.check_tag("Sum = 10 × [6 + 76] = 820").ok)
        self.assertTrue(calc.check_tag("S = 20/2 × [2(3) + (20 - 1)4] = 820").ok)
        self.assertTrue(calc.check_tag("பரப்பளவு = 22/7 × 7 × 7 = 154").ok)
        self.assertFalse(calc.check_tag("Area = 22/7 × 7 × 7 = 150").ok)
        self.assertIsNone(calc.check_tag("a = 3").ok)  # just naming a value: nothing to check

    def test_refuses_anything_but_arithmetic(self):
        for tag in ["__import__('os').system('dir') = 0", "x + 2 = 5", "2 ** 999999 = 1", "1/0 = 1"]:
            with self.subTest(tag=tag):
                self.assertIsNone(calc.check_tag(tag).ok)

    def test_check_answer_reads_every_tag(self):
        text = "**Step 1:** «4 × 5 = 20» **Step 2:** «20 + 1 = 22» **Answer:** 22"
        self.assertEqual([c.ok for c in calc.check_answer(text)], [True, False])
        self.assertFalse(calc.arithmetic_ok(text))
        self.assertIsNone(calc.arithmetic_ok("no numbers here"))


class LanguageTest(unittest.TestCase):
    def test_detects_scripts_despite_maths(self):
        self.assertEqual(language.detect("**படி 1:** ஆரம் r = 7 செ.மீ. «2 × 22/7 × 7 = 44»"), "tamil")
        self.assertEqual(language.detect("**चरण 1:** त्रिज्या r = 7 cm है। «2 × 22/7 × 7 = 44»"), "hindi")
        self.assertEqual(language.detect("Find the area of a circle of radius 7 cm."), "english")
        self.assertEqual(language.detect("Bhai, ye sum kaise solve kare?"), "english")

    def test_is_in(self):
        self.assertTrue(language.is_in("**விடை:** 44 செ.மீ", "tamil"))
        self.assertFalse(language.is_in("**Answer:** 44 cm", "tamil"))


class FormatTest(unittest.TestCase):
    def test_plain_question_has_no_header(self):
        self.assertEqual(Request("What is 2 + 2?").to_prompt(), "What is 2 + 2?")

    def test_full_request(self):
        prompt = Request("Find the volume.", mode="exam", marks=5, language="tamil", board="tn",
                         textbook="Volume of a cone = (1/3)πr²h", textbook_ref="Unit 7.3").to_prompt()
        self.assertEqual(prompt.splitlines()[0], "[board: Tamil Nadu | mode: exam 5 marks | language: Tamil]")
        self.assertIn("Textbook (Unit 7.3): Volume of a cone", prompt)
        self.assertTrue(prompt.endswith("Question: Find the volume."))

    def test_final_answer_in_each_language(self):
        self.assertEqual(final_answer("**Step 1:** ...\n**Answer:** 44 cm\n**Remember:** C = 2πr"), "44 cm")
        self.assertEqual(final_answer("**விடை:** 44 செ.மீ"), "44 செ.மீ")
        self.assertEqual(final_answer("**उत्तर:** 44 cm"), "44 cm")
        self.assertIsNone(final_answer("no answer line"))

    def test_structure(self):
        self.assertTrue(has_structure("**படி 1:** x\n**விடை:** 4", "tamil"))
        self.assertFalse(has_structure("**Step 1:** x\n**Answer:** 4", "tamil"))


class GradingTest(unittest.TestCase):
    def test_numeric_answers(self):
        from aasaan.grading import numeric_correct
        self.assertTrue(numeric_correct("**Answer:** x = 3 or x = 1/2", [3, 0.5]))
        self.assertTrue(numeric_correct("**उत्तर:** x = 3, x = ½", [3, 0.5]))
        self.assertTrue(numeric_correct("**விடை:** ௫ மீ/வி²", [5]))
        self.assertTrue(numeric_correct("**Answer:** σ ≈ 2.83", [2.83]))
        self.assertFalse(numeric_correct("**Answer:** x = 3", [3, 0.5]))
        self.assertFalse(numeric_correct("**Answer:** 170", [155]))
        self.assertFalse(numeric_correct("The answer is 155.", [155]))  # no Answer line


class CurriculumTest(unittest.TestCase):
    def test_every_board_and_subject_has_topics(self):
        for key, units in SYLLABUS.items():
            with self.subTest(key=key):
                self.assertGreater(len(units), 7)
                self.assertTrue(all(unit.topics for unit in units))
        self.assertEqual(len(SYLLABUS[("tn", "maths")]), 8)
        self.assertEqual(len(SYLLABUS[("ncert", "maths")]), 14)
        self.assertEqual(len(SYLLABUS[("ncert", "science")]), 13)
        self.assertGreater(len(topics("tn", "science")), 150)


if __name__ == "__main__":
    unittest.main()
