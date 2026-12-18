"""How often is the small in-browser model right? 30 hand-written questions with known answers.

    tools/llama/llama-server -m qwen3.5-0.8B-Q4_K_M.gguf --port 8093 -c 4096
    python demo/score_browser_model.py --llm http://127.0.0.1:8093 --name "Qwen3.5-0.8B Q4_K_M"

The page shows this score next to the model, so people know what to expect. Same system prompt and
settings as the page (demo/browser/tutor.js).
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from aasaan.grading import numeric_correct  # noqa: E402

OUT = Path(__file__).resolve().parent / "browser_model_score.json"
QUESTIONS = [  # (class, subject, question, numbers the answer must contain)
    (10, "maths", "Find the sum of the first 20 terms of 3, 7, 11, …", [820]),
    (10, "maths", "Find the 15th term of the AP 4, 9, 14, …", [74]),
    (10, "maths", "Find the HCF of 96 and 404.", [4]),
    (10, "maths", "Solve x² − 5x + 6 = 0.", [2, 3]),
    (10, "maths", "Find the distance between the points (1, 2) and (4, 6).", [5]),
    (10, "maths", "Find the curved surface area of a cylinder of radius 7 cm and height 10 cm. (π = 22/7)", [440]),
    (10, "maths", "Two dice are thrown. How many outcomes have a sum of 7?", [6]),
    (10, "maths", "Find the mean of 4, 8, 15, 16, 23, 42.", [18]),
    (10, "maths", "Solve: x + y = 10, x − y = 4.", [7, 3]),
    (10, "maths", "Find the volume of a cone of radius 3 cm and height 14 cm. (π = 22/7)", [132]),
    (10, "science", "Resistors of 4 Ω and 6 Ω are in series across 10 V. Find the current.", [1]),
    (10, "science", "Find the equivalent resistance of 6 Ω and 3 Ω in parallel.", [2]),
    (10, "science", "A force of 20 N acts on a 4 kg body. Find its acceleration.", [5]),
    (10, "science", "Find the power of a lens of focal length 50 cm.", [2]),
    (10, "science", "A 100 W bulb runs for 10 hours. How many units (kWh) of energy does it use?", [1]),
    (10, "science", "What is the pH of a solution with hydrogen ion concentration 10⁻³ mol/L?", [3]),
    (10, "science", "An echo is heard 2 s after a shout. If the speed of sound is 340 m/s, how far is the wall?", [340]),
    (10, "science", "Find the momentum of a 5 kg body moving at 12 m/s.", [60]),
    (11, "maths", "Find the number of ways to arrange the letters of the word APPLE.", [60]),
    (11, "maths", "How many teams of 3 can be chosen from 7 people?", [35]),
    (11, "physics", "A ball is thrown straight up at 20 m/s. How high does it go? (g = 10 m/s²)", [20]),
    (11, "physics", "A car starts from rest and accelerates at 2 m/s² for 5 s. How far does it go?", [25]),
    (11, "chemistry", "How many moles are there in 8.8 g of CO₂? (C = 12, O = 16)", [0.2]),
    (11, "chemistry", "Find the molar mass of H₂SO₄. (H = 1, S = 32, O = 16)", [98]),
    (12, "maths", "Evaluate ∫₀¹ (3x² + 2x) dx.", [2]),
    (12, "maths", "Find the determinant of [[2, 3], [1, 4]].", [5]),
    (12, "maths", "If y = x³ − 3x² + 5, find dy/dx at x = 3.", [9]),
    (12, "physics", "Capacitors of 2 μF and 3 μF are connected in series. Find the equivalent capacitance.", [1.2]),
    (12, "physics", "A capacitor of 5 μF is charged to 20 V. Find the charge in μC.", [100]),
    (12, "chemistry", "A first-order reaction has k = 0.0693 min⁻¹. Find its half-life.", [10]),
]


def system_prompt() -> str:
    """The prompt the page uses, so the score is for the same model behaviour."""
    source = (ROOT / "demo" / "browser" / "tutor.js").read_text(encoding="utf-8")
    return re.search(r"SYSTEM = `(.*?)`", source, re.S).group(1)


def ask(llm: str, standard: int, subject: str, question: str) -> str:
    body = {"messages": [{"role": "system", "content": system_prompt()},
                         {"role": "user", "content": f"Class {standard} {subject}. {question}"}],
            "temperature": 0, "max_tokens": 900, "chat_template_kwargs": {"enable_thinking": False}}
    request = urllib.request.Request(f"{llm}/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def final_line(answer: str) -> str:
    """Only the final answer counts: what follows the last "Answer:", or the last line without one."""
    parts = re.split(r"answer\W*?:", answer, flags=re.I)
    final = parts[-1] if len(parts) > 1 and re.search(r"\d", parts[-1]) else answer.strip().split("\n")[-1]
    final = re.sub(r"\\(?:text|mathrm)\{([^{}]*)\}", r"\1", final)
    return re.sub(r"[*$]|\\[,;!]|\b\w_(?:\{\w+\}|\w)", "", final).strip().replace("\n", " ")  # bold, LaTeX, R_{eq}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--llm", default="http://127.0.0.1:8093")
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    rows = []
    for standard, subject, question, gold in QUESTIONS:
        answer = ask(args.llm, standard, subject, question)
        final = final_line(answer)
        right = numeric_correct(f"**Answer:** {final}", gold)
        rows.append({"class": standard, "subject": subject, "question": question, "gold": gold, "correct": right, "answer": answer})
        print("ok   " if right else "WRONG", question[:60].encode("ascii", "replace").decode(), "|", gold, "|",
              final[:90].encode("ascii", "replace").decode(), flush=True)
    scores = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    scores[args.name] = {"correct": sum(r["correct"] for r in rows), "of": len(rows), "rows": rows}
    OUT.write_text(json.dumps(scores, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{args.name}: {scores[args.name]['correct']} of {len(rows)} right")


if __name__ == "__main__":
    sys.exit(main())
