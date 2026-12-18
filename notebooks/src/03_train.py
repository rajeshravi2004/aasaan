# %% [markdown]
# # Aasaan: fine-tune the student model
#
# This notebook trains the 4B student on the teacher's checked examples with Unsloth LoRA,
# exports a Q4_K_M GGUF for llama.cpp, laptop and phone, then runs the pilot questions on it
# as a smoke test.
#
# **Settings:** Accelerator = GPU T4 x2 (training uses one), Internet = on.
#
# **Input:** a private Kaggle dataset holding `train.jsonl` and `val.jsonl`, made by
# `python -m aasaan.dataset …` on the laptop. Set `DATA` below to its path.
#
# **Output** in `/kaggle/working`:
# - `lora/`: the adapter
# - `*.gguf`: the quantised model
# - `train_log.json`
# - `smoke_results.jsonl`, `smoke_summary.json`

# %%
STUDENT_NAME = "gemma-4-e4b"   # chosen in the pilot (README); the other candidate was "qwen3.5-4b"
DATA = "/kaggle/input/aasaan-training-data"
MAX_TRAIN_EXAMPLES = 0        # >0: train on a sample (a quick trial run)
SMOKE_TEST = True             # build llama.cpp and run the pilot questions on the GGUF

# %%
import os
os.environ["CUDA_VISIBLE_DEVICES"] = "0"  # Unsloth trains on one GPU
!nvidia-smi --query-gpu=name,memory.total --format=csv
!pip install -q --upgrade unsloth unsloth_zoo

# %% embed aasaan

# %%
import json, random, time
from datasets import Dataset
from aasaan import training
from aasaan.training import HYPERPARAMETERS as HP

student = training.STUDENTS[STUDENT_NAME]
def read(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]
train_rows, val_rows = read(f"{DATA}/train.jsonl"), read(f"{DATA}/val.jsonl")
if MAX_TRAIN_EXAMPLES:
    train_rows = random.Random(0).sample(train_rows, min(MAX_TRAIN_EXAMPLES, len(train_rows)))
print(len(train_rows), "train,", len(val_rows), "val; about", training.training_steps(len(train_rows)), "steps")

# %%
import unsloth
from unsloth import FastLanguageModel, FastModel, is_bfloat16_supported
from unsloth.chat_templates import get_chat_template, train_on_responses_only

loader = {"FastLanguageModel": FastLanguageModel, "FastModel": FastModel}[student.loader]
model, tokenizer = loader.from_pretrained(
    model_name=student.repo, max_seq_length=training.MAX_SEQ_LENGTH, dtype=None,
    load_in_4bit=student.load_in_4bit, full_finetuning=False)
if student.chat_template:
    tokenizer = get_chat_template(tokenizer, chat_template=student.chat_template)
text_tokenizer = getattr(tokenizer, "tokenizer", tokenizer)  # multimodal processors wrap the text one

lora = dict(r=student.rank, lora_alpha=student.rank, lora_dropout=HP["lora_dropout"], bias="none",
            random_state=3407, use_gradient_checkpointing="unsloth")
if student.loader == "FastModel":
    model = FastModel.get_peft_model(model, finetune_vision_layers=False, finetune_language_layers=True,
                                     finetune_attention_modules=True, finetune_mlp_modules=True, **lora)
else:
    model = FastLanguageModel.get_peft_model(model, target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"], **lora)

# %% [markdown]
# The training text must match what llama-server sends at inference time. The next cell checks
# this on sample examples before any GPU time is spent.

# %%
for row in random.Random(1).sample(train_rows, 20):
    problems = training.check_format(text_tokenizer, row["messages"], student)
    assert not problems, (problems, row["meta"])
print(training.render(text_tokenizer, train_rows[0]["messages"], student)[-1200:])

def to_dataset(rows):
    texts = [training.render(text_tokenizer, r["messages"], student) for r in rows]
    lengths = [len(text_tokenizer(t).input_ids) for t in texts]
    keep = [t for t, n in zip(texts, lengths) if n <= training.MAX_SEQ_LENGTH]
    print(f"{len(keep)}/{len(texts)} fit in {training.MAX_SEQ_LENGTH} tokens; "
          f"longest {max(lengths)}, mean {sum(lengths) / len(lengths):.0f}")
    return Dataset.from_dict({"text": keep})

train_ds, val_ds = to_dataset(train_rows), to_dataset(val_rows)

# %%
from trl import SFTConfig, SFTTrainer

trainer = SFTTrainer(
    model=model, tokenizer=tokenizer, train_dataset=train_ds, eval_dataset=val_ds,
    args=SFTConfig(
        dataset_text_field="text", max_seq_length=training.MAX_SEQ_LENGTH, packing=False,
        num_train_epochs=HP["epochs"], learning_rate=HP["learning_rate"],
        per_device_train_batch_size=HP["batch_size"], gradient_accumulation_steps=HP["gradient_accumulation"],
        per_device_eval_batch_size=HP["batch_size"], warmup_ratio=HP["warmup_ratio"],
        weight_decay=HP["weight_decay"], lr_scheduler_type=HP["scheduler"], optim="adamw_8bit",
        fp16=not is_bfloat16_supported(), bf16=is_bfloat16_supported(),
        eval_strategy="steps", eval_steps=HP["eval_every"], save_strategy="steps", save_steps=HP["eval_every"],
        save_total_limit=2, load_best_model_at_end=True, metric_for_best_model="eval_loss",
        logging_steps=10, seed=3407, report_to="none", output_dir="/tmp/checkpoints", dataset_num_proc=2))
trainer = train_on_responses_only(trainer, instruction_part=student.instruction_part,
                                  response_part=student.response_part)

# Masking check: the labels of one example must hold only its answer.
labels = [t for t in trainer.train_dataset[0]["labels"] if t != -100]
print("trained-on text of example 0:", text_tokenizer.decode(labels)[:300])

started = time.time()
result = trainer.train()
print(f"trained in {(time.time() - started) / 60:.0f} min")
log = dict(student=STUDENT_NAME, hyperparameters=HP, train_examples=len(train_ds), val_examples=len(val_ds),
           train_loss=result.training_loss, minutes=round((time.time() - started) / 60),
           history=trainer.state.log_history)
json.dump(log, open("/kaggle/working/train_log.json", "w"), indent=1)

# %%
import glob, shutil

model.save_pretrained("/kaggle/working/lora")
tokenizer.save_pretrained("/kaggle/working/lora")
# The merged 16-bit model is large: build the GGUF in /tmp and keep only the Q4_K_M file.
model.save_pretrained_gguf("/tmp/gguf", tokenizer, quantization_method="q4_k_m")
ggufs = sorted(glob.glob("/tmp/gguf*/**/*.gguf", recursive=True), key=os.path.getsize)
print([(g, round(os.path.getsize(g) / 1e9, 2)) for g in ggufs])
quantised = [g for g in ggufs if "q4_k_m" in g.lower()] or ggufs[:1]
GGUF = f"/kaggle/working/{student.gguf_name}-Q4_K_M.gguf"
shutil.copy(quantised[0], GGUF)
for g in ggufs:  # a vision projector, if exported, goes along for completeness
    if "mmproj" in g.lower():
        shutil.copy(g, "/kaggle/working/")
print("saved", GGUF, round(os.path.getsize(GGUF) / 1e9, 2), "GB")

# %% [markdown]
# ## Smoke test
# These are the same 22 pilot questions the base models answered, now with Aasaan's short
# student prompt. Compare `smoke_summary.json` with the pilot results. The full evaluation
# is in notebook 04.

# %%
if SMOKE_TEST:
    import gc, torch
    from aasaan import pilot
    from aasaan.serving import Server, build_llama_cpp

    del model, trainer
    gc.collect(); torch.cuda.empty_cache()
    server = Server(build_llama_cpp(), GGUF, parallel=8, log_path="/kaggle/working/server.log").start()
    try:
        rows, summary = pilot.run(server, f"aasaan-{STUDENT_NAME}", role="student")
    finally:
        server.stop()
    with open("/kaggle/working/smoke_results.jsonl", "w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    json.dump(summary, open("/kaggle/working/smoke_summary.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1, ensure_ascii=False))
