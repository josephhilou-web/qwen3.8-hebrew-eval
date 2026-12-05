"""Grading of the Hebrew knowledge questions (items/knowledge.jsonl) — added 2026-12-04 for Qwen4 vs Qwen3.8.

  build  -> <dir>/answers_blind.txt: every model's answer to every question, shuffled together, each under an
            anonymous id (model hidden), with the gold answer. Key -> <dir>/key.json
  tally  -> reads <dir>/scores_*.json (one file per independent judge; a list of
            {"aid", "verdict": "correct" | "partial" | "wrong", "why"}), and reports per model: score (correct = 1,
            partial = 0.5, averaged over judges), by part, false-premise questions handled, answers with foreign
            letters, an exact-form cross-check against `accept`, and paired sign tests between models.
Usage:
  python grade_knowledge.py build --mode tuned --dir judge/knowledge_tuned
  python grade_knowledge.py tally --dir judge/knowledge_tuned
"""
import argparse
import json
import random
import re
from collections import defaultdict
from math import comb
from pathlib import Path

ITEMS = {i["id"]: i for i in map(json.loads, open("items/knowledge.jsonl", encoding="utf-8"))}
NIQQUD = re.compile(r"[֑-ׇ]")
FOREIGN = {"arabic": re.compile(r"[؀-ۿ]"), "cjk": re.compile(r"[぀-ヿ一-鿿가-힯]"),
           "cyrillic": re.compile(r"[Ѐ-ӿ]")}
LATIN_WORD = re.compile(r"[A-Za-z]{3,}")


def norm(s):
    s = NIQQUD.sub("", s or "")
    for a, b in [("״", '"'), ("׳", "'"), ("־", "-"), ("–", "-"), ("—", "-")]:
        s = s.replace(a, b)
    return s


def exact(it, ans):
    acc = it.get("accept") or []
    return None if not acc else any(norm(a) in norm(ans) for a in acc)


def foreign(ans):
    hits = [k for k, rx in FOREIGN.items() if rx.search(ans or "")]
    lat = [w for w in LATIN_WORD.findall(ans or "") if w not in {"Fe"}]
    return hits + (["latin"] if lat else [])


def build(a):
    J = Path(a.dir)
    rows = []
    for m in a.models:
        for r in map(json.loads, open(f"results/{m}__knowledge__{a.mode}.jsonl", encoding="utf-8")):
            rows.append((m, r["id"], (r["answer"] or "").strip(), bool(r.get("truncated"))))
    random.Random(4).shuffle(rows)
    J.mkdir(parents=True, exist_ok=True)
    key, out = {"_mode": a.mode}, []
    for k, (m, qid, ans, trunc) in enumerate(rows):
        aid = f"k{k:03d}"
        key[aid] = {"model": m, "id": qid}
        it = ITEMS[qid]
        out += [f"################ {aid}", f"שאלה: {it['question']}", f"תשובת ייחוס: {it['gold']}",
                "-------- תשובת המודל:", (ans or "(ריק)") + ("\n[נקטע]" if trunc else ""), ""]
    (J / "answers_blind.txt").write_text("\n".join(out), encoding="utf-8")
    (J / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(rows), "answers ->", J / "answers_blind.txt")


def sign(w, l):
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


def tally(a):
    J = Path(a.dir)
    key = json.loads((J / "key.json").read_text(encoding="utf-8"))
    mode = key.pop("_mode")
    judges = sorted(J.glob("scores_*.json"))
    val = {"correct": 1.0, "partial": 0.5, "wrong": 0.0}
    per = defaultdict(list)  # aid -> scores from each judge
    for f in judges:
        for s in json.loads(f.read_text(encoding="utf-8")):
            per[s["aid"]].append(val[s["verdict"]])
    models = sorted({k["model"] for k in key.values()})
    answers = {m: {r["id"]: r for r in map(json.loads, open(f"results/{m}__knowledge__{mode}.jsonl", encoding="utf-8"))}
               for m in models}
    score = {m: {} for m in models}
    for aid, k in key.items():
        if per.get(aid):
            score[k["model"]][k["id"]] = sum(per[aid]) / len(per[aid])
    parts = sorted({it["part"] for it in ITEMS.values()})
    summ = {"mode": mode, "judges": [f.name for f in judges], "n_items": len(ITEMS), "models": {}}
    for m in models:
        sc = score[m]
        ex = [exact(ITEMS[q], answers[m][q]["answer"]) for q in ITEMS]
        summ["models"][m] = {
            "score": round(sum(sc.values()), 1), "pct": round(100 * sum(sc.values()) / len(ITEMS), 1),
            "by_part": {p: f"{sum(v for q, v in sc.items() if ITEMS[q]['part'] == p):g}/"
                           f"{sum(1 for q in ITEMS if ITEMS[q]['part'] == p)}" for p in parts},
            "exact_form_match": f"{sum(1 for e in ex if e)}/{sum(1 for e in ex if e is not None)}",
            "foreign_letters": {q: foreign(answers[m][q]["answer"]) for q in ITEMS if foreign(answers[m][q]["answer"])},
            "median_words": sorted(len((answers[m][q]["answer"] or "").split()) for q in ITEMS)[len(ITEMS) // 2],
        }
    pairs = {}
    for i, x in enumerate(models):
        for y in models[i + 1:]:
            w = sum(1 for q in ITEMS if score[x].get(q, 0) > score[y].get(q, 0))
            l = sum(1 for q in ITEMS if score[x].get(q, 0) < score[y].get(q, 0))
            pairs[f"{x} vs {y}"] = {"wins": w, "losses": l, "sign_p": round(sign(w, l), 4)}
    summ["pairs"] = pairs
    if len(judges) >= 2:  # judge agreement on the verdict
        same = sum(1 for v in per.values() if len(v) >= 2 and len(set(v)) == 1)
        summ["judge_agreement"] = f"{same}/{sum(1 for v in per.values() if len(v) >= 2)}"
    # the original rounds (judge/knowledge_<mode>) keep their file names; any other round is named after its folder
    out = Path(f"results/knowledge_summary_{mode if J.name == f'knowledge_{mode}' else J.name}.json")
    out.write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summ, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "tally"])
    ap.add_argument("--mode", default="tuned")
    ap.add_argument("--dir", default="judge/knowledge_tuned")
    ap.add_argument("--models", nargs="+", default=["qwen38-27b", "qwen38-flash-next", "qwen4-35b-a3b"])
    a = ap.parse_args()
    build(a) if a.cmd == "build" else tally(a)
