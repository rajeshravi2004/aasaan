import assert from "node:assert/strict";
import test from "node:test";
import { evaluate, tagCalculations } from "./calc.js";

const only = (text) => tagCalculations(text).checks.map((c) => c.ok);

test("evaluates school arithmetic", () => {
  for (const [text, value] of [["4 + 8 × 2", 20], ["20/2 × (6 + 19 × 4)", 820], ["2(3 + 4)", 14], ["5² − 3²", 16], ["−5 + 3", -2],
    ["√(16) + 1", 5], ["2^3", 8], ["1,000 ÷ 4", 250], ["10⁻³", 0.001], ["2 × 3²", 18], ["-2²", -4]]) assert.ok(Math.abs(evaluate(text) - value) < 1e-9, text);
  for (const text of ["2x + 1", "4 8", "", "(3", "alert(1)", "1/0"]) assert.equal(evaluate(text), null, text);
});

test("marks right and wrong calculations in ordinary text", () => {
  assert.equal(tagCalculations("The sum is 4 + 8 = 12.").text, "The sum is «4 + 8 = 12».");
  assert.deepEqual(only("2. Add them: 4 + 8 = 13 cm"), [false]);
  assert.deepEqual(only("S₂₀ = 20/2 × (6 + 76) = 10 × 82 = 820"), [true]);
  assert.deepEqual(only("22/7 = 3.14 and 7/2 = 3 and √200 ≈ 14.1"), [true, false, true]);
  assert.deepEqual(only("S₂₀ = 20/2 [2(3) + (20 - 1) × 4] = 820"), [true]);
  assert.deepEqual(only("I = 10 / 10 = 1 A"), [true]);
  assert.equal(tagCalculations("4 + 8 = 13").checks[0].note, "should be 12");
});

test("leaves algebra alone", () => {
  for (const text of ["x² − 5 + 6 = 0", "2x + 3 = 7", "0 = 400 + 20s", "10 + 5 = 3x", "x + 3 × 2 = 10", "a = 2, d = 3", "404 = 4", "15 + 5 = 4 x",
    "v² = 20² + 2 × 10 × s", "T₁₀ = 5", "404 ÷ 96 = 4 with remainder 20", "∫_0¹ = (1³ + 1²) − 0 = 2"]) assert.deepEqual(only(text), [], text);
});
