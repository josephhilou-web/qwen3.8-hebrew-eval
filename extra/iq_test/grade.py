"""Grade results/iq_*.jsonl: final 'ANSWER:' line (or last \\boxed{}), compared by kind. Prints a table."""
import json, re, glob
from fractions import Fraction
from collections import defaultdict

items = {d["id"]: d for f in ("items.jsonl", "items_hard.jsonl") for d in map(json.loads, open(f))}
def final(ans):
    m = re.findall(r"ANSWER\s*[:：]\s*(.+)", ans or "", re.I)
    if m: return m[-1].strip()
    m = re.findall(r"\\boxed\{([^{}]+)\}", ans or "")
    return m[-1].strip() if m else None
def clean(s):
    s = re.sub(r"\\boxed\{(.*)\}", r"\1", s); s = re.sub(r"\\text\{(.*?)\}", r"\1", s)
    return s.strip().strip("*`'\".$ ").rstrip(".")
def num(s):
    s = clean(s).replace(",", "").replace("°", " ").replace("\\circ", " ").replace("^", " ")
    m = re.search(r"-?\d+(\.\d+)?(\s*/\s*\d+)?", s)
    if not m: return None
    return Fraction(m.group(0).replace(" ", ""))
def frac(s):
    s = clean(s); m = re.search(r"\\d?frac\{(\d+)\}\{(\d+)\}", s)
    if m: return Fraction(int(m.group(1)), int(m.group(2)))
    return num(s)
def correct(it, got):
    if got is None: return False
    k, gold = it["kind"], it["answer"]
    if k in ("int", "num"): return num(got) == Fraction(gold)
    if k == "frac": return frac(got) == Fraction(gold)
    g = clean(got)
    if it["cat"] == "code": return g.strip("`").strip() == gold
    return g.lower() == gold.lower() or (len(gold) > 2 and gold.lower() in g.lower().split())
names = {"q27": "Qwen3.8-27B", "fn": "Qwen3.8-Flash-Next", "q4": "Qwen4-35B-A3B", "gemma": "Gemma-4-26B-A4B",
         "inkling": "Inkling-2-Mini", "qmax": "Qwen4-Max (closed)"}
summary = {}
import sys
pre = sys.argv[1] if len(sys.argv) > 1 else "iq"
for f in sorted(glob.glob(f"results/{pre}_*.jsonl")):
    n = f.split(pre + "_")[1][:-6]
    rows = [d for d in map(json.loads, open(f)) if "error" not in d]
    errs = sum(1 for d in map(json.loads, open(f)) if "error" in d)
    ok = [correct(items[d["id"]], final(d["answer"])) for d in rows]
    bycat = defaultdict(list)
    for d, o in zip(rows, ok): bycat[items[d["id"]]["cat"]].append(o)
    perq = defaultdict(list)
    for d, o in zip(rows, ok): perq[d["id"]].append(o)
    summary[n] = dict(n=len(rows), errors=errs, acc=round(100 * sum(ok) / max(len(ok), 1), 1),
                      cats={c: f"{sum(v)}/{len(v)}" for c, v in sorted(bycat.items())},
                      trunc=sum(d["truncated"] for d in rows), tokens=round(sum(d["gen_tokens"] or 0 for d in rows) / max(len(rows), 1)),
                      cost=round(sum(d["cost"] or 0 for d in rows), 2), sec=round(sum(d["seconds"] for d in rows) / max(len(rows), 1)),
                      always_wrong=[q for q, v in sorted(perq.items()) if not any(v)])
for n, s in sorted(summary.items(), key=lambda x: -x[1]["acc"]):
    print(f"{names.get(n, n):22} {s['acc']:5}%  n={s['n']} err={s['errors']} trunc={s['trunc']} tok={s['tokens']} sec={s['sec']} ${s['cost']}  {s['cats']}  wrong-all: {s['always_wrong']}")
json.dump(summary, open(f"summary_{pre}.json", "w"), indent=1)
