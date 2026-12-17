"""Numeric grading rules: powers of ten, honest rounding, sign conventions."""
import unittest

from aasaan.grading import numbers_in, numeric_correct


def answer(text):
    return "**Answer:** " + text


class GradingTest(unittest.TestCase):
    def test_powers_of_ten(self):
        values = [v for v, _ in numbers_in("2 × 10⁸ m s⁻¹, 1.6 x 10^-19 C, [H⁺] = 10⁻²")]
        self.assertEqual(len(values), 3)
        for got, want in zip(values, (2e8, 1.6e-19, 1e-2)):
            self.assertAlmostEqual(got / want, 1.0)
        self.assertTrue(numeric_correct(answer("2 × 10⁸ m/s"), [2e8]))
        self.assertFalse(numeric_correct(answer("2 m/s"), [2e8]))
        self.assertFalse(numeric_correct(answer("0 C"), [1.602e-19]))

    def test_rounding_needs_two_significant_figures(self):
        self.assertTrue(numeric_correct(answer("16.7 cm"), [50 / 3]))
        self.assertTrue(numeric_correct(answer("0.017"), [0.0167]))
        self.assertFalse(numeric_correct(answer("0.01"), [0.0167]))
        self.assertFalse(numeric_correct(answer("0.2 A"), [0.24]))
        self.assertFalse(numeric_correct(answer("3"), [3.4]))
        self.assertFalse(numeric_correct(answer("1/2"), [0.9]))  # fractions are exact values

    def test_every_gold_number_is_needed(self):
        self.assertTrue(numeric_correct(answer("5/17, 8/17, 13/17"), [5 / 17, 8 / 17, 13 / 17]))
        self.assertFalse(numeric_correct(answer("13/17"), [5 / 17, 8 / 17, 13 / 17]))

    def test_sign_convention(self):
        self.assertFalse(numeric_correct(answer("v = −30 cm"), [30]))
        self.assertTrue(numeric_correct(answer("v = −30 cm"), [30], ignore_sign=True))


if __name__ == "__main__":
    unittest.main()
