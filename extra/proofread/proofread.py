"""Post-answer proofreading layer test. Input: the 16 Qwen3.8-27B (MLX 8-bit) answers made with the tuned settings
(local_fix/results/q27_local.jsonl, cond t0, seed 0). Each layer rereads an answer and fixes only language errors.
  pq = Qwen3.8-27B proofreads itself (thinking off, tuned sampling)
  pg = Gemma-4-26B-A4B (thinking off, tuned sampling)
  pd = DictaLM-3.0-24B (a thinking model: it thinks, temp 0.6 as in scripts/09; the thinking is dropped)
Guards: a correction is used only if the digits are unchanged, the word count stays within 0.85-1.2x, no new foreign
script appears, and the output is complete. Otherwise the original answer is kept, with the reason.
"""
import argparse, difflib, gc, json, re, time
from collections import Counter
from pathlib import Path

import mlx.core as mx
from mlx_lm import load
from mlx_lm.generate import BatchGenerator
from mlx_lm.sample_utils import make_sampler

SYS = """אתה עורך לשון מקצועי, דובר עברית ילידי. תקבל טקסט שכתב מודל שפה. תקן בו רק שגיאות לשון: שגיאות כתיב, מילים שאינן קיימות בעברית, מילים בשפה זרה או באותיות זרות, התאמה במין ובמספר, מילות יחס, מילים בשימוש שגוי וניסוח שאינו טבעי בעברית.
כללים:
- אל תשנה את התוכן, את העובדות, את המספרים, את השמות ואת סדר הדברים.
- אל תוסיף מידע ואל תשמיט מידע.
- שמור על אותו מבנה ועיצוב: כותרות, רשימות, הדגשות ושורות ריקות.
- משפט תקין השאר בדיוק כמו שהוא.
- אם הטקסט כתוב באנגלית, תקן בו רק שגיאות באנגלית.
- החזר רק את הטקסט המתוקן, בלי הקדמה, בלי הסברים ובלי סימוני קוד."""
LAYERS = {
    "pq": dict(sampling=dict(temp=0.3, top_p=0.95, top_k=20, min_p=0.05), kwargs={"enable_thinking": False}, tok_cfg={}, max_extra=600),
    "pg": dict(sampling=dict(temp=0.3, top_p=0.95, top_k=20, min_p=0.05), kwargs={"enable_thinking": False}, tok_cfg={}, max_extra=600),
    "pd": dict(sampling=dict(temp=0.6, top_p=0.95, top_k=20, min_p=0.0), kwargs={}, tok_cfg={"fix_mistral_regex": True}, max_extra=4000),
}
FOREIGN = re.compile(r"[؀-ۿݐ-ݿЀ-ӿ぀-ヿ㐀-鿿가-힯＀-￯]")
DIGITS = re.compile(r"\d+|[₪%$€]")  # numbers and money/percent signs must survive unchanged

ap = argparse.ArgumentParser()
ap.add_argument("--layer", choices=LAYERS, required=True); ap.add_argument("--model", required=True)
ap.add_argument("--src", default="../local_fix/results/q27_local.jsonl"); ap.add_argument("--out", default="results/proof.jsonl")
a = ap.parse_args()
L = LAYERS[a.layer]
src = [d for d in map(json.loads, open(a.src, encoding="utf-8")) if d.get("cond", "t0") == "t0" and d.get("seed", 0) == 0]
assert src
out = Path(a.out); out.parent.mkdir(exist_ok=True)
done = {(d["layer"], d["id"]) for d in map(json.loads, open(out))} if out.exists() else set()
todo = [d for d in src if (a.layer, d["id"]) not in done]


def clean(text):
    for x in ["<turn|>", "<eos>", "<|im_end|>"]:
        text = text.split(x)[0]
    text = text.strip()
    text = re.sub(r"^```[a-zA-Z]*\n|\n```$", "", text).strip()
    text = text.replace("<<<", "").replace(">>>", "").strip()
    first, _, rest = text.partition("\n")
    if rest and first.rstrip().endswith(":") and ("מתוקן" in first or "corrected" in first.lower()):
        text = rest.strip()
    return text


def guard(orig, new, closed, trunc):
    if trunc: return "truncated"
    if not closed: return "thinking never closed"
    if not new: return "empty"
    if Counter(DIGITS.findall(orig)) != Counter(DIGITS.findall(new)): return "digits or signs changed"
    r = len(new.split()) / max(len(orig.split()), 1)
    if not 0.85 <= r <= 1.2: return f"length ratio {r:.2f}"
    if len(FOREIGN.findall(new)) > len(FOREIGN.findall(orig)): return "new foreign script"
    return ""


def changed_words(orig, new):
    sm = difflib.SequenceMatcher(a=orig.split(), b=new.split(), autojunk=False)
    return sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal")


model, tok = load(a.model, tokenizer_config=L["tok_cfg"])
sampler = make_sampler(**L["sampling"])
stop_ids = set(tok.eos_token_ids)
for x in ["<turn|>", "<|im_end|>", "<eos>", "</s>"]:  # end-of-turn markers that are single tokens in this vocab
    ids = tok.encode(x, add_special_tokens=False)
    if len(ids) == 1: stop_ids.add(ids[0])
stops = [[t] for t in sorted(stop_ids)]
print(a.layer, "stop ids", sorted(stop_ids), flush=True)
with open(out, "a", encoding="utf-8") as f:
    for b in range(0, len(todo), 8):
        part = todo[b:b + 8]
        mx.random.seed(b)
        gen = BatchGenerator(model, stop_tokens=stops, sampler=sampler, completion_batch_size=8, prefill_batch_size=8)
        prompts = [tok.apply_chat_template([{"role": "system", "content": SYS},
                                            {"role": "user", "content": "הטקסט לתיקון:\n<<<\n" + d["answer"] + "\n>>>"}],
                                           add_generation_prompt=True, tokenize=True, **L["kwargs"]) for d in part]
        limits = [len(tok.encode(d["answer"])) * 2 + L["max_extra"] for d in part]
        uids = gen.insert(prompts, limits)
        meta = dict(zip(uids, part)); toks = {u: [] for u in uids}; t0 = time.time(); step = 0
        while responses := gen.next_generated():
            step += 1
            if step % 256 == 0: mx.clear_cache()
            for r in responses:
                if r.finish_reason != "stop": toks[r.uid].append(int(r.token))
                if r.finish_reason is None: continue
                d = meta[r.uid]; ids = toks.pop(r.uid); raw = tok.decode(ids)
                think, closed = "", True
                if a.layer == "pd":  # the template opens <think> itself
                    closed = "</think>" in raw
                    think, _, raw = raw.partition("</think>") if closed else (raw, "", "")
                new = clean(raw)
                why = guard(d["answer"], new, closed, r.finish_reason == "length")
                final = d["answer"] if why else new
                f.write(json.dumps({"layer": a.layer, "id": d["id"], "used": not why, "reason": why, "final": final, "raw": new,
                                    "changed_words": changed_words(d["answer"], new) if new else None,
                                    "orig_words": len(d["answer"].split()), "gen_tokens": len(ids), "think_chars": len(think),
                                    "seconds": round(time.time() - t0, 1)}, ensure_ascii=False) + "\n"); f.flush()
        gen.close(); del gen; gc.collect(); mx.clear_cache()
        print(a.layer, "batch", b // 8 + 1, "done", round(time.time() - t0), "s", flush=True)
print(a.layer, "DONE")
