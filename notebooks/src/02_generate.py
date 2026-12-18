# %% [markdown]
# # Aasaan: teacher writes the training data
#
# The teacher model (chosen in the pilot) writes questions for every syllabus topic of Class 10 Maths
# and Science and Class 11 and 12 Maths, Physics and Chemistry, in Tamil, Hindi and English, then
# answers each one in explain, exam or check mode. Code checks every answer:
# - every «» calculation is recomputed,
# - numerical final answers must match the answer written with the question,
# - the answer must be in the right language and format,
# - check-mode verdicts must match the planted mistake.
#
# Rejected answers get one retry, then are kept aside with the reasons.
#
# **Google Colab (free):** Runtime → Change runtime type → **T4 GPU** → Save, then
# Runtime → **Run all**, and allow access to Google Drive when asked. Everything is saved in
# `My Drive/aasaan/generated/` as it is written. This needs many sessions: each time one stops,
# run all again and it continues where it stopped.
#
# **Kaggle:** Accelerator = GPU T4 x2, Internet = on. The notebook stops itself before the
# 12-hour limit. To continue, attach this notebook's output as an input dataset, set `PREVIOUS`
# below to its folder, and run again.
#
# **First run:** use `02_generate_trial.ipynb` (the same notebook with `TRIAL_REQUESTS = 5`), a quick check
# that saves to `My Drive/aasaan/trial/`.
# Output: questions, extras, examples, rejected, summary.

# %%
USE_DRIVE = True     # Colab only: save to Google Drive so a disconnect loses nothing
TEACHER = dict(name="gemma-4-26b-a4b", repo="google/gemma-4-26B-A4B-it-qat-q4_0-gguf",
               file="gemma-4-26B_q4_0-it.gguf")
SCALE = 1.0          # 1.0 = about 13,500 questions (4,900 Class 10, 8,600 Class 11-12); e.g. 0.1 for a trial
TRIAL_REQUESTS = 0   # >0: only this many question requests (a quick end-to-end check)
SHARD, SHARDS = 0, 1
PREVIOUS = ""        # Kaggle only, e.g. "/kaggle/input/aasaan-generated-part-1/generated"
TIME_LIMIT_HOURS = 10.5

# %%
!nvidia-smi --query-gpu=name,memory.total --format=csv

# %% embed aasaan

# %%
import json, os, random, shutil, time
from huggingface_hub import hf_hub_download

from aasaan import generation as gen, runtime
from aasaan.pipeline import Generator
from aasaan.serving import Server, get_llama_server

WORK = runtime.work_dir("" if not TRIAL_REQUESTS else "trial", USE_DRIVE)
OUT = f"{WORK}/generated"
PARALLEL = 8 if runtime.gpu_count() >= 2 else 4
print(f"{runtime.platform()}, {runtime.gpu_count()} GPU(s), results in {OUT}")
if PREVIOUS and not os.path.exists(OUT):
    shutil.copytree(PREVIOUS, OUT)
    print("continuing from", PREVIOUS)

started = time.time()
LLAMA_SERVER = get_llama_server()
model_path = hf_hub_download(TEACHER["repo"], TEACHER["file"], local_dir="/tmp/models")
server = Server(LLAMA_SERVER, model_path, parallel=PARALLEL, log_path=f"{WORK}/server.log").start(timeout=1800)
print(f"teacher ready after {(time.time() - started) / 60:.1f} min")

# %%
jobs = gen.topic_jobs(scale=SCALE, shard=SHARD, shards=SHARDS)
if TRIAL_REQUESTS:
    jobs = random.Random(0).sample(jobs, TRIAL_REQUESTS)
generator = Generator(server, OUT, teacher=TEACHER["name"],
                      time_limit_hours=TIME_LIMIT_HOURS - (time.time() - started) / 3600)
try:
    questions = generator.write_questions(jobs)
    tasks = gen.plan_tasks(questions)
    print(f"{len(questions)} questions -> {len(tasks)} tasks", flush=True)
    generator.answer(tasks)
finally:
    server.stop()
    summary = generator.summary()
    summary["hours"] = round((time.time() - started) / 3600, 2)
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1, ensure_ascii=False))
