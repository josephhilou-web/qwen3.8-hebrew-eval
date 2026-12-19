"""Local check of two Hebrew fixes on the user's own builds, 16 public writing tasks, thinking off.
Conditions:  d15 = Qwen default sampling (temp 0.7, top_p 0.8, top_k 20, presence 1.5)   d0 = same, presence 0
             d15b = d15 + foreign-script token block
             t0  = tuned (Hebrew system prompt, temp 0.3, top_p 0.95, top_k 20, min_p 0.05, presence 0)
             t15 = tuned, presence 1.5                                                   t0b = t0 + block
Backends: server = llama-server (Flash-Next GGUF; presence penalty over llama.cpp's default last 64 tokens)
          mlx    = mlx_lm BatchGenerator, groups of exactly 8 (27B 8-bit; presence window 4096, as in the published run)
"""
import argparse, json, time
from pathlib import Path

SYS = Path("system_he.txt").read_text(encoding="utf-8").strip()
D = dict(temp=0.7, top_p=0.8, top_k=20, min_p=0.0, sys=False)
T = dict(temp=0.3, top_p=0.95, top_k=20, min_p=0.05, sys=True)
COND = {"d15": {**D, "pres": 1.5, "block": False}, "d0": {**D, "pres": 0.0, "block": False}, "d15b": {**D, "pres": 1.5, "block": True},
        "t0": {**T, "pres": 0.0, "block": False}, "t15": {**T, "pres": 1.5, "block": False}, "t0b": {**T, "pres": 0.0, "block": True}}
ap = argparse.ArgumentParser()
ap.add_argument("--backend", choices=["server", "mlx"]); ap.add_argument("--host", default="http://127.0.0.1:8197")
ap.add_argument("--model", default=""); ap.add_argument("--name"); ap.add_argument("--ban")
ap.add_argument("--conds", default="d15,d0,d15b,t0,t15,t0b"); ap.add_argument("--seeds", default="0")
a = ap.parse_args()
items = [json.loads(l) for l in open("writing.jsonl", encoding="utf-8")]
BAN = json.load(open(a.ban))
out = Path(f"results/{a.name}.jsonl"); out.parent.mkdir(exist_ok=True)
done = {(d["cond"], d["seed"], d["id"]) for d in map(json.loads, open(out))} if out.exists() else set()
def msgs(c, it): return ([{"role": "system", "content": SYS}] if c["sys"] else []) + [{"role": "user", "content": it["question"]}]

def write(f, cond, seed, it, ans, toks, trunc, sec):
    f.write(json.dumps({"cond": cond, "seed": seed, "id": it["id"], "answer": ans.strip(), "gen_tokens": toks,
                        "truncated": trunc, "seconds": round(sec, 1)}, ensure_ascii=False) + "\n"); f.flush()

if a.backend == "server":
    import requests
    from concurrent.futures import ThreadPoolExecutor
    bias = [[i, False] for i in BAN]
    def one(job):
        cond, seed, it = job; c = COND[cond]; t0 = time.time()
        body = {"messages": msgs(c, it), "max_tokens": 4000, "temperature": c["temp"], "top_p": c["top_p"], "top_k": c["top_k"],
                "min_p": c["min_p"], "presence_penalty": c["pres"], "seed": seed, "chat_template_kwargs": {"enable_thinking": False},
                **({"logit_bias": bias} if c["block"] else {})}
        r = requests.post(a.host + "/v1/chat/completions", json=body, timeout=3600).json()
        ch = r["choices"][0]
        return cond, seed, it, ch["message"].get("content") or "", r["usage"]["completion_tokens"], ch["finish_reason"] == "length", time.time() - t0
    jobs = [(c, int(s), it) for s in a.seeds.split(",") for c in a.conds.split(",") for it in items if (c, int(s), it["id"]) not in done]
    print(a.name, len(jobs), "jobs", flush=True)
    with ThreadPoolExecutor(8) as ex, open(out, "a", encoding="utf-8") as f:
        for i, r in enumerate(ex.map(one, jobs), 1):
            write(f, *r)
            if i % 16 == 0: print(a.name, i, "/", len(jobs), flush=True)
else:
    import gc
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import BatchGenerator
    from mlx_lm.sample_utils import make_logits_processors, make_sampler
    model, tok = load(a.model)
    # longest answers first inside each condition, so each group of 8 has similar lengths
    with open(out, "a", encoding="utf-8") as f:
        for s in map(int, a.seeds.split(",")):
            for cond in a.conds.split(","):
                c = COND[cond]
                todo = [it for it in items if (cond, s, it["id"]) not in done]
                sampler = make_sampler(temp=c["temp"], top_p=c["top_p"], top_k=c["top_k"], min_p=c["min_p"])
                procs = make_logits_processors(logit_bias={i: -1e9 for i in BAN} if c["block"] else None,
                                               presence_penalty=c["pres"] or None, presence_context_size=4096)
                for b in range(0, len(todo), 8):
                    part = todo[b:b + 8]
                    mx.random.seed(1000 * s + b)
                    gen = BatchGenerator(model, stop_tokens=[[t] for t in tok.eos_token_ids], sampler=sampler,
                                         logits_processors=procs or None, completion_batch_size=8, prefill_batch_size=8)
                    prompts = [tok.apply_chat_template(msgs(c, it), add_generation_prompt=True, tokenize=True, enable_thinking=False) for it in part]
                    uids = gen.insert(prompts, [4000] * len(prompts))
                    meta = dict(zip(uids, part)); toks = {u: [] for u in uids}; t0 = time.time(); step = 0
                    while responses := gen.next_generated():
                        step += 1
                        if step % 256 == 0: mx.clear_cache()
                        for r in responses:
                            if r.finish_reason != "stop": toks[r.uid].append(int(r.token))
                            if r.finish_reason is None: continue
                            ids = toks.pop(r.uid); text = tok.decode(ids)
                            if "</think>" in text: text = text.split("</think>", 1)[1]
                            write(f, cond, s, meta[r.uid], text, len(ids), r.finish_reason == "length", time.time() - t0)
                    gen.close(); del gen; gc.collect(); mx.clear_cache()
                    print(a.name, "seed", s, cond, "batch", b // 8 + 1, "done", round(time.time() - t0), "s", flush=True)
print(a.name, "DONE")
