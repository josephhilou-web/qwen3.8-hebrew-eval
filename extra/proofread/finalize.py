"""Applies two fixes found after the run, the same way to every layer, and writes results/proof_final.jsonl:
1. niqqud guard: all three proofreaders stripped the vowel marks from the niqqud task. If the original has niqqud and
   the correction keeps less than 80% of it, the original is kept ("niqqud removed").
2. proofread.py's clean() dropped a first line ending in ':' with 'מתוקן' as a model preamble, but in open_he-3 that
   line is part of Qwen's own answer. If the original starts with the dropped line, it is put back."""
import json, re

NIQ = re.compile(r"[֑-ׇ]")
orig = {d["id"]: d["answer"] for d in map(json.loads, open("../local_fix/results/q27_local.jsonl", encoding="utf-8"))
        if d["cond"] == "t0" and d["seed"] == 0}
with open("results/proof_final.jsonl", "w", encoding="utf-8") as f:
    for d in map(json.loads, open("results/proof.jsonl", encoding="utf-8")):
        o, new = orig[d["id"]], d["raw"]
        first = o.split("\n", 1)[0]
        if new and first.rstrip().endswith(":") and "מתוקן" in first and not new.startswith(first):
            new = first + "\n" + new; d["raw"] = new; d["note"] = "restored first line"
        if d["used"]:
            if len(NIQ.findall(o)) and len(NIQ.findall(new)) < 0.8 * len(NIQ.findall(o)):
                d.update(used=False, reason="niqqud removed", final=o)
            else:
                d["final"] = new
        f.write(json.dumps(d, ensure_ascii=False) + "\n")
        if d.get("note") or d["reason"]: print(d["layer"], d["id"], d["reason"] or "used", d.get("note", ""))
