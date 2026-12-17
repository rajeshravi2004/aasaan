"""A stand-in for llama-server, for tests: answers /health and /v1/chat/completions.

It replies with a fixed, well-formed English answer so the pilot pipeline can be
tested end to end without a GPU or a model file.
    python tests/fake_llama_server.py --port 8099
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSWER = ("**Understand:** We need the sum.\n**Step 1:** a = 3, d = 4, n = 20.\n"
          "**Step 2:** S = 20/2 × (2 × 3 + 19 × 4) «10 × (6 + 76) = 820»\n**Answer:** 820\n"
          "**Remember:** S = n/2 [2a + (n − 1)d]")


QUESTIONS = json.dumps([
    {"question": "Find the sum of the first 20 terms of the AP 3, 7, 11, ...", "kind": "numerical",
     "marks": 5, "answer": "820"},
    {"question": "Find the sum of the first 20 terms of the AP 3, 7, 11, ...", "kind": "numerical",
     "marks": 5, "answer": "820"},  # duplicate: the pipeline must drop it
    {"question": "Why is the sum of an AP useful? Explain briefly.", "kind": "theory", "marks": 2,
     "answer": "adds many terms quickly"},
])
CHECK = ("**Verdict:** Wrong at step 2.\n**Mistake:** used n instead of n − 1.\n"
         "**Correct working:** «10 × (6 + 76) = 820»\n**Answer:** 820")


def reply_for(messages: list[dict]) -> str:
    """Answer like the teacher would, by kind of request."""
    text = "\n".join(m["content"] for m in messages)
    if "Return only a JSON array" in text:
        return "Here are the questions:\n" + QUESTIONS
    if "student's working" in text:
        return "S = 20/2 × (2×3 + 20×4) = 860"
    if "Write a short passage" in text:
        return "The sum of the first n terms of an AP is S = n/2 [2a + (n − 1)d]."
    if "Suggest 3 things" in messages[-1]["content"]:
        return ('Here you go: ["கூட்டுத் தொடர்வரிசையின் n-ஆவது உறுப்பு எப்படி?", "Explain in English", '
                '"பொது வித்தியாசம் என்றால் என்ன?", "பொது வித்தியாசம் என்றால் என்ன?"]')
    if "English keywords" in text:
        return "keywords: arithmetic progression sum terms"
    if "CHECK MODE" in text:
        return CHECK
    return ANSWER


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(200, {"status": "ok"}) if self.path == "/health" else self._send(404, {})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        request = json.loads(self.rfile.read(length))
        assert request["chat_template_kwargs"] == {"enable_thinking": False}
        text = reply_for(request["messages"])
        if request.get("stream"):  # server-sent events, a few characters at a time like a real model
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for start in range(0, len(text), 7):
                chunk = {"choices": [{"delta": {"content": text[start:start + 7]}}]}
                self.wfile.write(f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")
            return
        self._send(200, {
            "choices": [{"message": {"role": "assistant", "content": reply_for(request["messages"])}}],
            "usage": {"completion_tokens": 60, "prompt_tokens": 100},
            "timings": {"predicted_per_second": 42.0},
        })


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8099)
    for flag in ("-m", "-ngl", "-c", "-np", "--host"):  # llama-server flags, accepted and ignored
        parser.add_argument(flag)
    parser.add_argument("--jinja", action="store_true")
    args = parser.parse_args()
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
