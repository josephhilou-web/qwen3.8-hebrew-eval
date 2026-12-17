"""Granite Docling V2 (IBM, document conversion) on the 24 document pages -> vision/results/{name}.jsonl

Docling V2 converts a page image into DocLang markup and takes no free-form prompt, so it runs only the transcription
items (ocr), not the 42 questions. Two steps, because inference and conversion live in different environments:
  generate  mlx-vlm, prompt "<doclang>" (the model card's default: the whole page), greedy, special tokens kept
            -> vision/results/docling_raw/{name}.jsonl (raw DocLang; a subfolder, so the grader skips it)
  convert   docling-core's DocLangDocDeserializer -> export_to_markdown(), HTML entities decoded
            -> vision/results/{name}.jsonl, the answer that grade_vision.py scores like every other transcription
Usage:
  python vision/run_docling.py generate --model path/to/granite-docling-v2-2b-mlx --name granite-docling-v2-2b
      (in an environment with mlx-vlm 0.8.1)
  python vision/run_docling.py convert --name granite-docling-v2-2b
      (in a separate environment with docling-core)
"""
import argparse
import html
import json
import time
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "results" / "docling_raw"


def generate(a):
    from mlx_vlm import generate as gen, load
    from mlx_vlm.prompt_utils import apply_chat_template
    items = [json.loads(l) for l in open(HERE / "items.jsonl", encoding="utf-8")]
    items = [i for i in items if i["kind"] == "ocr" and (not a.only or i["id"] in a.only.split(","))]
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"{a.name}.jsonl"
    done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    jobs = [i for i in items if i["id"] not in done]
    print(f"{out.name}: {len(jobs)} to run ({len(done)} done)", flush=True)
    model, processor = load(a.model)
    prompt = apply_chat_template(processor, model.config, a.prompt, num_images=1)
    with open(out, "a", encoding="utf-8") as f:
        for n, it in enumerate(jobs, 1):
            t0 = time.time()
            r = gen(model, processor, prompt, image=[str(HERE / it["image"])], max_tokens=a.max_tokens,
                    temperature=0.0, verbose=False, skip_special_tokens=False)
            row = {"id": it["id"], "model": a.name, "doclang": r.text, "gen_tokens": r.generation_tokens,
                   "prompt_tokens": r.prompt_tokens, "seconds": round(time.time() - t0, 1),
                   "truncated": r.finish_reason == "length"}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"  {n}/{len(jobs)} {it['id']} {row['gen_tokens']} tok {row['seconds']} s", flush=True)


def convert(a):
    from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer
    rows = [json.loads(l) for l in open(RAW / f"{a.name}.jsonl", encoding="utf-8")]
    out = HERE / "results" / f"{a.name}.jsonl"
    bad = 0
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            dl = r.pop("doclang")
            try:
                # the markdown export escapes &, <, > as HTML entities; undo that so only the reading is scored
                md = html.unescape(DocLangDocDeserializer().deserialize_str(dl).export_to_markdown())
            except Exception as e:  # unreadable DocLang: score it as an empty page, as the model card's scorer does
                md, bad = "", bad + 1
                r["convert_error"] = str(e)[:300]
            f.write(json.dumps({**r, "answer": md}, ensure_ascii=False) + "\n")
    print(f"{out.name}: {len(rows)} pages, {bad} not readable as DocLang")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["generate", "convert"])
    ap.add_argument("--model", default="")
    ap.add_argument("--name", required=True)
    ap.add_argument("--prompt", default="<doclang>")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--only", default="", help="comma-separated item ids (for smoke tests)")
    a = ap.parse_args()
    (generate if a.step == "generate" else convert)(a)


if __name__ == "__main__":
    main()
