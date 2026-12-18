# %% [markdown]
# # Aasaan: evaluate on real exam questions
#
# The test set is exercise questions from the TN and NCERT textbooks, with the books'
# answers (private; see docs/testset.md). Each is asked in English and in the board's other
# language (Tamil for TN, Hindi for NCERT). The translations are made by the teacher and kept
# only when every number is unchanged.
#
# Models compared, all with Aasaan's short student prompt:
# - the base 4B model (before fine-tuning)
# - Aasaan (the fine-tuned GGUF from notebook 03)
# - the teacher (an upper bound)
#
# Grading:
# - numerical and MCQ answers are graded exactly;
# - theory answers are scored by the teacher against the book's key points.
#
# **Settings:** Accelerator = GPU T4 x2, Internet = on.
#
# **Inputs:**
# - the private test-set dataset (`TESTSET`);
# - notebook 03's output (`FINETUNED`);
# - optionally a previous run's `translations.jsonl` (`PREVIOUS_TRANSLATIONS`), so the
#   comparison uses identical questions.

# %%
TESTSET = "/kaggle/input/aasaan-testset"
FINETUNED = "/kaggle/input/aasaan-train-output/aasaan-qwen3.5-4b-Q4_K_M.gguf"
BASE = dict(repo="unsloth/Qwen3.5-4B-GGUF", file="Qwen3.5-4B-Q4_K_M.gguf")
TEACHER = dict(repo="google/gemma-4-26B-A4B-it-qat-q4_0-gguf", file="gemma-4-26B_q4_0-it.gguf")
PREVIOUS_TRANSLATIONS = ""
INCLUDE_TEACHER = True

# %%
!nvidia-smi --query-gpu=name,memory.total --format=csv

# %% embed aasaan

# %%
import glob, json, os
from huggingface_hub import hf_hub_download
from aasaan import evaluate
from aasaan.serving import Server, build_llama_cpp

OUT = "/kaggle/working"
testset = [json.loads(line) for path in sorted(glob.glob(f"{TESTSET}/*.jsonl"))
           for line in open(path, encoding="utf-8") if line.strip()]
print(len(testset), "test items")
LLAMA_SERVER = build_llama_cpp()

def serve(path):
    return Server(LLAMA_SERVER, path, parallel=8, log_path=f"{OUT}/server.log").start()

def save_jsonl(rows, path):
    with open(path, "w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")

teacher_path = hf_hub_download(TEACHER["repo"], TEACHER["file"], local_dir="/tmp/models")

# %% [markdown]
# ## 1. Translations and teacher answers

# %%
teacher = serve(teacher_path)
try:
    if PREVIOUS_TRANSLATIONS:
        translations = [json.loads(line) for line in open(PREVIOUS_TRANSLATIONS, encoding="utf-8")]
    else:
        translations, dropped = evaluate.translate_all(teacher, testset)
        print(f"kept {len(translations)} translations, dropped {dropped} (numbers changed or bad output)")
    save_jsonl(translations, f"{OUT}/translations.jsonl")
    items = evaluate.eval_items(testset, translations)
    rows = evaluate.answer_all(teacher, items, "teacher") if INCLUDE_TEACHER else []
finally:
    teacher.stop()

# %% [markdown]
# ## 2. Base and fine-tuned student

# %%
base_path = hf_hub_download(BASE["repo"], BASE["file"], local_dir="/tmp/models")
for name, path in (("base", base_path), ("aasaan", FINETUNED)):
    server = serve(path)
    try:
        rows += evaluate.answer_all(server, items, name)
    finally:
        server.stop()
    print(name, "done")

# %% [markdown]
# ## 3. Judge the theory answers, then report

# %%
teacher = serve(teacher_path)
try:
    evaluate.judge_all(teacher, rows, items)
finally:
    teacher.stop()
save_jsonl(rows, f"{OUT}/eval_rows.jsonl")

report = {}
for model in dict.fromkeys(r["model"] for r in rows):
    report[model] = evaluate.summarize([r for r in rows if r["model"] == model])
json.dump(report, open(f"{OUT}/eval_summary.json", "w"), indent=1, ensure_ascii=False)

import pandas as pd
table = pd.DataFrame({m: {k: v["correct"] for k, v in s["accuracy"].items()} for m, s in report.items()})
print(table.to_string())
print(pd.DataFrame({m: {k: v["correct"] for k, v in s["by_course"].items()} for m, s in report.items()}).to_string())
print(pd.DataFrame({m: {k: s[k] for k in ("in_language", "structured", "arithmetic_ok", "has_answer")}
                    for m, s in report.items()}).to_string())
