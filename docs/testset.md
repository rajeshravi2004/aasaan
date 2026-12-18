# Real-exam test set

Questions taken from the textbook exercises, with the textbook's own answers, used only to
evaluate the tutor. These are copyrighted textbook text: the files live in
`data/private/testset/` (gitignored) and are never published or used for training.

The generated training data must not contain them. `dataset.py` checks for overlap.

## Files

One JSON-lines file per book:
- Class 10: `tn-maths.jsonl`, `tn-science.jsonl`, `ncert-maths.jsonl`, `ncert-science.jsonl`
- Class 11 and 12: `<board>-<class>-<subject>.jsonl`, for example `tn-12-physics.jsonl` (12 files)

## Record

```json
{
  "id": "ncert-maths-5.1-2-iii",
  "board": "ncert",
  "standard": 10,
  "subject": "maths",
  "unit": 5,
  "source": "Exercise 5.1, Q2 (iii), answers appendix p. 252",
  "kind": "numerical",
  "question": "Find the 10th term of the AP 2, 7, 12, ...",
  "choices": null,
  "answer": "47",
  "gold": [47],
  "marks": 2
}
```

Fields:
- `board`: `tn` or `ncert`.
- `standard`: the class, `10`, `11` or `12`.
- `subject`: `maths` or `science` for Class 10; `maths`, `physics` or `chemistry` for Class 11 and 12.
- `unit`: the unit or chapter number. It matches `aasaan/curriculum.py`.
- `kind`:
  - `numerical`: graded automatically with `gold`.
  - `mcq`: graded by `answer`, the letter of the correct choice.
  - `theory`: graded by a judge model against `answer`.
- `question`: the complete question as a student would read it. It includes any data the question needs, such as the AP or the measurements. Maths is written in plain Unicode (x², √3, π, ½, 3/5, θ, ×, ÷), with no LaTeX. A question that depends on a figure is excluded unless the figure's data is fully stated in words.
- `choices`: only for `mcq`, as a list of 4 strings without their letters.
- `answer`: the textbook's official answer, cleaned up. For `mcq`, the letter `a` to `d`. For `theory`, the key points from the book's own text in that chapter.
- `gold`: for `numerical` only. It lists every number the final answer must contain, without units: `[3, 0.5]` for roots 3 and ½, and `[50, 20]` for two ages. It must satisfy `aasaan.grading.numeric_correct("**Answer:** " + answer, gold)`.
- `sign_free` (optional, numerical only): `true` when the sign is only a convention. For example, an optical distance can be written "30 cm in front of the mirror" or "v = −30 cm"; both match a gold of 30.
- Powers of ten are read as numbers: "2 × 10⁸" matches a gold of `2e8`.
- Exact forms with π or √ are read as their value: "3π/4" matches a gold of `2.3562`, "2√3" matches `3.4641`. Gold is always the decimal.
- A minus sign followed by a space still counts as a sign: "2 − 7i" matches a gold of `[2, -7]`.
- A numerical answer matches when it is within 1% of the gold value, or is the gold value rounded to the digits shown with at least 2 significant figures.
- `marks`: the board's mark value if the book states it, otherwise the best estimate. Class 10: TN Maths 1/2/5/8, TN Science 1/2/4/7, NCERT 1/2/3/5. Class 11 and 12: TN 1/2/3/5, NCERT 1/2/3/4/5.
