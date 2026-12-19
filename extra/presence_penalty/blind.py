"""build: blind file for one model's seed-0 answers (conditions shown as A-D, shuffled per task, balanced positions).
tally: errors per 100 words, fluency, task, rank per condition from judge/<name>/scores_*.json"""
import json, random, sys
from itertools import permutations
from collections import Counter, defaultdict
from pathlib import Path
from math import comb

CONDS = ["d15", "d0", "t0", "t15"]
cmd, name = sys.argv[1], sys.argv[2]
J = Path(f"judge/{name}"); J.mkdir(parents=True, exist_ok=True)
items = [json.loads(l) for l in open("writing.jsonl", encoding="utf-8")]
if cmd == "build":
    ans = {(d["cond"], d["id"]): d for d in map(json.loads, open(f"results/{name}.jsonl", encoding="utf-8")) if d["seed"] == 0}
    perms = list(permutations(range(4))); random.Random(17).shuffle(perms)
    key, out = {}, []
    for it, order in zip(items, perms):
        shown = [CONDS[k] for k in order]; key[it["id"]] = dict(zip("ABCD", shown))
        out += [f"################ task {it['id']}", f"משימה: {it['question']}"] + ([f"(תשובת ייחוס: {it['gold']}"+")"] if it["gold"] else [])
        for lab, c in zip("ABCD", shown):
            d = ans[(c, it["id"])]
            out += [f"-------- {lab}:", (d["answer"] or "(ריק)") + ("\n[נקטע באמצע: הגיע למגבלת האורך]" if d["truncated"] else "")]
        out.append("")
    (J / "writing_blind.txt").write_text("\n".join(out), encoding="utf-8")
    (J / "key.json").write_text(json.dumps(key, indent=1))
    print("positions:", {c: Counter(l for k in key.values() for l, cc in k.items() if cc == c) for c in CONDS})
else:
    key = json.loads((J / "key.json").read_text())
    ans = {(d["cond"], d["id"]): d for d in map(json.loads, open(f"results/{name}.jsonl", encoding="utf-8")) if d["seed"] == 0}
    S = defaultdict(lambda: Counter())
    pertask = defaultdict(dict)  # (judge, task) -> cond -> errors per word
    for jf in sorted(J.glob("scores_*.json")):
        for t in json.load(open(jf)):
            k = key[t["task"]]
            for lab, c in k.items():
                e = len(t[lab]["errors"]); w = len(ans[(c, t["task"])]["answer"].split())
                S[c]["err"] += e; S[c]["words"] += w; S[c]["flu"] += t[lab]["fluency"]; S[c]["task"] += t[lab]["task"]; S[c]["n"] += 1
                S[c]["rank"] += t["rank"].index(lab) + 1; S[c]["best"] += t["best"] == lab
                for er in t[lab]["errors"]: S[c]["type_" + er["type"]] += 1
                pertask[(jf.name, t["task"])][c] = e / max(w, 1)
    res = {c: {"err_per_100w": round(100 * S[c]["err"] / S[c]["words"], 2), "errors": S[c]["err"], "words_judged": S[c]["words"],
               "fluency": round(S[c]["flu"] / S[c]["n"], 2), "task": round(S[c]["task"] / S[c]["n"], 2),
               "mean_rank": round(S[c]["rank"] / S[c]["n"], 2), "best": S[c]["best"],
               "types": {k[5:]: v for k, v in S[c].items() if k.startswith("type_")}} for c in CONDS}
    def sign(a, b):  # tasks where a has a lower error rate than b, averaged over judges; two-sided sign test
        w = l = 0
        for it in items:
            ra = [v[a] for (jn, t), v in pertask.items() if t == it["id"]]; rb = [v[b] for (jn, t), v in pertask.items() if t == it["id"]]
            ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
            w += ma < mb; l += ma > mb
        n = w + l; p = min(1, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1
        return f"{w}-{l} (p={p:.3f})"
    res["pairs"] = {"d0 vs d15": sign("d0", "d15"), "t15 vs t0": sign("t15", "t0"), "t0 vs d15": sign("t0", "d15")}
    print(json.dumps(res, indent=1, ensure_ascii=False))
    (J / "summary.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
