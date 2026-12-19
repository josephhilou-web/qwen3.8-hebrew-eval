"""Blind judging for the local test. Each model's seed-0 answers are split by family:
  D = default sampling: d15, d0, d15b      T = tuned settings: t0, t15, t0b
build <name> <D|T>: judge/<name>_<fam>/writing_blind.txt (labels A-C shuffled per task, positions balanced) + key.json
tally <name> <D|T>: errors per 100 words, fluency, task, rank, sign tests from scores_*.json"""
import json, random, sys
from itertools import permutations
from collections import Counter, defaultdict
from pathlib import Path
from math import comb

FAM = {"D": ["d15", "d0", "d15b"], "T": ["t0", "t15", "t0b"]}
PAIRS = {"D": [("d0", "d15"), ("d15b", "d15"), ("d15b", "d0")], "T": [("t15", "t0"), ("t0b", "t0"), ("t0b", "t15")]}
cmd, name, fam = sys.argv[1], sys.argv[2], sys.argv[3]
CONDS = FAM[fam]
J = Path(f"judge/{name}_{fam}"); J.mkdir(parents=True, exist_ok=True)
items = [json.loads(l) for l in open("writing.jsonl", encoding="utf-8")]
ans = {(d["cond"], d["id"]): d for d in map(json.loads, open(f"results/{name}.jsonl", encoding="utf-8")) if d["seed"] == 0}
LAB = "ABC"
if cmd == "build":
    perms = list(permutations(range(3))) * 3; random.Random(17 + (fam == "T")).shuffle(perms)
    key, out = {}, []
    for it, order in zip(items, perms):
        shown = [CONDS[k] for k in order]; key[it["id"]] = dict(zip(LAB, shown))
        out += [f"################ task {it['id']}", f"משימה: {it['question']}"] + ([f"(תשובת ייחוס: {it['gold']}" + ")"] if it["gold"] else [])
        for lab, c in zip(LAB, shown):
            d = ans[(c, it["id"])]
            out += [f"-------- {lab}:", (d["answer"] or "(ריק)") + ("\n[נקטע באמצע: הגיע למגבלת האורך]" if d["truncated"] else "")]
        out.append("")
    (J / "writing_blind.txt").write_text("\n".join(out), encoding="utf-8")
    (J / "key.json").write_text(json.dumps(key, indent=1))
    print(J, "positions:", {c: dict(Counter(l for k in key.values() for l, cc in k.items() if cc == c)) for c in CONDS})
else:
    key = json.loads((J / "key.json").read_text())
    S = defaultdict(Counter)
    pertask = defaultdict(dict)
    perjudge = defaultdict(Counter)
    for jf in sorted(J.glob("scores_*.json")):
        for t in json.load(open(jf)):
            for lab, c in key[t["task"]].items():
                e = len(t[lab]["errors"]); w = len(ans[(c, t["task"])]["answer"].split())
                S[c]["err"] += e; S[c]["words"] += w; S[c]["flu"] += t[lab]["fluency"]; S[c]["task"] += t[lab]["task"]; S[c]["n"] += 1
                S[c]["rank"] += t["rank"].index(lab) + 1; S[c]["best"] += t["best"] == lab
                perjudge[(jf.stem, c)]["err"] += e; perjudge[(jf.stem, c)]["words"] += w
                for er in t[lab]["errors"]: S[c]["type_" + er["type"]] += 1
                pertask[(jf.name, t["task"])][c] = e / max(w, 1)
    res = {c: {"err_per_100w": round(100 * S[c]["err"] / S[c]["words"], 2), "errors": S[c]["err"],
               "fluency": round(S[c]["flu"] / S[c]["n"], 2), "task": round(S[c]["task"] / S[c]["n"], 2),
               "mean_rank": round(S[c]["rank"] / S[c]["n"], 2), "best": S[c]["best"],
               "per_judge": {j: round(100 * v["err"] / v["words"], 2) for (j, cc), v in perjudge.items() if cc == c},
               "types": {k[5:]: v for k, v in S[c].items() if k.startswith("type_")}} for c in CONDS}
    def sign(a, b):  # tasks where a has a lower error rate than b, averaged over judges; two-sided sign test
        w = l = 0
        for it in items:
            ra = [v[a] for (jn, t), v in pertask.items() if t == it["id"]]; rb = [v[b] for (jn, t), v in pertask.items() if t == it["id"]]
            ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
            w += ma < mb; l += ma > mb
        n = w + l; p = min(1, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1
        return f"{w}-{l} (p={p:.3f})"
    res["pairs"] = {f"{a} vs {b}": sign(a, b) for a, b in PAIRS[fam]}
    print(json.dumps(res, indent=1, ensure_ascii=False))
    (J / "summary.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
