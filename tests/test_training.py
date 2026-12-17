"""Chat-format checks run before training, with a stand-in for a Qwen-style tokenizer."""
import unittest

from aasaan import training
from aasaan.answer_format import SYSTEM_PROMPT


class QwenLikeTokenizer:
    """Renders like Qwen3's template: an empty thinking block before the last answer."""
    def __init__(self, broken=False):
        self.broken = broken

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False, enable_thinking=True):
        text = ""
        for m in messages:
            body = m["content"]
            if m["role"] == "assistant":
                body = ("" if self.broken else "<think>\n\n</think>\n\n") + body
            text += f"<|im_start|>{m['role']}\n{body}<|im_end|>\n"
        if add_generation_prompt:
            text += "<|im_start|>assistant\n" + ("<think>\n\n</think>\n\n" if not enable_thinking else "")
        return text


MESSAGES = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": "2 + 2?"},
            {"role": "assistant", "content": "**Step 1:** «2 + 2 = 4»\n**Answer:** 4"}]


class TrainingTest(unittest.TestCase):
    def test_matching_template_passes(self):
        self.assertEqual(training.check_format(QwenLikeTokenizer(), MESSAGES, training.STUDENTS["qwen3.5-4b"]), [])

    def test_mismatched_thinking_block_is_caught(self):
        problems = training.check_format(QwenLikeTokenizer(broken=True), MESSAGES, training.STUDENTS["qwen3.5-4b"])
        self.assertIn("the inference prompt is not a prefix of the training text", problems)

    def test_steps(self):
        self.assertEqual(training.training_steps(4000), 500)


if __name__ == "__main__":
    unittest.main()
