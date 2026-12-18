# %% [markdown]
# # Aasaan pilot: choose the teacher and student models
#
# Runs four open models on 22 hand-written questions (16 from Class 10, 6 from Class 11 and 12 Maths,
# Physics and Chemistry; Tamil, Hindi, English, Hinglish; explain, exam and check modes) and measures:
# - **accuracy** on the 18 questions with a known numerical answer,
# - **arithmetic** inside «» calculations (checked by code),
# - **language** (is the answer in the student's language?) and **format**,
# - **speed** with several requests in parallel, and tokens used per language.
#
# Teachers (write training data) get the full style guide; students (to be fine-tuned) get only
# the short system prompt they will see after training.
#
# **Google Colab (free):** Runtime → Change runtime type → **T4 GPU** → Save, then
# Runtime → **Run all**, and allow access to Google Drive when asked. Results are saved in
# `My Drive/aasaan/pilot/`. Keep the tab open. If the session stops, run all again: models
# already done are skipped.
#
# **Kaggle:** Accelerator = GPU T4 x2, Internet = on. About 1 hour. Results in `/kaggle/working`.

# %%
USE_DRIVE = True  # Colab only: save results to Google Drive so a disconnect loses nothing

# %%
!nvidia-smi --query-gpu=name,memory.total --format=csv

# %% embed aasaan

# %%
import json, os, time
from huggingface_hub import hf_hub_download

from aasaan import pilot, runtime
from aasaan.serving import Server, get_llama_server

WORK = runtime.work_dir("pilot", USE_DRIVE)
GPUS = runtime.gpu_count()
PARALLEL = 8 if GPUS >= 2 else 4
MODELS_DIR = "/tmp/models"
print(f"{runtime.platform()}, {GPUS} GPU(s), results in {WORK}")

# Smallest first, so the most results are saved early if a free session ends.
MODELS = [
    dict(name="qwen3.5-4b", role="student", repo="unsloth/Qwen3.5-4B-GGUF", file="Qwen3.5-4B-Q4_K_M.gguf"),
    dict(name="gemma-4-e4b", role="student", repo="google/gemma-4-E4B-it-qat-q4_0-gguf",
         file="gemma-4-E4B_q4_0-it.gguf"),
    dict(name="gemma-4-26b-a4b", role="teacher", repo="google/gemma-4-26B-A4B-it-qat-q4_0-gguf",
         file="gemma-4-26B_q4_0-it.gguf"),
    dict(name="qwen3.6-35b-a3b", role="teacher", repo="unsloth/Qwen3.6-35B-A3B-GGUF",
         file="Qwen3.6-35B-A3B-UD-Q4_K_M.gguf"),
]

# %%
start = time.time()
LLAMA_SERVER = get_llama_server()
print(f"llama-server ready in {(time.time() - start) / 60:.1f} min")


# %%
def run_model(spec):
    path = hf_hub_download(spec["repo"], spec["file"], local_dir=MODELS_DIR)
    server = Server(LLAMA_SERVER, path, parallel=PARALLEL, log_path=f"{WORK}/server-{spec['name']}.log")
    started = time.time()
    try:
        server.start(timeout=1800)
        rows, summary = pilot.run(server, spec["name"], spec["role"])
    finally:
        server.stop()
        os.remove(path)  # free disk for the next model
    summary["minutes"] = round((time.time() - started) / 60, 1)
    summary["gpus"] = GPUS
    return rows, summary


# %%
SUMMARY = f"{WORK}/pilot_summary.jsonl"
done = {s["model"] for s in runtime.read_jsonl(SUMMARY) if "failed" not in s}
for spec in MODELS:
    if spec["name"] in done:
        print(f"{spec['name']}: already done, skipped")
        continue
    print(f"\n=== {spec['name']} ({spec['role']}) ===", flush=True)
    try:
        rows, summary = run_model(spec)
    except Exception as exc:  # keep going: one failing model should not lose the others
        print("FAILED:", exc)
        runtime.append_jsonl(SUMMARY, [dict(model=spec["name"], role=spec["role"], failed=str(exc)[:2000])])
        continue
    runtime.append_jsonl(f"{WORK}/pilot_results.jsonl", rows)
    runtime.append_jsonl(SUMMARY, [summary])
    print(json.dumps(summary, indent=1, ensure_ascii=False))

# %%
for summary in {s["model"]: s for s in runtime.read_jsonl(SUMMARY)}.values():  # the latest per model
    print(json.dumps(summary, ensure_ascii=False))
print("\nDone. Send these files from", WORK, ": pilot_summary.jsonl, pilot_results.jsonl")
