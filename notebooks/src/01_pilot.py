# %% [markdown]
# # Aasaan pilot: choose the teacher and student models
#
# Runs four open models on 16 hand-written Class 10 questions (Tamil, Hindi, English, Hinglish;
# explain, exam and check modes) and measures:
# - **accuracy** on the 10 questions with a known numerical answer,
# - **arithmetic** inside «» calculations (checked by code),
# - **language** (is the answer in the student's language?) and **format**,
# - **speed** with 8 requests in parallel, and tokens used per language.
#
# Teachers (write training data) get the full style guide; students (to be fine-tuned) get only
# the short system prompt they will see after training.
#
# **Settings:** Accelerator = GPU T4 x2, Internet = on. Runtime about 1 hour.
# Output: `/kaggle/working/pilot_results.jsonl` and `pilot_summary.json`.

# %%
!nvidia-smi --query-gpu=name,memory.total --format=csv

# %% embed aasaan

# %%
import json, os, time
from huggingface_hub import hf_hub_download

from aasaan import pilot
from aasaan.serving import Server, build_llama_cpp

WORK = "/kaggle/working"
MODELS_DIR = "/tmp/models"
MODELS = [
    dict(name="gemma-4-26b-a4b", role="teacher", repo="google/gemma-4-26B-A4B-it-qat-q4_0-gguf",
         file="gemma-4-26B_q4_0-it.gguf"),
    dict(name="qwen3.6-35b-a3b", role="teacher", repo="unsloth/Qwen3.6-35B-A3B-GGUF",
         file="Qwen3.6-35B-A3B-UD-Q4_K_M.gguf"),
    dict(name="qwen3.5-4b", role="student", repo="unsloth/Qwen3.5-4B-GGUF", file="Qwen3.5-4B-Q4_K_M.gguf"),
    dict(name="gemma-4-e4b", role="student", repo="google/gemma-4-E4B-it-qat-q4_0-gguf",
         file="gemma-4-E4B_q4_0-it.gguf"),
]

# %%
start = time.time()
LLAMA_SERVER = build_llama_cpp()
print(f"llama-server built in {(time.time() - start) / 60:.1f} min")


# %%
def run_model(spec):
    path = hf_hub_download(spec["repo"], spec["file"], local_dir=MODELS_DIR)
    server = Server(LLAMA_SERVER, path, parallel=8, log_path=f"{WORK}/server-{spec['name']}.log")
    started = time.time()
    server.start()
    try:
        rows, summary = pilot.run(server, spec["name"], spec["role"])
    finally:
        server.stop()
        os.remove(path)  # free disk for the next model
    summary["load_seconds"] = round(time.time() - started)
    return rows, summary


# %%
all_rows, summaries = [], []
for spec in MODELS:
    print(f"\n=== {spec['name']} ({spec['role']}) ===", flush=True)
    try:
        rows, summary = run_model(spec)
    except Exception as exc:  # keep going: one failing model should not lose the others
        print("FAILED:", exc)
        summaries.append(dict(model=spec["name"], role=spec["role"], failed=str(exc)[:2000]))
        continue
    all_rows += rows
    summaries.append(summary)
    print(json.dumps(summary, indent=1))
    with open(f"{WORK}/pilot_results.jsonl", "a", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


# %%
json.dump(summaries, open(f"{WORK}/pilot_summary.json", "w"), indent=1)
for summary in summaries:
    print(json.dumps(summary, ensure_ascii=False))
