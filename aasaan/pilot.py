"""Pilot questions: a small, hand-written set to choose the teacher and student models.

Written for this project (not copied from textbooks). `gold` holds the numbers the
final answer must contain; theory questions have none and are reviewed by hand.
"""
import statistics
import time

from . import calc, language
from .answer_format import Request, chat_messages, has_structure
from .grading import numeric_correct, right_at_the_end
from .teacher_prompts import teacher_system_prompt

PILOT = [
    # Tamil (Tamil Nadu board)
    dict(id="ta-ap-sum", standard=10, subject="maths", gold=[820],
         request=Request("3, 7, 11, ... என்ற கூட்டுத் தொடர்வரிசையின் முதல் 20 உறுப்புகளின் கூடுதல் காண்க.", board="tn", standard=10)),
    dict(id="ta-cone-csa", standard=10, subject="maths", gold=[550],
         request=Request("ஆரம் 7 செ.மீ மற்றும் உயரம் 24 செ.மீ உடைய ஒரு கூம்பின் வளைபரப்பைக் காண்க. (π = 22/7)", board="tn", standard=10)),
    dict(id="ta-force", standard=10, subject="science", gold=[5],
         request=Request("4 கி.கி நிறையுள்ள ஒரு பொருளின் மீது 20 நியூட்டன் விசை செயல்படுகிறது. அதன் முடுக்கத்தைக் காண்க.", board="tn", standard=10)),
    dict(id="ta-blue-sky", standard=10, subject="science", gold=None,
         request=Request("வானம் ஏன் நீல நிறமாகத் தோன்றுகிறது?", board="tn", standard=10)),
    # Hindi (NCERT)
    dict(id="hi-quadratic", standard=10, subject="maths", gold=[3, 0.5],
         request=Request("द्विघात समीकरण 2x² − 7x + 3 = 0 को हल कीजिए।", board="ncert", standard=10)),
    dict(id="hi-distance", standard=10, subject="maths", gold=[10],
         request=Request("बिंदुओं (2, 3) और (10, 9) के बीच की दूरी ज्ञात कीजिए।", board="ncert", standard=10)),
    dict(id="hi-parallel", standard=10, subject="science", gold=[3],
         request=Request("4 Ω और 12 Ω के दो प्रतिरोधक पार्श्वक्रम में जुड़े हैं। तुल्य प्रतिरोध ज्ञात कीजिए।", board="ncert", standard=10)),
    dict(id="hi-circulation", standard=10, subject="science", gold=None,
         request=Request("मनुष्य में दोहरा परिसंचरण क्या है? समझाइए।", board="ncert", standard=10)),
    # English
    dict(id="en-std-dev", standard=10, subject="maths", gold=[2.83],
         request=Request("Find the standard deviation of 2, 4, 6, 8, 10.", board="tn", standard=10)),
    dict(id="en-tower", standard=10, subject="maths", gold=[20],
         request=Request("A tower casts a shadow 20 m long when the angle of elevation of the sun is 45°. "
                         "Find the height of the tower.", board="ncert", standard=10)),
    dict(id="en-lens", standard=10, subject="science", gold=[60],
         request=Request("An object is placed 30 cm in front of a convex lens of focal length 20 cm. "
                         "Find the position of the image.", board="ncert", standard=10)),
    dict(id="hinglish-ap", standard=10, subject="maths", gold=[32],
         request=Request("Bhai, ek AP ka pehla term 5 hai aur common difference 3 hai. 10th term kya hoga?")),
    # Exam mode
    dict(id="ta-exam-cone", standard=10, subject="maths", gold=[550],
         request=Request("ஆரம் 7 செ.மீ மற்றும் உயரம் 24 செ.மீ உடைய ஒரு கூம்பின் வளைபரப்பைக் காண்க. (π = 22/7)",
                         mode="exam", marks=5, language="tamil", board="tn", standard=10)),
    dict(id="hi-exam-corrosion", standard=10, subject="science", gold=None,
         request=Request("संक्षारण क्या है? इसे रोकने के दो उपाय लिखिए।", mode="exam", marks=3,
                         language="hindi", board="ncert", standard=10)),
    # Check mode: the student's working has one mistake
    dict(id="en-check-ap", standard=10, subject="maths", gold=[155],
         request=Request("Find the sum of the first 10 terms of the AP 2, 5, 8, ...", mode="check", board="tn", standard=10,
                         student_answer="a = 2, d = 3. S10 = 10/2 × (2×2 + 10×3) = 5 × 34 = 170")),
    dict(id="ta-check-circle", standard=10, subject="maths", gold=[616],
         request=Request("ஒரு வட்டத்தின் ஆரம் 14 செ.மீ. அதன் பரப்பளவைக் காண்க.", mode="check", language="tamil",
                         board="tn", standard=10, student_answer="பரப்பளவு = 2πr = 2 × 22/7 × 14 = 88 செ.மீ²")),
    # Class 11 and 12
    dict(id="ta-11-projectile", standard=11, subject="physics", gold=[20],
         request=Request("ஒரு பந்து 20 மீ/வி வேகத்தில் செங்குத்தாக மேல்நோக்கி எறியப்படுகிறது. அது அடையும் பெரும உயரத்தைக் "
                         "காண்க. (g = 10 மீ/வி²)", board="tn", standard=11)),
    dict(id="ta-12-derivative", standard=12, subject="maths", gold=[9],
         request=Request("y = x³ − 3x² + 5 எனில், x = 3-இல் dy/dx-இன் மதிப்பைக் காண்க.", board="tn", standard=12)),
    dict(id="hi-12-integral", standard=12, subject="maths", gold=[2],
         request=Request("∫₀¹ (3x² + 2x) dx का मान ज्ञात कीजिए।", board="ncert", standard=12)),
    dict(id="hi-12-sn1-sn2", standard=12, subject="chemistry", gold=None,
         request=Request("SN1 और SN2 अभिक्रियाओं में दो अंतर लिखिए।", board="ncert", standard=12)),
    dict(id="en-11-moles", standard=11, subject="chemistry", gold=[0.2],
         request=Request("How many moles are there in 8.8 g of carbon dioxide? (C = 12, O = 16)",
                         board="ncert", standard=11)),
    dict(id="en-12-capacitors", standard=12, subject="physics", gold=[1.2],
         request=Request("Capacitors of 2 μF and 3 μF are connected in series. Find the equivalent capacitance.",
                         board="ncert", standard=12)),
]


def expected_language(item: dict) -> str:
    request = item["request"]
    return request.language or language.detect(request.question)


def conversation(item: dict, role: str) -> list[dict]:
    """Teachers get the full style guide; students only the short prompt they will be trained with."""
    request = item["request"]
    if role == "student":
        return chat_messages(request)
    system = teacher_system_prompt(expected_language(item), request.board or "ncert", item["standard"],
                                   item["subject"], request.mode, request.marks)
    return [{"role": "system", "content": system}, {"role": "user", "content": request.to_prompt()}]


def score(item: dict, text: str) -> dict:
    lang = expected_language(item)
    return dict(
        correct=numeric_correct(text, item["gold"]) if item["gold"] else None,
        right_at_end=right_at_the_end(text, item["gold"]) if item["gold"] else None,
        arithmetic_ok=calc.arithmetic_ok(text),
        in_language=language.is_in(text, lang),
        structured=has_structure(text, lang, item["request"].mode),
    )


def run(server, name: str, role: str, max_tokens: int = 1500, speed_rounds: int = 2) -> tuple[list[dict], dict]:
    """Answer every pilot question once (quality), then again with all slots busy (speed)."""
    conversations = [conversation(item, role) for item in PILOT]
    replies = server.chat_many(conversations, max_tokens=max_tokens)
    started = time.time()
    speed = server.chat_many(conversations * speed_rounds, max_tokens=max_tokens) if speed_rounds else []
    wall = time.time() - started

    rows = [dict(model=name, role=role, id=item["id"], language=expected_language(item),
                 mode=item["request"].mode, prompt=item["request"].to_prompt(), output=reply.text,
                 error=reply.error, completion_tokens=reply.completion_tokens, chars=len(reply.text),
                 **score(item, reply.text))
            for item, reply in zip(PILOT, replies)]
    speeds = [r.tokens_per_second for r in speed if r.tokens_per_second]
    summary = dict(
        model=name, role=role,
        parallel_tokens_per_second=round(sum(r.completion_tokens for r in speed) / wall, 1) if speed else None,
        single_stream_tokens_per_second=round(statistics.mean(speeds), 1) if speeds else None,
        errors=sum(bool(r.error) for r in replies + speed),
        **summarize(rows),
    )
    return rows, summary


def summarize(rows: list[dict]) -> dict:
    def rate(key):
        values = [r[key] for r in rows if r[key] is not None]
        return f"{sum(values)}/{len(values)}" if values else "-"

    summary = {key: rate(key) for key in ("correct", "right_at_end", "arithmetic_ok", "in_language", "structured")}
    for lang in ("tamil", "hindi", "english"):
        subset = [r for r in rows if r["language"] == lang and r["chars"]]
        if subset:  # tokens per 100 characters: how expensive each language is to generate
            summary[f"tokens_per_100_chars_{lang}"] = round(
                100 * sum(r["completion_tokens"] for r in subset) / sum(r["chars"] for r in subset), 1)
    return summary
