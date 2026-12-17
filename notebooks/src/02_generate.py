# %% [markdown]
# # Aasaan: teacher writes the training data
#
# The teacher model (chosen in the pilot) writes Class 10 Maths and Science questions for every
# syllabus topic, in Tamil, Hindi and English, then answers each one in explain, exam or
# check mode. Code checks every answer:
# - every «» calculation is recomputed,
# - numerical final answers must match the answer written with the question,
# - the answer must be in the right language and format,
# - check-mode verdicts must match the planted mistake.
#
# Rejected answers get one retry, then are kept aside with the reasons.
#
# **Settings:** Accelerator = GPU T4 x2, Internet = on.
# **Long runs:** the notebook stops itself before Kaggle's 12-hour limit. To continue, attach this
# notebook's output as an input dataset, set `PREVIOUS` below to its folder, and run again: finished
# work is skipped.
# Output: `/kaggle/working/generated/` (questions, extras, examples, rejected, summary).

# %%
TEACHER = dict(name="gemma-4-26b-a4b", repo="google/gemma-4-26B-A4B-it-qat-q4_0-gguf",
               file="gemma-4-26B_q4_0-it.gguf")
SCALE = 1.0          # 1.0 = about 4,900 questions; use e.g. 0.1 for a short trial
TRIAL_REQUESTS = 0   # >0: only this many question requests (a quick end-to-end check)
SHARD, SHARDS = 0, 1
PREVIOUS = ""        # e.g. "/kaggle/input/aasaan-generated-part-1/generated"
TIME_LIMIT_HOURS = 10.5
PARALLEL = 8

# %%
!nvidia-smi --query-gpu=name,memory.total --format=csv

# %% embed aasaan

# %%
import json, os, random, shutil, time
from huggingface_hub import hf_hub_download

from aasaan import generation as gen
from aasaan.pipeline import Generator
from aasaan.serving import Server, build_llama_cpp

OUT = "/kaggle/working/generated"
if PREVIOUS and not os.path.exists(OUT):
    shutil.copytree(PREVIOUS, OUT)
    print("continuing from", PREVIOUS)

started = time.time()
LLAMA_SERVER = build_llama_cpp()
model_path = hf_hub_download(TEACHER["repo"], TEACHER["file"], local_dir="/tmp/models")
server = Server(LLAMA_SERVER, model_path, parallel=PARALLEL, log_path="/kaggle/working/server.log").start()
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
