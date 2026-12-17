"""Facts kept in the transcription: a question-free check that works for every model, document converters included.

For each of the 42 questions, the answer is taken as a fact to find in the model's transcription of the same scanned
page (ocr-{doc}-scan), not in its answer to the question. Only facts printed on the page itself are used, and only
distinctive ones: every ID number, date and text answer, and amounts with at least three digits (a count like "4"
would match almost any page). Matching uses the grader's own rules:
  id    the digits appear inside one token of the transcription (dashes and spaces inside a token ignored)
  num   a number in the transcription equals the answer
  date  the date appears in any common format
  text  the answer text appears in the normalised transcription
Usage: python vision/facts_kept.py [model ...]   (default: every model with transcriptions in vision/results)
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from grade_vision import dates, norm, numbers  # noqa: E402

HERE = Path(__file__).parent


def facts(items):
    """(question item, page gold) pairs for the distinctive facts printed on the page."""
    for it in items.values():
        if it["kind"] != "qa":
            continue
        page = items[f"ocr-{it['doc']}-scan"]["gold"]
        m, g = it["match"], it["gold"]
        if m == "num" and (len(re.sub(r"\D", "", f"{g:g}")) < 3 or not any(abs(x - g) < 1e-6 for x in numbers(page))):
            continue
        if not found(it, page):
            continue
        yield it


def found(it, text):
    m, g = it["match"], it["gold"]
    if m == "id":
        return any(g in re.sub(r"\D", "", tok) for tok in norm(text).split())
    if m == "num":
        return any(abs(x - g) < 1e-6 for x in numbers(text))
    if m == "date":
        return tuple(g) in dates(text)
    t = re.sub(r"[\"'.,:;!?()-]", "", norm(text))
    return any(re.sub(r"[\"'.,:;!?()-]", "", norm(x)) in t for x in g)


def main():
    items = {i["id"]: i for i in map(json.loads, open(HERE / "items.jsonl", encoding="utf-8"))}
    fs = list(facts(items))
    names = sys.argv[1:] or sorted(p.stem for p in (HERE / "results").glob("*.jsonl"))
    out = {}
    print(f"{len(fs)} distinctive facts printed on the scanned pages (of {sum(i['kind'] == 'qa' for i in items.values())} questions)")
    for name in names:
        rows = {r["id"]: r for r in map(json.loads, open(HERE / "results" / f"{name}.jsonl", encoding="utf-8"))}
        if not any(k.endswith("-scan") for k in rows):
            continue
        kept = [it["id"] for it in fs if found(it, rows.get(f"ocr-{it['doc']}-scan", {}).get("answer", ""))]
        lost = [it["id"] for it in fs if it["id"] not in kept]
        out[name] = {"kept": len(kept), "n": len(fs), "lost": lost}
        print(f"{name:32s} {len(kept):2d}/{len(fs)}  lost: {', '.join(lost)}")
    (HERE / "results" / "facts_kept.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
