"""Run a GGUF model with llama.cpp's llama-server and send it chat requests.

Used on Kaggle (teacher data generation, evaluation) and by the local app.
llama.cpp is used instead of vLLM because it runs reliably on Kaggle's T4 GPUs
and on laptops, from the same quantized model files.
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

LLAMA_CPP_REPO = "https://github.com/ggml-org/llama.cpp"


def build_llama_cpp(target_dir: str = "/tmp/llama.cpp", cuda_arch: str = "75") -> str:
    """Clone and build llama-server with CUDA (T4 = compute capability 7.5). Returns the binary path."""
    binary = Path(target_dir) / "build" / "bin" / "llama-server"
    if binary.exists():
        return str(binary)
    subprocess.run(["git", "clone", "--depth", "1", LLAMA_CPP_REPO, target_dir], check=True)
    subprocess.run(["cmake", "-S", target_dir, "-B", f"{target_dir}/build", "-DGGML_CUDA=ON",
                    f"-DCMAKE_CUDA_ARCHITECTURES={cuda_arch}", "-DLLAMA_CURL=OFF",
                    "-DLLAMA_BUILD_TESTS=OFF", "-DLLAMA_BUILD_EXAMPLES=OFF"], check=True)
    subprocess.run(["cmake", "--build", f"{target_dir}/build", "--config", "Release",
                    "-j", str(os.cpu_count() or 4), "--target", "llama-server"], check=True)
    return str(binary)


@dataclass
class Reply:
    text: str
    completion_tokens: int = 0
    prompt_tokens: int = 0
    seconds: float = 0.0
    tokens_per_second: float = 0.0  # this request's generation speed, as llama-server reports it
    error: str = ""


@dataclass
class Server:
    binary: str
    model_path: str
    parallel: int = 8
    context_per_slot: int = 4096
    port: int = 8080
    gpu_layers: int = 999
    extra_args: list = field(default_factory=list)
    log_path: str = "llama-server.log"
    process: subprocess.Popen | None = None
    _log: object = None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def command(self) -> list[str]:
        return [self.binary, "-m", self.model_path, "-ngl", str(self.gpu_layers),
                "-c", str(self.parallel * self.context_per_slot), "-np", str(self.parallel),
                "--host", "127.0.0.1", "--port", str(self.port), "--jinja", *self.extra_args]

    def start(self, timeout: int = 1200) -> "Server":
        self._log = open(self.log_path, "w", encoding="utf-8")
        self.process = subprocess.Popen(self.command(), stdout=self._log, stderr=subprocess.STDOUT)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(f"llama-server exited; see {self.log_path}:\n{self.tail_log()}")
            try:
                with urllib.request.urlopen(f"{self.url}/health", timeout=5) as response:
                    if response.status == 200:
                        return self
            except (urllib.error.URLError, ConnectionError, TimeoutError):
                pass
            time.sleep(3)
        raise TimeoutError(f"llama-server did not become ready; see {self.log_path}")

    def stop(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self._log:
            self._log.close()
            self._log = None

    def tail_log(self, lines: int = 30) -> str:
        try:
            return "\n".join(Path(self.log_path).read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])
        except OSError:
            return ""

    def chat(self, messages: list[dict], max_tokens: int = 1200, temperature: float = 0.0,
             seed: int | None = None, timeout: int = 1800) -> Reply:
        body = {"messages": messages, "max_tokens": max_tokens, "temperature": temperature,
                # Answers must not contain hidden reasoning: turn "thinking" off where a model has it.
                "chat_template_kwargs": {"enable_thinking": False}}
        if seed is not None:
            body["seed"] = seed
        request = urllib.request.Request(f"{self.url}/v1/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        start = time.time()
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.loads(response.read())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return Reply("", seconds=time.time() - start, error=str(exc))
        usage, timings = data.get("usage", {}), data.get("timings", {})
        return Reply(
            text=data["choices"][0]["message"].get("content") or "",
            completion_tokens=usage.get("completion_tokens", 0),
            prompt_tokens=usage.get("prompt_tokens", 0),
            seconds=time.time() - start,
            tokens_per_second=timings.get("predicted_per_second", 0.0),
        )

    def chat_many(self, conversations: list[list[dict]], **kwargs) -> list[Reply]:
        """Send many conversations at once, as many in flight as the server has slots."""
        with ThreadPoolExecutor(max_workers=self.parallel) as pool:
            return list(pool.map(lambda messages: self.chat(messages, **kwargs), conversations))
