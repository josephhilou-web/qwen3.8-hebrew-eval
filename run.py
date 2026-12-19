"""Run one model over one item file in one mode -> results/{name}__{section}__{mode}.jsonl (resumable).

Modes (think / nothink use the model maker's own recommended sampling, chosen with --sampling):
  think    thinking on, reasoning_effort=medium (Qwen only; Gemma's template ignores it)
           qwen:  temp 1.0, top_p 0.95, top_k 20, min_p 0, presence 0
           gemma: temp 1.0, top_p 0.95, top_k 64, min_p 0, presence 0
  nothink  enable_thinking=False
           qwen:  temp 0.7, top_p 0.80, top_k 20, min_p 0, presence 1.5
           gemma: temp 1.0, top_p 0.95, top_k 64, min_p 0, presence 0
  tuned    enable_thinking=False, the same for every model: temp 0.3, top_p 0.95, top_k 20, min_p 0.05, presence 0,
           plus the Hebrew system prompt in system_he.txt (settings that cut Hebrew errors in earlier tests)
think and nothink have no system prompt: they measure the models out of the box.
  plain    enable_thinking=False, greedy (temperature 0), no system prompt: for the knowledge questions, where the
           Hebrew system prompt turned out to change Qwen4's facts (added 2026-12-04)

Backends:
  mlx     local MLX model through mlx_lm's BatchGenerator (groups of --batch prompts, no slot refill:
          refilling slots crashes Metal with Qwen3.8's linear attention on mlx_lm 0.32.2)
  server  OpenAI-compatible /v1/chat/completions (llama.cpp llama-server), --parallel requests at once
  openrouter  hosted model on OpenRouter, pinned to --provider and --quant (key: OPENROUTER_API_KEY or
          ~/.config/openrouter/key); thinking is switched with OpenRouter's "reasoning" field (added 2026-12-05)
  ollama  local Ollama, native /api/chat (min_p, top_k, separate thinking); --host http://127.0.0.1:11434
Inkling (--sampling inkling --nothink-effort minimal): its thinking cannot be switched off, so the thinking-off modes
run at the lowest effort, and think/nothink use its own default sampling (temperature 1.0, nothing else).
Usage:
  python run.py --backend mlx --model ../../models/mlx/Qwen3.8-27B-8bit --name qwen38-27b --items items/reasoning.jsonl --mode think
  python run.py --backend server --host http://127.0.0.1:8197 --name qwen38-flash-next --items items/reasoning.jsonl --mode think
  python run.py --backend mlx --model ../../models/mlx/gemma-4-26B-A4B-it-8bit --name gemma4-26b-a4b --sampling gemma ...
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LET = "אבגד"
TAIL_MCQ = "בחר את התשובה הנכונה. ענה בעברית. בשורה האחרונה של התשובה כתוב בדיוק: \"התשובה: \" ואחריו האות בלבד (א, ב, ג או ד)."
TAIL_NUM = "פתור שלב אחר שלב. ענה בעברית. בשורה האחרונה של התשובה כתוב בדיוק: \"התשובה: \" ואחריו המספר בלבד."
MODES = {
    "think": dict(temp=1.0, top_p=0.95, top_k=20, min_p=0.0, presence=0.0,
                  kwargs={"enable_thinking": True, "reasoning_effort": "medium"}),
    # think_tuned: thinking on (medium) with the tuned sampling and system prompt, as a production setup would run
    "think_tuned": dict(temp=0.3, top_p=0.95, top_k=20, min_p=0.05, presence=0.0,
                        kwargs={"enable_thinking": True, "reasoning_effort": "medium"}),
    "nothink": dict(temp=0.7, top_p=0.80, top_k=20, min_p=0.0, presence=1.5, kwargs={"enable_thinking": False}),
    "plain": dict(temp=0.0, top_p=1.0, top_k=0, min_p=0.0, presence=0.0, kwargs={"enable_thinking": False}),
    "tuned": dict(temp=0.3, top_p=0.95, top_k=20, min_p=0.05, presence=0.0, kwargs={"enable_thinking": False},
                  system=(Path(__file__).parent / "system_he.txt").read_text(encoding="utf-8").strip()),
}
GEMMA = dict(temp=1.0, top_p=0.95, top_k=64, min_p=0.0, presence=0.0)  # Google's recommended sampling (both modes)
INKLING = dict(temp=1.0, top_p=1.0, top_k=0, min_p=0.0, presence=0.0)  # Inkling's generation_config: temperature 1.0 only


def prompt(it):
    if it["kind"] == "mcq":
        opts = "\n".join(f"{LET[i]}. {o}" for i, o in enumerate(it["options"]))
        return f"{it['question']}\n\n{opts}\n\n{TAIL_MCQ}"
    if it["kind"] == "number":
        return f"{it['question']}\n\n{TAIL_NUM}"
    return it["question"]


def messages(it, m):
    sys_msg = [{"role": "system", "content": m["system"]}] if m.get("system") else []
    return sys_msg + [{"role": "user", "content": prompt(it)}]


THINK_TAGS = [("<think>", "</think>"), ("<|channel>thought", "<channel|>")]  # Qwen, Gemma 4


def split_think(text):
    for op, cl in THINK_TAGS:
        if cl in text:
            th, ans = text.split(cl, 1)
            return th.replace(op, "").strip(), ans.strip(), True
        if op in text:  # never closed: the whole output was thinking
            return text.replace(op, "").strip(), "", False
    return "", text.strip(), True


def run_server(a, m, jobs):
    import requests

    def one(it):
        t0 = time.time()
        r = requests.post(f"{a.host}/v1/chat/completions", timeout=7200, json={
            "messages": messages(it, m), "max_tokens": a.max_tokens,
            "temperature": m["temp"], "top_p": m["top_p"], "top_k": m["top_k"], "min_p": m["min_p"],
            "presence_penalty": m["presence"], "chat_template_kwargs": m["kwargs"], "seed": 0}).json()
        if "error" in r:
            raise RuntimeError(r["error"])
        msg, ch = r["choices"][0]["message"], r["choices"][0]
        th, ans = (msg.get("reasoning_content") or "").strip(), (msg.get("content") or "").strip()
        if not th and "<think>" in ans:
            th, ans, _ = split_think(ans)
        tm = r.get("timings", {})
        return it, {"answer": ans, "thinking": th, "gen_tokens": r["usage"]["completion_tokens"],
                    "seconds": round(time.time() - t0, 1), "decode_tok_s": round(tm.get("predicted_per_second", 0), 1),
                    "truncated": ch.get("finish_reason") == "length"}

    with ThreadPoolExecutor(a.parallel) as ex:
        yield from ex.map(one, jobs)


def openrouter_key():
    import os
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    p = Path.home() / ".config" / "openrouter" / "key"
    if not key and p.exists():
        key = p.read_text().strip()
    if not key:
        raise SystemExit("No OpenRouter key: set OPENROUTER_API_KEY or put it in ~/.config/openrouter/key")
    return key


def run_openrouter(a, m, jobs):
    """Hosted model through OpenRouter, pinned to one provider and one precision (no fallback to other providers),
    with require_parameters so a provider that would drop a sampling setting (e.g. min_p) refuses instead."""
    import requests

    headers = {"Authorization": f"Bearer {openrouter_key()}", "X-Title": "hebrew-eval"}
    think = m["kwargs"].get("enable_thinking", False)
    if m["min_p"] and a.drop_min_p:
        print(f"WARNING: min_p {m['min_p']} dropped: provider {a.provider} does not accept it", flush=True)
    samp = {"top_k": m["top_k"]} if m["top_k"] else {}  # 0 = off: leave it out
    if m["min_p"] and not a.drop_min_p:
        samp["min_p"] = m["min_p"]
    samp = {"temperature": m["temp"], "top_p": m["top_p"], **samp, "presence_penalty": m["presence"]}
    if a.model_sampling:  # e.g. Mistral 5 Nano: the API fixes sampling by reasoning effort and refuses top_p
        print("NOTE: no sampling settings sent: the provider's own sampling for this reasoning effort", flush=True)
        samp = {}
    body0 = {"model": a.model, "max_tokens": a.max_tokens, **samp, "seed": 0,
             "reasoning": {"effort": m["kwargs"]["reasoning_effort"]} if think else {"enabled": False},
             "provider": {"order": [a.provider], "allow_fallbacks": False, "require_parameters": True,
                          **({"quantizations": [a.quant]} if a.quant else {})}}

    def one(it):
        t0 = time.time()
        for attempt in range(8):
            try:
                resp = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, timeout=3600,
                                     json={**body0, "messages": messages(it, m)})
                r = resp.json()
            except (requests.RequestException, ValueError) as e:
                r = {"error": {"code": 0, "message": str(e)}}
                resp = None
            err = r.get("error") or (None if r.get("choices") else {"code": 0, "message": "no choices"})
            if not err:
                break
            code = err.get("code") or (resp.status_code if resp is not None else 0)
            if code not in (0, 408, 429, 500, 502, 503, 504) or attempt == 7:
                raise RuntimeError(f"{it['id']}: {err}")
            time.sleep(min(120, 5 * 2 ** attempt))
        ch = r["choices"][0]
        msg = ch["message"]
        th, ans = (msg.get("reasoning") or "").strip(), (msg.get("content") or "").strip()
        if not th and "<think>" in ans:
            th, ans, _ = split_think(ans)
        el = time.time() - t0
        toks = r["usage"]["completion_tokens"]
        return it, {"answer": ans, "thinking": th, "gen_tokens": toks, "seconds": round(el, 1),
                    "decode_tok_s": round(toks / max(el, 1e-9), 1), "truncated": ch.get("finish_reason") == "length",
                    "provider": r.get("provider", ""), "served_model": r.get("model", "")}

    with ThreadPoolExecutor(a.parallel) as ex:
        yield from ex.map(one, jobs)


def run_ollama(a, m, jobs):
    """Local Ollama through its native /api/chat, which takes min_p and top_k and returns the thinking separately.
    "think" is the effort name (e.g. "minimal", "high") or False; Ollama passes it to the model's chat template."""
    import requests

    think = m["kwargs"]["reasoning_effort"] if m["kwargs"].get("enable_thinking") else False
    opts = {"temperature": m["temp"], "top_p": m["top_p"], "min_p": m["min_p"], "presence_penalty": m["presence"],
            "seed": 0, "num_predict": a.max_tokens, **({"top_k": m["top_k"]} if m["top_k"] else {}),
            **({"num_ctx": a.num_ctx} if a.num_ctx else {})}

    def one(it):
        t0 = time.time()
        r = requests.post(f"{a.host}/api/chat", timeout=7200, json={
            "model": a.model, "stream": False, "think": think, "options": opts, "messages": messages(it, m)}).json()
        if "error" in r:
            raise RuntimeError(f"{it['id']}: {r['error']}")
        msg = r["message"]
        toks = r.get("eval_count", 0)
        return it, {"answer": (msg.get("content") or "").strip(), "thinking": (msg.get("thinking") or "").strip(),
                    "gen_tokens": toks, "seconds": round(time.time() - t0, 1),
                    "decode_tok_s": round(toks / max(r.get("eval_duration", 1) / 1e9, 1e-9), 1),
                    "truncated": r.get("done_reason") == "length"}

    with ThreadPoolExecutor(a.parallel) as ex:
        yield from ex.map(one, jobs)


def run_mlx(a, m, jobs):
    import gc

    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import BatchGenerator
    from mlx_lm.sample_utils import make_logits_processors, make_sampler

    mx.random.seed(0)
    model, tok = load(a.model)
    sampler = make_sampler(temp=m["temp"], top_p=m["top_p"], top_k=m["top_k"], min_p=m["min_p"])
    procs = make_logits_processors(presence_penalty=m["presence"] or None, presence_context_size=4096)
    if a.batch == 1:  # one prompt at a time with the standard generator
        yield from run_mlx_seq(a, m, jobs, model, tok, sampler, procs)
        return
    for b in range(0, len(jobs), a.batch):
        part = jobs[b: b + a.batch]
        gen = BatchGenerator(model, stop_tokens=[[t] for t in tok.eos_token_ids], sampler=sampler,
                             logits_processors=procs or None, completion_batch_size=a.batch, prefill_batch_size=a.batch)
        prompts = [tok.apply_chat_template(messages(it, m), add_generation_prompt=True, tokenize=True, **m["kwargs"])
                   for it in part]
        uids = gen.insert(prompts, [a.max_tokens] * len(prompts))
        meta = {u: (it, p) for u, it, p in zip(uids, part, prompts)}
        toks = {u: [] for u in uids}
        t0, step = time.time(), 0
        while responses := gen.next_generated():
            step += 1
            if step % 256 == 0:
                mx.clear_cache()
            for r in responses:
                if r.finish_reason != "stop":
                    toks[r.uid].append(int(r.token))
                if r.finish_reason is None:
                    continue
                it, p = meta[r.uid]
                ids = toks.pop(r.uid)
                text = tok.decode(ids)
                tail = tok.decode(p[-8:])  # Qwen's template opens <think> itself in thinking mode
                if tail.rfind("<think>") > tail.rfind("</think>") and "<think>" not in text:
                    text = "<think>" + text
                for x in ["<turn|>", "<eos>"]:  # Gemma end markers, in case one is not a stop token
                    text = text.split(x)[0] if x in text else text
                th, ans, _ = split_think(text)
                el = time.time() - t0
                yield it, {"answer": ans, "thinking": th, "gen_tokens": len(ids), "seconds": round(el, 1),
                           "decode_tok_s": round(len(ids) / max(el, 1e-9), 1), "truncated": r.finish_reason == "length"}
        gen.close()
        del gen, responses
        gc.collect()
        mx.clear_cache()


def finish(text, prompt_ids, tok):
    tail = tok.decode(prompt_ids[-8:])  # Qwen's template opens <think> itself in thinking mode
    if tail.rfind("<think>") > tail.rfind("</think>") and "<think>" not in text:
        text = "<think>" + text
    for x in ["<turn|>", "<eos>"]:  # Gemma end markers, in case one is not a stop token
        text = text.split(x)[0] if x in text else text
    return split_think(text)


def run_mlx_seq(a, m, jobs, model, tok, sampler, procs):
    """--batch 1: mlx_lm.stream_generate, one prompt at a time. Used for Gemma 4, where the batched generator slowed
    to under 1 token/s per sequence once answers passed ~2,400 tokens (mlx_lm 0.32.2)."""
    from mlx_lm import stream_generate
    for it in jobs:
        p = tok.apply_chat_template(messages(it, m), add_generation_prompt=True, tokenize=True, **m["kwargs"])
        ids, fin, t0 = [], None, time.time()
        for r in stream_generate(model, tok, p, max_tokens=a.max_tokens, sampler=sampler, logits_processors=procs or None):
            fin = r.finish_reason
            if fin is None or fin == "length":  # the final "stop" response carries the stop token itself
                ids.append(int(r.token))
        th, ans, _ = finish(tok.decode(ids), p, tok)
        el = time.time() - t0
        yield it, {"answer": ans, "thinking": th, "gen_tokens": len(ids), "seconds": round(el, 1),
                   "decode_tok_s": round(len(ids) / max(el, 1e-9), 1), "truncated": fin == "length"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["mlx", "server", "openrouter", "ollama"], required=True)
    ap.add_argument("--model", default="",
                    help="mlx: model folder; openrouter: model id, e.g. qwen/qwen3.8-flash; ollama: model tag")
    ap.add_argument("--provider", default="Featherless", help="openrouter: the one provider to use (no fallback)")
    ap.add_argument("--model-sampling", action="store_true",
                    help="openrouter: send no temperature/top_p/top_k/min_p/presence (provider fixes sampling)")
    ap.add_argument("--quant", default="", help="openrouter: required precision, e.g. fp8 or bf16")
    ap.add_argument("--drop-min-p", action="store_true",
                    help="openrouter: leave min_p out, for a provider that does not accept it (tuned mode changes)")
    ap.add_argument("--name", required=True)
    ap.add_argument("--host", default="http://127.0.0.1:8197")
    ap.add_argument("--items", required=True)
    ap.add_argument("--mode", choices=list(MODES), required=True)
    ap.add_argument("--sampling", choices=["qwen", "gemma", "inkling"], default="qwen",
                    help="recommended sampling for think/nothink (tuned is the same for all models)")
    ap.add_argument("--nothink-effort", default="",
                    help="for a model whose thinking cannot be switched off (Inkling): run the thinking-off modes "
                         "(nothink, tuned, plain) with this reasoning effort instead, e.g. minimal")
    ap.add_argument("--num-ctx", type=int, default=0, help="ollama: context length sent with every request")
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--effort", default="medium",
                    help="reasoning_effort in think mode; Qwen4's template accepts only off/low/high/xhigh (use high)")
    ap.add_argument("--system-file", default="", help="use this file as the tuned-mode system prompt instead of system_he.txt")
    a = ap.parse_args()
    m = dict(MODES[a.mode])
    if a.system_file:
        m["system"] = Path(a.system_file).read_text(encoding="utf-8").strip()
    if a.mode in ("think", "think_tuned"):
        m["kwargs"] = {**m["kwargs"], "reasoning_effort": a.effort}
    if a.sampling == "gemma" and a.mode != "tuned":
        m.update(GEMMA)
    if a.sampling == "inkling" and a.mode in ("think", "nothink"):
        m.update(INKLING)
    if a.nothink_effort and a.mode != "think":
        m["kwargs"] = {"enable_thinking": True, "reasoning_effort": a.nothink_effort}

    if a.backend == "openrouter":
        openrouter_key()  # fail before creating an empty results file
    items = [json.loads(l) for l in open(a.items, encoding="utf-8")]
    section = items[0]["section"]
    out = Path(f"results/{a.name}__{section}__{a.mode}.jsonl")
    out.parent.mkdir(exist_ok=True)
    done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    jobs = [it for it in items if it["id"] not in done]
    print(f"{out.name}: {len(jobs)} to run ({len(done)} done)", flush=True)
    t_start, n, toks = time.time(), 0, 0
    with open(out, "a", encoding="utf-8") as f:
        for it, r in {"mlx": run_mlx, "server": run_server, "openrouter": run_openrouter,
                      "ollama": run_ollama}[a.backend](a, m, jobs):
            f.write(json.dumps({"id": it["id"], "section": section, "part": it["part"], "kind": it["kind"],
                                "model": a.name, "mode": a.mode, "question": it["question"], "gold": it["gold"], **r},
                               ensure_ascii=False) + "\n")
            f.flush()
            n, toks = n + 1, toks + r["gen_tokens"]
            el = time.time() - t_start
            print(f"  {n}/{len(jobs)}  {it['id']}  {r['gen_tokens']} tok  {toks / el:.0f} tok/s total  "
                  f"ETA {el / n * (len(jobs) - n) / 60:.0f} min", flush=True)
    print("DONE", out, f"{(time.time() - t_start) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
