"""Run the reasoning test on one hosted model (OpenRouter, pinned provider), thinking on, 3 runs per question."""
import argparse, json, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

KEY = (Path.home() / ".config/openrouter/key").read_text().strip()
TAIL = "\n\nThink carefully. On the last line of your reply write exactly: ANSWER: <your final answer>"
ap = argparse.ArgumentParser()
ap.add_argument("--model"); ap.add_argument("--provider"); ap.add_argument("--quant", default=""); ap.add_argument("--name")
ap.add_argument("--reasoning", default='{"effort": "high"}'); ap.add_argument("--samp", default='{}')
ap.add_argument("--items", default="items.jsonl"); ap.add_argument("--seeds", default="0,1,2"); ap.add_argument("--parallel", type=int, default=12)
a = ap.parse_args()
items = [json.loads(l) for l in open(a.items)]

def one(job):
    seed, it = job
    body = {"model": a.model, "messages": [{"role": "user", "content": it["question"] + TAIL}], "max_tokens": 16000,
            "seed": seed, "reasoning": json.loads(a.reasoning), **json.loads(a.samp),
            "provider": {"order": [a.provider], "allow_fallbacks": False, "require_parameters": True,
                         **({"quantizations": [a.quant]} if a.quant else {})}}
    t0 = time.time()
    for attempt in range(8):
        try:
            r = requests.post("https://openrouter.ai/api/v1/chat/completions", timeout=1800,
                              headers={"Authorization": f"Bearer {KEY}", "X-Title": "reasoning-check"}, json=body).json()
        except Exception as e:
            r = {"error": {"message": str(e)}}
        if r.get("choices"): break
        if attempt == 7: return {"id": it["id"], "seed": seed, "error": str(r.get("error"))}
        time.sleep(min(120, 5 * 2 ** attempt))
    ch = r["choices"][0]; u = r.get("usage", {})
    return {"id": it["id"], "seed": seed, "answer": (ch["message"].get("content") or "").strip(),
            "thinking_chars": len(ch["message"].get("reasoning") or ""), "truncated": ch.get("finish_reason") == "length",
            "gen_tokens": u.get("completion_tokens"), "cost": u.get("cost"), "seconds": round(time.time() - t0, 1),
            "provider": r.get("provider", "")}

out = Path(f"results/{a.name}.jsonl")
done = {(d["id"], d["seed"]) for d in map(json.loads, open(out)) if "error" not in d} if out.exists() else set()
jobs = [(int(s), it) for s in a.seeds.split(",") for it in items if (it["id"], int(s)) not in done]
print(a.name, len(jobs), "jobs", flush=True)
with ThreadPoolExecutor(a.parallel) as ex, open(out, "a") as f:
    for i, d in enumerate(ex.map(one, jobs), 1):
        f.write(json.dumps(d) + "\n"); f.flush()
        if i % 20 == 0: print(a.name, i, "/", len(jobs), flush=True)
print(a.name, "DONE")
