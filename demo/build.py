"""Build the online version: the real Aasaan page, answers recorded by demo/record.py, and a small model
that runs in the visitor's browser (demo/browser). It is static files only, so it needs no server.

    npm install --prefix demo       # once: wllama, llama.cpp for the browser
    python demo/build.py            # writes site/
    cd site && vercel deploy --prod
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from aasaan.app import curriculum_json  # noqa: E402

PAGE = ROOT / "aasaan" / "static" / "index.html"
RECORDED = ROOT / "demo" / "recorded.json"
OUT = ROOT / "site" / "index.html"
MARKER = "<script>\nconst TEXT"
WLLAMA = ROOT / "demo" / "node_modules" / "@wllama" / "wllama"
# Cross-origin isolation lets the model use every processor core.
HEADERS = {"headers": [
    {"source": "/(.*)", "headers": [{"key": "Cross-Origin-Opener-Policy", "value": "same-origin"},
                                    {"key": "Cross-Origin-Embedder-Policy", "value": "require-corp"}]},
    {"source": "/(vendor|fonts)/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=604800"}]}]}


def main():
    page = PAGE.read_text(encoding="utf-8")
    answers = json.loads(RECORDED.read_text(encoding="utf-8"))
    if any(e.get("type") == "passage" and e.get("text") for events in answers.values() for e in events):
        raise SystemExit("recorded.json contains textbook text; record it again with demo/record.py")
    demo = {"info": {"curriculum": curriculum_json(), "model_ready": True, "textbook": True}, "answers": answers}
    blob = json.dumps(demo, ensure_ascii=False).replace("</", "<\\/")  # cannot close the script tag
    if page.count(MARKER) != 1:
        raise SystemExit("could not find where to put the recorded answers in index.html")
    page = page.replace(MARKER, f"<script>window.AASAAN_DEMO = {blob};</script>\n{MARKER}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    site = OUT.parent
    for folder in ("fonts", "browser", "vendor"):
        shutil.rmtree(site / folder, ignore_errors=True)
    shutil.copytree(PAGE.parent / "fonts", site / "fonts")
    shutil.copytree(ROOT / "demo" / "browser", site / "browser", ignore=shutil.ignore_patterns("*.test.mjs"))
    (site / "vendor" / "wllama" / "wasm").mkdir(parents=True)
    shutil.copy(WLLAMA / "esm" / "index.js", site / "vendor" / "wllama")
    shutil.copy(WLLAMA / "LICENCE", site / "vendor" / "wllama")
    shutil.copy(WLLAMA / "esm" / "wasm" / "wllama.wasm", site / "vendor" / "wllama" / "wasm")
    (site / "vercel.json").write_text(json.dumps(HEADERS, indent=2), encoding="utf-8")
    print(f"{site}: {len(answers)} recorded answers, page {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
