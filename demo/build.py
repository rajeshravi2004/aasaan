"""Build the online demo: the real Aasaan page plus answers recorded by demo/record.py, as one
static file. It needs no server and no model, so any static host can serve it.

    python demo/build.py            # writes site/index.html
    vercel deploy site --prod       # or any static host
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from aasaan.app import curriculum_json  # noqa: E402

PAGE = ROOT / "aasaan" / "static" / "index.html"
RECORDED = ROOT / "demo" / "recorded.json"
OUT = ROOT / "site" / "index.html"
MARKER = "<script>\nconst TEXT"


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
    page = page.replace("<title>Aasaan · ஆசான்</title>", "<title>Aasaan · ஆசான் · demo</title>")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"{OUT}: {len(answers)} recorded answers, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
