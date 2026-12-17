# Aasaan

Aasaan (ஆசான், "teacher") is an **offline Class 10 tutor for Maths and Science** that explains textbook questions step by step **in Tamil, Hindi or English**.
- It is built for students who have no tutor and no reliable internet.
- It runs on a laptop, and as a model file in free Android chat apps.

> Status: **in development.** Foundations and the model-selection pilot are built. No results yet.

## What it does
| Mode | The student gives | Aasaan returns |
|---|---|---|
| **Explain** | Any question, typed in Tamil, Hindi, English or Tanglish/Hinglish | Step-by-step explanation in the student's language, ending with the answer and one key idea to remember |
| **Exam** | A question plus its marks (e.g. 5 marks) | The answer as it should be written in the board exam for those marks |
| **Check my work** | A question plus the student's own working | Which step is wrong and why, then the correct working |

- **Boards covered:** Tamil Nadu State Board (Tamil and English medium) and NCERT (Hindi and English medium; used by CBSE, UP and other boards).
- **Subjects:** Class 10 Maths and Science.

## Design choices
- **Arithmetic is checked by code, not trusted.** Aasaan writes every calculation as `«2 × 22/7 × 7 = 44»`. A safe evaluator ([aasaan/calc.py](aasaan/calc.py)) recomputes each one:
  - The app marks each step as verified or wrong.
  - The training-data pipeline drops teacher answers with arithmetic mistakes.
  - Rounding rules match Class 10 practice: `22/7 = 3.14` is accepted, `7/2 = 3` is not, and `√200 ≈ 14` is accepted only because `≈` marks it as approximate.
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

  The base model, the fine-tuned model and the large teacher model are compared on held-out questions.

## Pipeline
| Step | Where | What |
|---|---|---|
| 1. Pilot | Kaggle T4 x2 ([notebooks/01_pilot.ipynb](notebooks/01_pilot.ipynb)) | 2 teacher candidates (Gemma 4 26B-A4B, Qwen3.6-35B-A3B) and 2 student candidates (Qwen3.5-4B, Gemma 4 E4B) answer 16 hand-written questions; measures accuracy, arithmetic, language, format and speed |
| 2. Generate | Kaggle | The teacher writes exam-style questions per syllabus topic and step-by-step answers. Answers are kept only if their arithmetic checks out and two independent solutions agree |
| 3. Train | Kaggle | QLoRA fine-tune of the student; export to GGUF |
| 4. Evaluate | Kaggle + local | Base vs fine-tuned vs teacher on held-out questions |
| 5. App | Laptop | Local web app with llama.cpp, textbook search and calculation checks |

All models are open (Apache-2.0) and run with llama.cpp: on Kaggle's T4 GPUs for generation, and on laptops and phones for the tutor.

## Code layout
```
aasaan/
  curriculum.py      Class 10 syllabus: boards, units and topics (names only)
  answer_format.py   input/output contract shared by data, training, evaluation and the app
  calc.py            safe checker for «expression = result» calculations
  language.py        which script an answer is written in (Tamil / Devanagari / Latin)
  grading.py         exact grading of numerical final answers
  teacher_prompts.py style guide for the teacher model
  serving.py         llama-server wrapper (Kaggle and local)
  pilot.py           hand-written pilot questions and the pilot run
notebooks/
  src/*.py           readable notebook sources ("# %%" cells)
  build.py           builds the .ipynb files, embedding the aasaan package
tests/               unit tests, plus an end-to-end test against a fake llama-server
```

## Run the tests
```
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python -m unittest discover -s tests -t .
python notebooks/build.py        # rebuild notebooks after changing aasaan/
```

## Sources
- Syllabus structure: Tamil Nadu Textbook and Educational Services Corporation ([tntextbooks.in](https://www.tntextbooks.in)) and NCERT ([ncert.nic.in](https://ncert.nic.in/textbook.php)). Textbook PDFs are downloaded locally for reference and evaluation only. They are not included in this repository or in any released dataset.
