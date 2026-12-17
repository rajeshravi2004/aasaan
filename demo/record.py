"""Record real answers from a running Aasaan app for the online demo.

    python -m aasaan.app --port 8770 --llm http://127.0.0.1:8090    # with llama-server running
    python demo/record.py --app http://127.0.0.1:8770                 # writes demo/recorded.json

Each example question on the start page is asked once, and some of the "Learn next" options under
its answer are asked as follow-ups, exactly as the page would send them. Textbook passages are kept
as references only (unit and page): the books' text is not republished.
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "aasaan" / "static" / "index.html"
OUT = Path(__file__).resolve().parent / "recorded.json"

# No Tamil examples until the fine-tuned model exists: the base model's Tamil uses wrong textbook terms
# (மின்னியக்கம் for resistance instead of மின்தடை, கொண்டு வரும் வித்தியாசம் for common difference
# instead of பொது வித்தியாசம்), which is exactly what Aasaan's training is meant to fix.
# (board, subject, question, follow-ups); follow-ups: "next0" = first model suggestion, "practice", "exam".
EXAMPLES = [
    ("tn", "maths", "What is an arithmetic progression?", ["next0", "next1", "practice"]),
    ("tn", "maths", "Find the sum of the first 20 terms of 3, 7, 11, …", ["next0", "exam"]),
    ("tn", "maths", "Prove that √2 is irrational.", ["next0"]),
    ("tn", "maths", "A tower's shadow is 20 m long when the sun is at 45°. How tall is the tower?", ["next0", "exam"]),
    ("tn", "science", "What is Ohm's law?", ["next0", "next1"]),
    ("tn", "science", "Why does a ray of light bend when it enters water?", ["next0"]),
    ("tn", "science", "What happens when zinc is added to copper sulphate solution?", ["next0"]),
    ("tn", "science", "Resistors of 4 Ω and 6 Ω are in series across 10 V. Find the current.", ["next0", "practice"]),
    ("ncert", "maths", "समांतर श्रेढ़ी क्या है?", ["next0"]),
    ("ncert", "science", "ओम का नियम क्या है?", []),
]
PRACTICE_ASK = {"english": "Give me one similar question to practise. Don't solve it.",
                "tamil": "இதைப் போன்ற ஒரு பயிற்சிக் கேள்வியைக் கொடுங்கள். தீர்வு வேண்டாம்.",
                "hindi": "अभ्यास के लिए ऐसा ही एक प्रश्न दीजिए। हल मत बताइए।"}
# Follow-ups asked without the textbook passage. The AP passage is an exercise list, and the base model
# answered those exercises instead of the question; the fine-tuned model is trained to use passages properly.
WITHOUT_TEXTBOOK = {("Find the sum of the first 20 terms of 3, 7, 11, …", "exam")}
EXAM_MARKS = {("tn", "maths"): 5, ("tn", "science"): 4, ("ncert", "maths"): 5, ("ncert", "science"): 5}


def key(question: str, mode: str, marks, previous: str) -> str:
    """Same as demoKey() in the page."""
    return "|".join([question.strip(), mode, str(marks or ""), previous.strip()])


def ask(app: str, body: dict) -> list[dict]:
    request = urllib.request.Request(f"{app}/api/ask", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as response:
        events = [json.loads(chunk[5:]) for chunk in response.read().decode("utf-8").split("\n\n")
                  if chunk.startswith("data:")]
    if any(e["type"] == "error" for e in events):
        raise RuntimeError(f"the app reported an error for {body['question']!r}: {events}")
    text = "".join(e["text"] for e in events if e["type"] == "text")
    kept = []
    for e in events:
        if e["type"] == "passage":
            kept.append(dict(e, text=""))  # reference only
        elif e["type"] in ("done", "next"):
            kept.append(e)
    return [k for k in kept if k["type"] == "passage"] + [{"type": "text", "text": text}] + \
           [k for k in kept if k["type"] != "passage"]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--app", default="http://127.0.0.1:8770")
    args = parser.parse_args()
    page = PAGE.read_text(encoding="utf-8")
    for text in [q for _, _, q, _ in EXAMPLES] + list(PRACTICE_ASK.values()):
        assert text in page, f"not on the page any more: {text!r}"

    recorded = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for board, subject, question, follow_ups in EXAMPLES:
        base = {"board": board, "subject": subject, "use_textbook": True}
        first_key = key(question, "explain", None, "")
        if first_key not in recorded:
            recorded[first_key] = ask(args.app, dict(base, question=question, mode="explain", history=[]))
            OUT.write_text(json.dumps(recorded, ensure_ascii=False, indent=1), encoding="utf-8")
        events = recorded[first_key]
        answer = next(e["text"] for e in events if e["type"] == "text")
        lang = next(e["language"] for e in events if e["type"] == "done")
        steps = next((e["steps"] for e in events if e["type"] == "next"), [])
        history = [{"question": question, "answer": answer}]
        print(f"{question[:50]:50} {len(answer):5} chars, {len(steps)} suggestions", flush=True)
        for follow in follow_ups:
            if follow.startswith("next"):
                if int(follow[4:]) >= len(steps):
                    continue
                q, mode, marks = steps[int(follow[4:])], "explain", None
            elif follow == "practice":
                q, mode, marks = PRACTICE_ASK[lang], "explain", None
            else:
                q, mode, marks = question, "exam", EXAM_MARKS[(board, subject)]
            k = key(q, mode, marks, question)
            if k not in recorded:
                body = dict(base, question=q, mode=mode, marks=marks, history=history)
                body["use_textbook"] = (question, follow) not in WITHOUT_TEXTBOOK
                recorded[k] = ask(args.app, body)
                OUT.write_text(json.dumps(recorded, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"   + {follow:8} {q[:60]}", flush=True)
    print(f"{len(recorded)} answers in {OUT}")


if __name__ == "__main__":
    sys.exit(main())
