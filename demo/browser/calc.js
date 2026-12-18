// Re-checks the arithmetic in an answer that does not mark its calculations: finds "4 + 8 = 12" in
// ordinary text and wraps it as «4 + 8 = 12», the form aasaan/calc.py checks and the page draws with a
// tick or a cross. It stays silent when unsure (algebra, units in the middle), and never uses eval.

const SUPER = { "⁰": 0, "¹": 1, "²": 2, "³": 3, "⁴": 4, "⁵": 5, "⁶": 6, "⁷": 7, "⁸": 8, "⁹": 9 };
const OPERATOR = /[+\-−–×*·÷/^√⁰¹²³⁴-⁹⁻]/;

/** The value of a plain arithmetic expression, or null if it is anything else. */
export function evaluate(text) {
  const tokens = text.replace(/\[/g, "(").replace(/\]/g, ")").replace(/(\d),(?=\d{3}(?!\d))/g, "$1").match(/\d+(?:\.\d+)?|[⁰¹²³⁴-⁹⁻]+|\S/g) || [];
  let at = 0;
  const peek = () => tokens[at];
  const number = (t) => t !== undefined && /^\d/.test(t);
  const fail = () => { throw new SyntaxError(text); };
  function sum() {
    let value = product();
    while (/^[+\-−–]$/.test(peek() ?? "")) value = tokens[at++] === "+" ? value + product() : value - product();
    return value;
  }
  function product() {
    let value = signed();
    for (;;) {
      if (/^[×*·]$/.test(peek() ?? "")) { at++; value *= signed(); }
      else if (/^[÷/]$/.test(peek() ?? "")) { at++; value /= signed(); }
      else if (/^[(√π]$/.test(peek() ?? "")) value *= power();  // 2(3 + 4)
      else return value;
    }
  }
  function signed() {
    if (/^[-−–]$/.test(peek() ?? "")) { at++; return -signed(); }
    return power();
  }
  function power() {
    let value = atom();
    while (peek() !== undefined) {
      if (/^[⁰¹²³⁴-⁹⁻]+$/.test(peek())) {
        const written = tokens[at++];
        const digits = [...written.replace("⁻", "")].map((c) => SUPER[c] ?? fail()).join("");
        value **= written.startsWith("⁻") ? -digits : +digits;
      } else if (peek() === "^") { at++; value **= signed(); }
      else break;
    }
    return value;
  }
  function atom() {
    const t = tokens[at++];
    if (number(t)) return +t;
    if (t === "π") return Math.PI;
    if (t === "√") return Math.sqrt(atom());
    if (t === "(") { const value = sum(); if (tokens[at++] !== ")") fail(); return value; }
    return fail();
  }
  try {
    const value = sum();
    return at === tokens.length && Number.isFinite(value) ? value : null;
  } catch { return null; }
}

// Same rule as calc.py: whole-number results must be exact, decimals may be rounded to the digits shown,
// and ≈ allows any rounding to the digits shown.
function closeEnough(value, stated, text, approximate) {
  if (Math.abs(value - stated) <= 1e-9 * Math.max(1, Math.abs(value))) return true;
  const places = /\.(\d+)/.exec(text)?.[1].length ?? 0;
  if (!places && !approximate) return false;
  return Math.abs(value - stated) <= 0.5 * 10 ** -places + 1e-9 * Math.max(1, Math.abs(value));
}

const PART = String.raw`[\d(\[√π−–-][\d.,()\[\]+\-−–×*·÷/^√π⁰¹²³⁴-⁹⁻ ]*`;
const RUN = new RegExp(`${PART}(?:[=≈] *${PART})+`, "g");

/** {text, checks}: the answer with its calculations marked, and whether each one is right. */
export function tagCalculations(text) {
  const checks = [];
  const marked = text.split("\n").map((line) => {
    const list = /^\s*(?:\*\*)?\d+[.)]\s+/.exec(line)?.[0] ?? "";
    return list + line.slice(list.length).replace(RUN, (run, offset, whole) => {
      const trimmed = run.replace(/[ ,.(\[+\-−–×*·÷/^]+$/, "");
      const before = whole.slice(0, offset), after = whole.slice(offset + trimmed.length);
      // Part of a longer expression or an equation in x: leave it alone.
      if (/[+\-−–×*·÷/^(≤≥<>]\s*$|[A-Za-zΑ-ω₀-₉⁰¹²³⁴-⁹)\]_∫]$/.test(before)) return run;
      if (/^\W*(?:with |and )?(?:a )?remainder/i.test(after)) return run;  // 404 ÷ 96 = 4, remainder 20
      if (/^[-−–]/.test(run) && /[^\s=≈:,;(]\s*$/.test(before)) return run;
      if (/^\s*[+\-−–×*·÷/^=≈]|^[A-Za-zΑ-ω]*[⁰-₉]|^\s*[a-zθ]\b(?![a-z/])/.test(after) && !/^\s*[msgJNVAW]\b/.test(after)) return run;
      const parts = trimmed.split(/[=≈]/).map((p) => p.trim().replace(/,$/, ""));
      if (!parts.slice(0, -1).some((p) => OPERATOR.test(p.replace(/^[-−–]/, "")))) return run;
      const values = parts.map(evaluate);
      if (values.includes(null)) return run;
      const last = values.at(-1);
      const ok = values.slice(0, -1).every((v) => closeEnough(v, last, parts.at(-1), trimmed.includes("≈")));
      checks.push({ ok, note: ok ? "" : `should be ${+values[0].toPrecision(6)}` });
      return `«${trimmed}»${run.slice(trimmed.length)}`;
    });
  }).join("\n");
  return { text: marked, checks };
}
