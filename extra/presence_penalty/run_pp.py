"""Presence-penalty test: the 16 public Hebrew writing tasks, 2x2 design per model.
  d15 = Qwen default thinking-off sampling (temp 0.7, top_p 0.8, top_k 20, presence 1.5), no system prompt
  d0  = the same with presence 0            <- only the penalty changes
  t0  = tuned (Hebrew system prompt, temp 0.3, top_p 0.95, top_k 20, min_p 0.05 if the provider accepts it, presence 0)
  t15 = the same with presence 1.5          <- only the penalty changes
Seeds 0,1,2. Hosted on OpenRouter, pinned provider, require_parameters (a provider that would drop a setting refuses).
Usage: python run_pp.py --model qwen/qwen3.8-27b --provider Crusoe --quant bf16 --name q27
"""
import argparse, json, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

SYS = Path("system_he.txt").read_text(encoding="utf-8").strip()
COND = {"d15": dict(temperature=0.7, top_p=0.8, top_k=20, presence_penalty=1.5, sys=False),
        "d0":  dict(temperature=0.7, top_p=0.8, top_k=20, presence_penalty=0.0, sys=False),
        "t0":  dict(temperature=0.3, top_p=0.95, top_k=20, min_p=0.05, presence_penalty=0.0, sys=True),
        "t15": dict(temperature=0.3, top_p=0.95, top_k=20, min_p=0.05, presence_penalty=1.5, sys=True)}
KEY = (Path.home() / ".config/openrouter/key").read_text().strip()

ap = argparse.ArgumentParser()
ap.add_argument("--model"); ap.add_argument("--provider"); ap.add_argument("--quant", default="")
ap.add_argument("--name"); ap.add_argument("--no-min-p", action="store_true"); ap.add_argument("--seeds", default="0,1,2")
a = ap.parse_args()
items = [json.loads(l) for l in open("writing.jsonl", encoding="utf-8")]

def one(job):
    cond, seed, it = job
    c = dict(COND[cond]); use_sys = c.pop("sys")
    if a.no_min_p: c.pop("min_p", None)
    msgs = ([{"role": "system", "content": SYS}] if use_sys else []) + [{"role": "user", "content": it["question"]}]
    body = {"model": a.model, "messages": msgs, "max_tokens": 4000, "seed": seed, **c, "reasoning": {"enabled": False},
            "provider": {"order": [a.provider], "allow_fallbacks": False, "require_parameters": True,
                         **({"quantizations": [a.quant]} if a.quant else {})}}
    for attempt in range(8):
        try:
            r = requests.post("https://openrouter.ai/api/v1/chat/completions", timeout=900,
                              headers={"Authorization": f"Bearer {KEY}", "X-Title": "hebrew-eval"}, json=body).json()
        except Exception as e:
            r = {"error": {"message": str(e)}}
        if r.get("choices"): break
        if attempt == 7: raise RuntimeError(f"{cond} {seed} {it['id']}: {r.get('error')}")
        time.sleep(min(120, 5 * 2 ** attempt))
    ch = r["choices"][0]
    return {"cond": cond, "seed": seed, "id": it["id"], "answer": (ch["message"].get("content") or "").strip(),
            "truncated": ch.get("finish_reason") == "length", "gen_tokens": r["usage"]["completion_tokens"],
            "provider": r.get("provider", "")}

out = Path(f"results/{a.name}.jsonl")
done = {(d["cond"], d["seed"], d["id"]) for d in map(json.loads, open(out))} if out.exists() else set()
jobs = [(c, int(s), it) for s in a.seeds.split(",") for c in COND for it in items if (c, int(s), it["id"]) not in done]
print(a.name, len(jobs), "jobs", flush=True)
with ThreadPoolExecutor(8) as ex, open(out, "a", encoding="utf-8") as f:
    for i, d in enumerate(ex.map(one, jobs), 1):
        f.write(json.dumps(d, ensure_ascii=False) + "\n"); f.flush()
        if i % 24 == 0: print(a.name, i, "/", len(jobs), flush=True)
print(a.name, "DONE")
