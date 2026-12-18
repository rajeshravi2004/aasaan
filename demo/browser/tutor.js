// Runs a small open model inside the visitor's browser (llama.cpp compiled to WebAssembly), so anyone can
// ask their own question online. Nothing typed leaves the device. The 2B model explains better (27 of 30) but
// froze the browser on an ordinary 16 GB laptop, so only the 0.8B is offered. It is the plain Qwen3.5 model:
// Aasaan's own fine-tuning has not been done yet.
import { Wllama, LoggerWithoutDebug } from "../vendor/wllama/index.js";

export const SYSTEM = `You are Aasaan, a patient school tutor in India. Answer the question asked, in simple English.
If it needs a calculation: work in short numbered steps, write the formula first, then put the numbers in, one calculation per line, and finish with one line that starts with "Answer:".
If it asks what, why or how: explain the reason in a few clear sentences, with an everyday example, and no "Answer:" line.
Use plain symbols like × ÷ ² √ π, not LaTeX.`;

const HOST = "https://huggingface.co/unsloth/Qwen3.5-";
/** right: out of 30 questions, measured by demo/score_browser_model.py */
export const MODELS = {
  small: { name: "Qwen3.5-0.8B", parameters: "0.8 billion", megabytes: 533, right: 25, url: `${HOST}0.8B-GGUF/resolve/main/Qwen3.5-0.8B-Q4_K_M.gguf` },
};

let engine = null, loadedKey = null;
export const loaded = () => loadedKey;

/** Download (once; the browser keeps the file) and start a model. onProgress gets 0 to 1. */
export async function load(key, onProgress, signal) {
  if (loadedKey === key) return;
  if (engine) { await engine.exit(); engine = loadedKey = null; }
  const next = new Wllama({ default: new URL("../vendor/wllama/wasm/wllama.wasm", import.meta.url).href }, { logger: LoggerWithoutDebug });
  try {
    await next.loadModelFromUrl(MODELS[key].url, {
      n_ctx: 4096, n_gpu_layers: 0, useCache: true, signal,
      progressCallback: ({ loaded: done, total }) => onProgress(total ? done / total : 0),
    });
  } catch (error) { await next.exit().catch(() => {}); throw error; }
  engine = next; loadedKey = key;
}

function userMessage({ question, standard, subject, mode, marks, student_answer }) {
  const course = `Class ${standard} ${subject}. `;
  if (mode === "exam") return `${course}Write the answer as a ${marks}-mark board exam answer. ${question}`;
  if (mode === "check") return `${course}Question: ${question}\nMy working: ${student_answer}\nSolve it yourself first, then say whether my working is right, and which step is wrong.`;
  return course + question;
}

/** Yields the answer so far, as it is written. */
export async function* ask(request, signal) {
  const messages = [{ role: "system", content: SYSTEM }];
  for (const turn of request.history.slice(-1)) {
    messages.push({ role: "user", content: turn.question }, { role: "assistant", content: turn.answer });
  }
  messages.push({ role: "user", content: userMessage(request) });
  const stream = await engine.createChatCompletion({
    messages, max_tokens: 900, temperature: 0, stream: true, abortSignal: signal,
    chat_template_kwargs: { enable_thinking: false },
  });
  for await (const chunk of stream) {
    const piece = chunk.choices?.[0]?.delta?.content;
    if (piece) yield piece;
  }
}
