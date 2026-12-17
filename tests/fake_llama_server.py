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
        self._send(200, {
            "choices": [{"message": {"role": "assistant", "content": ANSWER}}],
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
