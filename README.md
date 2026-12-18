# Aasaan

Aasaan (ஆசான், "teacher") is an **offline tutor for Class 10 Maths and Science, and Class 11 and 12 Maths, Physics and Chemistry**. It explains textbook questions step by step **in Tamil, Hindi or English**.
- It is built for students who have no tutor and no reliable internet.
- It runs on a laptop, and as a model file in free Android chat apps.

> Status: **in development.** The whole pipeline is built and tested locally against a fake model server: pilot, data generation, training, evaluation and the laptop app. The student model has been chosen in the pilot; the teacher has not been tested and nothing has been trained yet. The app runs today with the base model (Qwen3.5-4B, not yet fine-tuned).

**Try it online: [aasaan-five.vercel.app](https://aasaan-five.vercel.app)**. The example questions replay answers recorded from Qwen3.5-4B on a laptop. Any other question is answered by a small model, Qwen3.5-0.8B (533 MB), that runs inside the browser with [wllama](https://github.com/ngxson/wllama). Neither has been fine-tuned for Aasaan yet. The 0.8B model got 25 of 30 hand-written numerical questions right ([demo/score_browser_model.py](demo/score_browser_model.py)), is weak at explaining theory, and answers in English only: the base models' Tamil still uses the wrong textbook terms, which the fine-tuning is meant to fix. For the full app, [run it on a laptop](#use-it-on-a-laptop).

| An answer from the small model | Start page in dark mode |
|---|---|
| ![Aasaan answering a speed question on a ruled notebook page](docs/screenshots/answer.png) | ![The notebook start page in the blackboard-style dark theme](docs/screenshots/welcome-dark.png) |

| Start page | On a phone |
|---|---|
| ![Start page with example questions](docs/screenshots/welcome.png) | ![The start page on a phone](docs/screenshots/phone.png) |

## What it does
| Mode | The student gives | Aasaan returns |
|---|---|---|
| **Explain** | Any question, typed in Tamil, Hindi, English or Tanglish/Hinglish | Step-by-step explanation in the student's language, ending with the answer and one key idea to remember |
| **Exam** | A question plus its marks (e.g. 5 marks) | The answer as it should be written in the board exam for those marks |
| **Check my work** | A question plus the student's own working | Which step is wrong and why, then the correct working |

- **Boards covered:** Tamil Nadu State Board (Tamil and English medium) and NCERT (Hindi and English medium; used by CBSE, UP and other boards).
- **Classes and subjects:** Class 10 Maths and Science; Class 11 and 12 Maths, Physics and Chemistry.
- **Textbook search:** all 16 books (both boards, every class and subject), from the English-medium PDFs.

## Design choices
- **Arithmetic is checked by code, not trusted.** Aasaan writes every calculation as `«2 × 22/7 × 7 = 44»`. A safe evaluator ([aasaan/calc.py](aasaan/calc.py)) recomputes each one:
  - The app marks each step as verified or wrong.
  - The training-data pipeline drops teacher answers with arithmetic mistakes.
  - Rounding rules match school practice: `22/7 = 3.14` is accepted, `7/2 = 3` is not, and `√200 ≈ 14` is accepted only because `≈` marks it as approximate.
  - Class 11 and 12 notation is understood: angles with π are radians (`sin(π/6) = 0.5`), factorials (`5! = 120`), `e`, `ln`, and powers of ten (`1.6 × 10⁻¹⁹ × 2 = 3.2 × 10⁻¹⁹`).
- **Small model, trained to explain like a teacher.** A ~4B open model is fine-tuned on step-by-step answers written by a large open "teacher" model, then quantized so it runs offline.
- **Textbook-grounded, without copying textbooks.**
  - The app can look up the relevant section of the student's own textbook PDF and cite it.
  - The Tamil- and Hindi-medium PDFs use legacy font encodings, so their text extracts as garbage. Aasaan therefore searches the clean English-medium edition, which has the same unit and section numbers, and answers in Tamil or Hindi.
  - No textbook text is redistributed. Training questions are written by the teacher model from the syllabus topics in [aasaan/curriculum.py](aasaan/curriculum.py).
- **Measured honestly.** For each model:
  - Exact final-answer accuracy on numerical questions.
  - Arithmetic correctness.
  - Answer-language accuracy.
  - Answer format.
  - A judge's rubric score for theory answers.

  The base model, the fine-tuned model and the large teacher model are compared on **real exam questions** taken from the textbooks' own exercises, graded against the books' answers ([docs/testset.md](docs/testset.md)).
  - Each question is asked in English and in Tamil or Hindi.
  - A translation is used only if every number in it is unchanged.
  - The test set is kept private and is checked for overlap with the training data.

## Pipeline
| Step | Where | What |
|---|---|---|
| 1. Pilot | Colab T4 or Kaggle T4 x2 ([notebooks/01_pilot.ipynb](notebooks/01_pilot.ipynb)) | 2 teacher candidates (Gemma 4 26B-A4B, Qwen3.6-35B-A3B) and 2 student candidates (Qwen3.5-4B, Gemma 4 E4B) answer 22 hand-written questions from Classes 10 to 12; measures accuracy, arithmetic, language, format and speed |
| 2. Generate | Colab or Kaggle ([notebooks/02_generate.ipynb](notebooks/02_generate.ipynb)) | The teacher writes about 13,500 exam-style questions across every syllabus topic: about 4,900 for Class 10 (weighted towards Tamil and Hindi) and 8,600 for Class 11 and 12 (equal in the three languages). It answers each in explain, exam or check mode. Answers are kept only if their arithmetic checks out, the final answer matches the one written with the question, the language and format are right, and check-mode verdicts match the planted mistake. The run resumes across sessions |
| 3. Dataset | Laptop (`python -m aasaan.dataset`) | Builds the student chats, removes near-duplicates and anything matching a test question, and splits by question |
| 4. Train | Kaggle ([notebooks/03_train.ipynb](notebooks/03_train.ipynb)) | Unsloth LoRA (16-bit for Qwen3.5, QLoRA for Gemma 4). Checks that the training text matches the inference prompt, exports a Q4_K_M GGUF and runs a smoke test |
| 5. Evaluate | Kaggle ([notebooks/04_evaluate.ipynb](notebooks/04_evaluate.ipynb)) | Base vs fine-tuned vs teacher on the real-exam test set |
| 6. App | Laptop (`python -m aasaan.app`) | Local web app: textbook search, streamed answers, a tick or cross on every calculation |

### Pilot results: the student (2026-12-18, Colab T4)

Both candidates answered 22 questions with only the short prompt, before any training.

| | Gemma 4 E4B | Qwen3.5-4B |
|---|---|---|
| Numerical answers right (format ignored) | **18/18** | 17/18 |
| In the student's language | 18/22 | **22/22** |
| In our answer format | 8/22 | 5/22 |
| Tokens per 100 Tamil characters (fewer is faster) | **38** | 52 |
| Speed, one student at a time | **28 tokens/s** | 24 tokens/s |

**Chosen: Gemma 4 E4B.** Its one clear weakness, answering four English questions in Tamil or Hindi, is what training teaches. The set is small, so 18 against 17 is not a real difference; the Tamil wording and token cost decided it. The two teacher candidates have not been tested yet: the free GPU time ran out.

All models are open (Apache-2.0) and run with llama.cpp: on Kaggle's T4 GPUs for generation, and on laptops and phones for the tutor.

## Code layout
```
aasaan/
  curriculum.py      syllabus per board, class and subject: units and topics (names only)
  answer_format.py   input/output contract shared by data, training, evaluation and the app
  calc.py            safe checker for «expression = result» calculations
  language.py        which script an answer is written in (Tamil / Devanagari / Latin)
  grading.py         exact grading of numerical final answers
  teacher_prompts.py style guide for the teacher model
  serving.py         llama-server wrapper (Colab, Kaggle and local)
  runtime.py         Colab or Kaggle, results folder (Google Drive on Colab), resume
  pilot.py           hand-written pilot questions and the pilot run
  generation.py      teacher prompts and acceptance checks for training data
  pipeline.py        resumable, time-limited generation runner
  dataset.py         training files: dedupe, test-leak check, split
  training.py        per-student fine-tuning recipes and chat-format checks
  evaluate.py        real-exam evaluation: translation, grading, judge
  textbook.py        BM25 search over the English-medium textbooks
  app.py, static/    the local web app
demo/
  record.py          records real answers from a running app for the online demo
  build.py           builds the static demo page (site/index.html) from them
  recorded.json      the recorded answers (textbook passages kept as references only)
notebooks/
  src/*.py           readable notebook sources ("# %%" cells)
  build.py           builds the .ipynb files, embedding the aasaan package
tests/               unit tests, plus an end-to-end test against a fake llama-server
```

## Use it on a laptop
1. Get a GGUF model and [llama.cpp](https://github.com/ggml-org/llama.cpp)'s `llama-server`.
2. Optional: put the English-medium textbook PDFs in `data/raw/textbooks/` and run `python -m aasaan.textbook build`. The file names are listed in `SOURCES` in [aasaan/textbook.py](aasaan/textbook.py): Tamil Nadu books from tntextbooks.in (Class 11 and 12 come in two volumes), NCERT chapter zips from ncert.nic.in, unzipped into folders.
3. Start the app:
   ```
   llama-server -m aasaan-qwen3.5-4b-Q4_K_M.gguf --jinja --port 8080
   python -m aasaan.app
   ```
   If those ports are taken, pick others: `llama-server ... --port 8090` and
   `python -m aasaan.app --port 8770 --llm http://127.0.0.1:8090`.
4. Open http://127.0.0.1:8000. Nothing leaves the computer.

Each answer is written on a notebook page: calculations are re-checked (✓ / ✗), the final answer is
underlined, and the textbook page used is linked below it. Under every answer, "Learn next" offers
related things to ask (from the model), a similar practice question, and the same question as an
exam answer; follow-ups carry the last two questions and answers. The conversation is kept in the
browser until "New chat". Until the fine-tuned model exists, the base Qwen3.5-4B GGUF works too;
the page turns its LaTeX into plain text.

## Run the tests
```
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -t .
python notebooks/build.py        # rebuild notebooks after changing aasaan/
```

## Sources
- Syllabus structure: Tamil Nadu Textbook and Educational Services Corporation ([tntextbooks.in](https://www.tntextbooks.in)) and NCERT ([ncert.nic.in](https://ncert.nic.in/textbook.php)). Textbook PDFs are downloaded locally for reference and evaluation only. They are not included in this repository or in any released dataset.

## License
Apache-2.0 for the code ([LICENSE](LICENSE)). Textbooks remain the property of their publishers and are not included.
