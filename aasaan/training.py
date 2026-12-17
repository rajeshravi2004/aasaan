"""Fine-tuning settings for the student models, and the chat-format checks used before training.

The training itself (Unsloth, on a Kaggle T4) is in notebooks/src/03_train.py; the parts
here run without a GPU so they can be tested.

Recipes follow Unsloth's model guides:
- Qwen3.5: 16-bit LoRA. Unsloth advises against 4-bit QLoRA for every Qwen3.5 model;
  the 4B needs about 10 GB, which fits a 16 GB T4.
- Gemma 4 E4B: QLoRA, which Unsloth recommends for this size (16-bit LoRA needs ~17 GB).
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Student:
    name: str
    repo: str              # Hugging Face repo Unsloth loads
    loader: str            # Unsloth class: FastLanguageModel (text) or FastModel (multimodal, text layers only)
    load_in_4bit: bool
    chat_template: str | None  # Unsloth get_chat_template name, None = keep the model's own
    instruction_part: str  # where a user turn starts (for training on answers only)
    response_part: str     # where the model's answer starts
    template_kwargs: dict = field(default_factory=dict)  # e.g. thinking off
    strip_prefix: str = ""  # the trainer's tokenizer adds this itself
    rank: int = 32
    gguf_name: str = ""


STUDENTS = {
    "qwen3.5-4b": Student(
        name="qwen3.5-4b", repo="unsloth/Qwen3.5-4B", loader="FastLanguageModel", load_in_4bit=False, chat_template=None,
        instruction_part="<|im_start|>user\n", response_part="<|im_start|>assistant\n",
        template_kwargs={"enable_thinking": False}, gguf_name="aasaan-qwen3.5-4b"),
    "gemma-4-e4b": Student(
        name="gemma-4-e4b", repo="unsloth/gemma-4-E4B-it", loader="FastModel", load_in_4bit=True, chat_template="gemma-4",
        instruction_part="<|turn>user\n", response_part="<|turn>model\n",
        template_kwargs={"enable_thinking": False}, strip_prefix="<bos>", gguf_name="aasaan-gemma-4-e4b"),
}

# One accepted example is ~300-900 tokens in English and up to ~2x that in Tamil
# (Indic scripts cost more tokens); 2048 leaves room for a textbook passage.
MAX_SEQ_LENGTH = 2048
HYPERPARAMETERS = dict(
    epochs=2, learning_rate=1e-4, batch_size=2, gradient_accumulation=8, warmup_ratio=0.05,
    weight_decay=0.01, lora_dropout=0.0, scheduler="cosine", eval_every=100,
)


def render(tokenizer, messages: list[dict], student: Student) -> str:
    """The training text for one chat, exactly as the trainer will see it."""
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False,
                                         **student.template_kwargs)
    return text.removeprefix(student.strip_prefix)


def check_format(tokenizer, messages: list[dict], student: Student) -> list[str]:
    """Problems that would make training and inference disagree; empty = fine.

    The prompt llama-server builds at inference (all turns but the answer, plus the
    generation prompt) must be exactly the start of the training text, and the
    answer must follow the response marker, or the model learns a format it never
    sees when used.
    """
    problems = []
    full = render(tokenizer, messages, student)
    prompt = tokenizer.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True,
                                           **student.template_kwargs).removeprefix(student.strip_prefix)
    if not full.startswith(prompt):
        problems.append("the inference prompt is not a prefix of the training text")
    answer = messages[-1]["content"]
    if answer not in full:
        problems.append("the answer is not in the training text verbatim")
    if student.response_part not in full or student.instruction_part not in full:
        problems.append("the turn markers used to mask the prompt are missing")
    elif full.rfind(student.response_part) > full.find(answer):
        problems.append("the answer does not come after the last response marker")
    if "<think>" in full and "</think>" not in full:
        problems.append("an unclosed thinking block")
    return problems


def training_steps(examples: int) -> int:
    per_step = HYPERPARAMETERS["batch_size"] * HYPERPARAMETERS["gradient_accumulation"]
    return -(-examples // per_step) * HYPERPARAMETERS["epochs"]
