"""build: judge/writing_blind.txt with four versions per task (orig, pq, pg, pd) as A-D, shuffled per task, balanced.
tally: errors per 100 words, fluency, task, rank per version; sign tests against the original."""
import json, random, sys
from itertools import permutations
from collections import Counter, defaultdict
from pathlib import Path
from math import comb

V = ["orig", "pq", "pg", "pd"]
J = Path("judge"); J.mkdir(exist_ok=True)
items = [json.loads(l) for l in open("../local_fix/writing.jsonl", encoding="utf-8")]
ans = {("orig", d["id"]): d["answer"] for d in map(json.loads, open("../local_fix/results/q27_local.jsonl", encoding="utf-8"))
       if d["cond"] == "t0" and d["seed"] == 0}
ans.update({(d["layer"], d["id"]): d["final"] for d in map(json.loads, open("results/proof_final.jsonl", encoding="utf-8"))})
if sys.argv[1] == "build":
    perms = list(permutations(range(4))); random.Random(23).shuffle(perms)
    key, out = {}, []
    for it, order in zip(items, perms):
        shown = [V[k] for k in order]; key[it["id"]] = dict(zip("ABCD", shown))
        out += [f"################ task {it['id']}", f"משימה: {it['question']}"] + ([f"(תשובת ייחוס: {it['gold']})"] if it["gold"] else [])
        for lab, c in zip("ABCD", shown):
            out += [f"-------- {lab}:", ans[(c, it["id"])] or "(ריק)"]
        out.append("")
    (J / "writing_blind.txt").write_text("\n".join(out), encoding="utf-8")
    (J / "key.json").write_text(json.dumps(key, indent=1))
    print("positions:", {c: dict(Counter(l for k in key.values() for l, cc in k.items() if cc == c)) for c in V})
else:
    key = json.loads((J / "key.json").read_text())
    S = defaultdict(Counter); pertask = defaultdict(dict); perjudge = defaultdict(Counter)
    for jf in sorted(J.glob("scores_*.json")):
        for t in json.load(open(jf)):
            for lab, c in key[t["task"]].items():
                e = len(t[lab]["errors"]); w = len(ans[(c, t["task"])].split())
                S[c]["err"] += e; S[c]["words"] += w; S[c]["flu"] += t[lab]["fluency"]; S[c]["task"] += t[lab]["task"]; S[c]["n"] += 1
                S[c]["rank"] += t["rank"].index(lab) + 1; S[c]["best"] += t["best"] == lab
                perjudge[(jf.stem, c)]["err"] += e; perjudge[(jf.stem, c)]["words"] += w
                for er in t[lab]["errors"]: S[c]["type_" + er["type"]] += 1
                pertask[(jf.name, t["task"])][c] = e / max(w, 1)
    res = {c: {"err_per_100w": round(100 * S[c]["err"] / S[c]["words"], 2), "errors": S[c]["err"],
               "fluency": round(S[c]["flu"] / S[c]["n"], 2), "task": round(S[c]["task"] / S[c]["n"], 2),
               "mean_rank": round(S[c]["rank"] / S[c]["n"], 2), "best": S[c]["best"],
               "per_judge": {j: round(100 * v["err"] / v["words"], 2) for (j, cc), v in perjudge.items() if cc == c},
               "types": {k[5:]: v for k, v in S[c].items() if k.startswith("type_")}} for c in V}
    def sign(a, b):
        w = l = 0
        for it in items:
            ra = [v[a] for (jn, t), v in pertask.items() if t == it["id"]]; rb = [v[b] for (jn, t), v in pertask.items() if t == it["id"]]
            ma, mb = sum(ra) / len(ra), sum(rb) / len(rb); w += ma < mb; l += ma > mb
        n = w + l; p = min(1, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1
        return f"{w}-{l} (p={p:.3f})"
    res["pairs"] = {f"{x} vs orig": sign(x, "orig") for x in ["pq", "pg", "pd"]}
    print(json.dumps(res, indent=1, ensure_ascii=False))
    (J / "summary.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
