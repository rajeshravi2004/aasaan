"""Where a notebook is running (Kaggle, Colab or elsewhere), where it saves results,
and how many GPUs it has.

On Colab, results go to the user's Google Drive by default: free Colab sessions can
disconnect, and files on the machine are lost when they do. Each notebook skips work
whose results are already saved, so running it again continues where it stopped.
"""
import json
import os
import subprocess
from pathlib import Path


def platform() -> str:
    if os.path.exists("/kaggle/working"):
        return "kaggle"
    try:
        import google.colab  # noqa: F401
        return "colab"
    except ImportError:
        return "local"


def gpu_count() -> int:
    try:
        out = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return 0
    return sum(line.startswith("GPU ") for line in out.splitlines())


def work_dir(name: str, use_drive: bool = True) -> str:
    """Folder for this notebook's results."""
    where = platform()
    if where == "kaggle":
        path = Path("/kaggle/working")
    elif where == "colab" and use_drive:
        from google.colab import drive
        drive.mount("/content/drive")
        path = Path("/content/drive/MyDrive/aasaan") / name
    elif where == "colab":
        path = Path("/content/aasaan") / name
    else:
        path = Path("outputs") / name
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def append_jsonl(path: str, rows: list[dict]) -> None:
    with open(path, "a", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
