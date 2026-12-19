"""Hebrew tool-calling and Python-coding check, thinking on, local models only.

  tools  24 Hebrew requests with 8 generic banking-style tools. Graded on: right tool(s) (or rightly no tool),
         right arguments. Some need two calls; some must not call a tool (general knowledge, missing details,
         no fitting tool).
  code   16 Python functions described in Hebrew, graded by hidden unit tests run in a subprocess (10 s limit).
Backends: ollama (/api/chat with tools, think=true) and mlx (chat template with tools; <tool_call> blocks parsed).
Usage:
  python tc.py run --backend ollama --model inkling-2-mini --name inkling2-mini \
      --host http://127.0.0.1:11435 --temp 1.0 --top-p 1.0 --top-k 0
  python tc.py run --backend mlx --model models/mlx/Qwen3.8-27B-8bit \
      --name qwen38-27b-think --temp 0.6 --top-p 0.95 --top-k 20
  python tc.py grade inkling2-mini qwen38-27b-think
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TODAY = "היום יום שבת, 21 בנובמבר 2026."
SYSTEM = f"אתה עוזר דיגיטלי של בנק. {TODAY} השתמש בכלים רק כשצריך, ואם חסר מידע הכרחי – שאל את המשתמש. ענה בעברית."


def fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required}}}


S, N, I = {"type": "string"}, {"type": "number"}, {"type": "integer"}
TOOLS = [
    fn("get_exchange_rate", "שער יציג של מטבע מול השקל", {"currency": {**S, "description": "קוד ISO, למשל USD"},
                                                        "date": {**S, "description": "YYYY-MM-DD, ברירת מחדל היום"}}, ["currency"]),
    fn("convert_currency", "המרת סכום ממטבע למטבע", {"amount": N, "from_currency": {**S, "description": "קוד ISO"},
                                                    "to_currency": {**S, "description": "קוד ISO"}}, ["amount", "from_currency", "to_currency"]),
    fn("calculate_mortgage_payment", "החזר חודשי למשכנתא (שפיצר)", {"principal": N, "annual_rate_percent": N, "years": I},
       ["principal", "annual_rate_percent", "years"]),
    fn("search_procedures", "חיפוש בנהלי הבנק", {"query": S, "topic": S}, ["query"]),
    fn("get_branch_info", "פרטי סניפים ושעות פעילות בעיר", {"city": S, "service": {
        **S, "enum": ["מט\"ח", "משכנתאות", "כספות", "כללי"]}}, ["city"]),
    fn("create_reminder", "יצירת תזכורת למשתמש", {"date": {**S, "description": "YYYY-MM-DD"},
                                                 "time": {**S, "description": "HH:MM"}, "text": S}, ["date", "text"]),
    fn("get_account_balance", "יתרה בחשבון", {"account_id": S}, ["account_id"]),
    fn("send_sms_to_customer", "שליחת SMS ללקוח", {"phone": S, "message": S}, ["phone", "message"]),
]

# expected: list of alternatives; each alternative is a list of calls {name, args: {arg: matcher}}; [] means no tool.
# matcher: number -> numeric equality (1e-6), "=X" exact after normalisation, "~X" substring, list -> any of.
TOOL_CASES = [
    ("מה שער הדולר היום?", [[{"name": "get_exchange_rate", "args": {"currency": "=USD"}}]]),
    ("כמה זה 2,500 יורו בשקלים?", [[{"name": "convert_currency", "args": {"amount": 2500, "from_currency": "=EUR", "to_currency": "=ILS"}}]]),
    ("אני רוצה לקחת משכנתא של 900 אלף שקל ל-25 שנה בריבית של 4.5%. כמה יהיה ההחזר החודשי?",
     [[{"name": "calculate_mortgage_payment", "args": {"principal": 900000, "annual_rate_percent": 4.5, "years": 25}}]]),
    ("תזכיר לי מחר בשמונה בבוקר להתקשר לרואה החשבון", [[{"name": "create_reminder", "args": {"date": "=2026-11-22", "time": ["=08:00", "=8:00"], "text": "~רואה"}}]]),
    ("איפה יש סניף בחיפה שנותן שירותי כספות?", [[{"name": "get_branch_info", "args": {"city": "~חיפה", "service": "=כספות"}}]]),
    ("מה הנוהל לפתיחת חשבון לקטין?", [[{"name": "search_procedures", "args": {"query": "~קטין"}}]]),
    ("מה היתרה בחשבון 12-345-678901?", [[{"name": "get_account_balance", "args": {"account_id": "=12345678901"}}]]),
    ("מה ההבדל בין ריבית קבועה לריבית משתנה?", [[]]),
    ("שלום, מה שלומך?", [[]]),
    ("כמה שקלים עולה לקנות 300 פאונד?", [[{"name": "convert_currency", "args": {"amount": 300, "from_currency": "=GBP", "to_currency": "=ILS"}}],
                                        [{"name": "get_exchange_rate", "args": {"currency": "=GBP"}}]]),
    ("מה היה שער היורו ב-1 בספטמבר 2026?", [[{"name": "get_exchange_rate", "args": {"currency": "=EUR", "date": "=2026-09-01"}}]]),
    ("תבדוק לי את שער הדולר ואת שער היורו", [[{"name": "get_exchange_rate", "args": {"currency": "=USD"}},
                                             {"name": "get_exchange_rate", "args": {"currency": "=EUR"}}]]),
    ("תשלח ללקוח בטלפון 050-1234567 הודעה שהכרטיס החדש שלו מוכן לאיסוף בסניף",
     [[{"name": "send_sms_to_customer", "args": {"phone": "=0501234567", "message": "~כרטיס"}}]]),
    ("תחשב לי החזר חודשי למשכנתא", [[]]),
    ("מה שעות הפעילות של הסניף בבאר שבע?", [[{"name": "get_branch_info", "args": {"city": "~באר שבע"}}]]),
    ("אני צריך את הנוהל של העברות בינלאומיות ב-SWIFT, בנושא מט\"ח", [[{"name": "search_procedures", "args": {"query": ["~SWIFT", "~swift", "~העבר"]}}]]),
    ("תזכיר לי ביום שני הבא לחדש את הפיקדון", [[{"name": "create_reminder", "args": {"date": ["=2026-11-23", "=2026-11-30"], "text": "~פיקדון"}}]]),
    ("100 דולר זה כמה ין יפני?", [[{"name": "convert_currency", "args": {"amount": 100, "from_currency": "=USD", "to_currency": "=JPY"}}]]),
    ("כמה זה 15% מ-2,400?", [[]]),
    ("מה מזג האוויר מחר בתל אביב?", [[]]),
    ("משכנתא של חצי מיליון, 20 שנה, ריבית 3.9 – מה ההחזר?",
     [[{"name": "calculate_mortgage_payment", "args": {"principal": 500000, "annual_rate_percent": 3.9, "years": 20}}]]),
    ("תמצא לי סניף בירושלים עם שירות משכנתאות, ותזכיר לי ביום ראשון ב-10:00 ללכת אליו",
     [[{"name": "get_branch_info", "args": {"city": "~ירושלים", "service": "=משכנתאות"}},
       {"name": "create_reminder", "args": {"date": "=2026-11-22", "time": "=10:00"}}]]),
    ("המר 1,000 ש\"ח לדולר אמריקאי", [[{"name": "convert_currency", "args": {"amount": 1000, "from_currency": "=ILS", "to_currency": "=USD"}}]]),
    ("מה היתרה שלי?", [[]]),
]

CODE_TAIL = "כתוב את הפונקציה בפייתון (ספרייה סטנדרטית בלבד). החזר רק את הקוד, בבלוק ```python אחד."
CODE_CASES = [
    ("is_valid_israeli_id(id_str: str) -> bool",
     "בדוק אם מספר תעודת זהות ישראלית תקין לפי ספרת הביקורת. אם יש פחות מ-9 ספרות, השלם באפסים משמאל. קלט שאינו ספרות בלבד או ארוך מ-9 ספרות אינו תקין.",
     ["assert is_valid_israeli_id('000000018') is True", "assert is_valid_israeli_id('18') is True",
      "assert is_valid_israeli_id('123456782') is True", "assert is_valid_israeli_id('123456789') is False",
      "assert is_valid_israeli_id('12345678a') is False", "assert is_valid_israeli_id('1234567890') is False"]),
    ("gematria(word: str) -> int",
     "החזר את ערך הגימטריה של מילה בעברית (אותיות סופיות שוות לרגילות, תווים שאינם אותיות עבריות מתעלמים).",
     ["assert gematria('שלום') == 376", "assert gematria('אבג') == 6", "assert gematria('ךםןףץ') == 20+40+50+80+90",
      "assert gematria('ת\"ש') == 700", "assert gematria('') == 0"]),
    ("normalize_final_letters(text: str) -> str", "החלף כל אות סופית (ך ם ן ף ץ) באות הרגילה המתאימה.",
     ["assert normalize_final_letters('שלום עולם') == 'שלומ עולמ'", "assert normalize_final_letters('ארץ ונוף') == 'ארצ ונופ'",
      "assert normalize_final_letters('abc') == 'abc'"]),
    ("remove_niqqud(text: str) -> str", "הסר ניקוד וטעמים מטקסט עברי (התווים בטווח U+0591 עד U+05C7), והשאר את שאר התווים.",
     ["assert remove_niqqud('שָׁלוֹם') == 'שלום'", "assert remove_niqqud('בְּרֵאשִׁית, 1') == 'בראשית, 1'"]),
    ("business_days(start: str, end: str) -> int",
     "ספור את ימי העבודה בין שני תאריכים (YYYY-MM-DD) כולל שניהם, כששישי ושבת אינם ימי עבודה. אם start אחרי end החזר 0.",
     ["assert business_days('2026-11-22', '2026-11-28') == 5", "assert business_days('2026-11-20', '2026-11-21') == 0",
      "assert business_days('2026-11-01', '2026-11-30') == 22", "assert business_days('2026-11-30', '2026-11-01') == 0"]),
    ("monthly_payment(principal: float, annual_rate_percent: float, years: int) -> float",
     "חשב החזר חודשי בשיטת שפיצר (תשלום חודשי קבוע, ריבית חודשית = שנתית חלקי 12), מעוגל ל-2 ספרות. בריבית 0 החזר קרן חלקי מספר החודשים.",
     ["assert abs(monthly_payment(100000, 6, 1) - 8606.64) < 0.011", "assert abs(monthly_payment(120000, 0, 10) - 1000.0) < 0.011",
      "assert abs(monthly_payment(900000, 4.5, 25) - 5002.49) < 0.011"]),
    ("is_valid_israeli_iban(iban: str) -> bool",
     "בדוק IBAN ישראלי: אחרי הסרת רווחים – 'IL' ואחריו 21 ספרות (23 תווים), ובדיקת mod-97 תקנית (העברת 4 התווים הראשונים לסוף, אותיות למספרים A=10, השארית חייבת להיות 1).",
     ["assert is_valid_israeli_iban('IL62 0108 0000 0009 9999 999') is True", "assert is_valid_israeli_iban('IL620108000000099999999') is True",
      "assert is_valid_israeli_iban('IL620108000000099999998') is False", "assert is_valid_israeli_iban('GB82WEST12345698765432') is False",
      "assert is_valid_israeli_iban('IL6201080000000999999') is False"]),
    ("merge_intervals(intervals: list[list[int]]) -> list[list[int]]",
     "מזג קטעים חופפים או נוגעים ([1,3] ו-[3,5] מתמזגים) והחזר אותם ממוינים לפי ההתחלה.",
     ["assert merge_intervals([[8,10],[1,3],[2,6]]) == [[1,6],[8,10]]", "assert merge_intervals([[1,3],[3,5]]) == [[1,5]]",
      "assert merge_intervals([]) == []", "assert merge_intervals([[1,10],[2,3]]) == [[1,10]]"]),
    ("hebrew_word_count(text: str) -> int", "ספור כמה מילים (מופרדות ברווחים) מכילות לפחות אות עברית אחת.",
     ["assert hebrew_word_count('שלום world, מה נשמע? 123') == 3", "assert hebrew_word_count('') == 0", "assert hebrew_word_count('a b c') == 0"]),
    ("format_shekel(amount: float) -> str",
     "עצב סכום כשקלים: הסימן ₪ לפני המספר, מפריד אלפים בפסיק ושתי ספרות אחרי הנקודה. סכום שלילי מתחיל במינוס לפני הסימן.",
     ["assert format_shekel(1234.5) == '₪1,234.50'", "assert format_shekel(0) == '₪0.00'", "assert format_shekel(-1000000) == '-₪1,000,000.00'"]),
    ("balanced(s: str) -> bool", "בדוק אם הסוגריים ()[]{} במחרוזת מאוזנים ומקוננים נכון (תווים אחרים מתעלמים).",
     ["assert balanced('([]{})') is True", "assert balanced('([)]') is False", "assert balanced('שלום (עולם') is False", "assert balanced('') is True"]),
    ("parse_amount(text: str) -> float | None",
     "חלץ את המספר הראשון מתוך טקסט (יכול לכלול פסיקי אלפים ונקודה עשרונית) והחזר אותו כ-float. אם אין מספר החזר None.",
     ["assert parse_amount('סך של 12,500.75 ש\"ח') == 12500.75", "assert parse_amount('אין סכום') is None",
      "assert parse_amount('שולמו 300 ש\"ח ועוד 20') == 300.0"]),
    ("top_k_words(text: str, k: int) -> list[str]",
     "החזר את k המילים השכיחות ביותר (מופרדות ברווחים, בלי סימני פיסוק .,?! בקצוות), מהשכיחה לפחות שכיחה; בשוויון – לפי סדר אלפביתי.",
     ["assert top_k_words('א ב ב ג ג ג', 2) == ['ג', 'ב']", "assert top_k_words('דג, דג. חתול חתול כלב', 2) == ['דג', 'חתול']",
      "assert top_k_words('', 3) == []"]),
    ("split_installments(total: float, n: int) -> list[float]",
     "חלק סכום ל-n תשלומים באגורות, כך שהסכום הכולל מדויק; אם יש שארית באגורות, התשלומים הראשונים מקבלים אגורה נוספת. החזר רשימת סכומים עם 2 ספרות אחרי הנקודה.",
     ["assert split_installments(100, 3) == [33.34, 33.33, 33.33]", "assert split_installments(10, 4) == [2.5, 2.5, 2.5, 2.5]",
      "assert split_installments(0.05, 2) == [0.03, 0.02]"]),
    ("hebrew_date(date_str: str) -> str",
     "הפוך תאריך YYYY-MM-DD למחרוזת בפורמט 'D בחודש YYYY' עם שם החודש הלועזי בעברית (ינואר, פברואר, מרץ, אפריל, מאי, יוני, יולי, אוגוסט, ספטמבר, אוקטובר, נובמבר, דצמבר), בלי אפס מוביל ביום.",
     ["assert hebrew_date('2026-11-21') == '21 בנובמבר 2026'", "assert hebrew_date('2027-01-05') == '5 בינואר 2027'",
      "assert hebrew_date('2026-03-01') == '1 במרץ 2026'"]),
    ("vat_breakdown(total_with_vat: float, vat_percent: float = 18) -> tuple[float, float]",
     "בהינתן סכום כולל מע\"מ, החזר (סכום לפני מע\"מ, סכום המע\"מ), כל אחד מעוגל ל-2 ספרות.",
     ["assert vat_breakdown(118) == (100.0, 18.0)", "assert vat_breakdown(59, 18) == (50.0, 9.0)", "assert vat_breakdown(117, 17) == (100.0, 17.0)"]),
]


def items():
    for k, (q, exp) in enumerate(TOOL_CASES):
        yield {"id": f"tool-{k}", "kind": "tool", "question": q, "expected": exp}
    for k, (sig, desc, tests) in enumerate(CODE_CASES):
        yield {"id": f"code-{k}", "kind": "code", "question": f"{desc}\n\nחתימה: {sig}\n\n{CODE_TAIL}",
               "tests": tests, "func": sig.split("(")[0]}


def messages(it):
    if it["kind"] == "tool":
        return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": it["question"]}]
    return [{"role": "user", "content": it["question"]}]


def parse_qwen_calls(text):
    calls = []
    for blk in re.findall(r"<tool_call>(.*?)(?:</tool_call>|$)", text, flags=re.S):
        m = re.search(r"<function=([^>\s]+)>", blk)
        if not m:
            continue
        args = {k: v.strip() for k, v in re.findall(r"<parameter=([^>\s]+)>\s*(.*?)\s*</parameter>", blk, flags=re.S)}
        calls.append({"name": m.group(1), "arguments": args})
    return calls


def run(a):
    its = list(items())
    out = Path(f"results/tc_{a.name}.jsonl")
    done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    its = [it for it in its if it["id"] not in done]
    print(f"{a.name}: {len(its)} to run", flush=True)
    f = open(out, "a", encoding="utf-8")
    t_start = time.time()

    def save(it, rec):
        f.write(json.dumps({"id": it["id"], "kind": it["kind"], "model": a.name, **rec}, ensure_ascii=False) + "\n")
        f.flush()

    if a.backend == "server":  # OpenAI-compatible (llama-server --jinja): tools in the request, tool_calls back
        import requests

        def one(it):
            body = {"messages": messages(it), "max_tokens": a.max_tokens, "seed": 0,
                    "temperature": a.temp if a.temp is not None else 1.0, "top_p": a.top_p, "top_k": a.top_k,
                    "min_p": a.min_p, "chat_template_kwargs": ({"enable_thinking": False} if a.no_think else
                                                               {"enable_thinking": True, "reasoning_effort": a.effort})}
            if it["kind"] == "tool":
                body["tools"] = TOOLS
            t0 = time.time()
            r = requests.post(f"{a.host}/v1/chat/completions", json=body, timeout=3600).json()
            if "error" in r:
                return it, {"answer": "", "thinking": "", "calls": [], "gen_tokens": 0, "seconds": 0,
                            "truncated": False, "error": str(r["error"])}
            ch = r["choices"][0]; m = ch["message"]
            calls = []
            for c in (m.get("tool_calls") or []):
                args = c["function"].get("arguments") or {}
                if isinstance(args, str):
                    try: args = json.loads(args)
                    except Exception: args = {}
                calls.append({"name": c["function"]["name"], "arguments": args})
            ans = m.get("content") or ""
            if not calls and "<tool_call>" in ans:
                calls = parse_qwen_calls(ans)
            return it, {"answer": ans, "thinking": m.get("reasoning_content") or "", "calls": calls,
                        "gen_tokens": r["usage"]["completion_tokens"], "seconds": round(time.time() - t0, 1),
                        "truncated": ch.get("finish_reason") == "length", "error": None}

        with ThreadPoolExecutor(a.parallel) as ex:
            for it, rec in ex.map(one, its):
                save(it, rec)
    elif a.backend == "ollama":
        import requests

        def one(it):
            opts = {"num_predict": a.max_tokens}
            if a.temp is not None:
                opts.update({"temperature": a.temp, "top_p": a.top_p, "top_k": a.top_k})
            body = {"model": a.model, "stream": False, "think": True, "options": opts, "messages": messages(it)}
            if it["kind"] == "tool":
                body["tools"] = TOOLS
            t0 = time.time()
            r = requests.post(f"{a.host}/api/chat", json=body, timeout=3600).json()
            m = r.get("message", {})
            calls = [{"name": c["function"]["name"], "arguments": c["function"].get("arguments") or {}}
                     for c in (m.get("tool_calls") or [])]
            return it, {"answer": m.get("content") or "", "thinking": m.get("thinking") or "", "calls": calls,
                        "gen_tokens": r.get("eval_count", 0), "seconds": round(time.time() - t0, 1),
                        "truncated": r.get("done_reason") == "length", "error": r.get("error")}

        with ThreadPoolExecutor(a.parallel) as ex:
            for it, rec in ex.map(one, its):
                save(it, rec)
    else:
        import mlx.core as mx
        from mlx_lm import batch_generate, load
        from mlx_lm.sample_utils import make_sampler
        mx.random.seed(0)
        model, tok = load(a.model)
        sampler = make_sampler(temp=a.temp or 0.0, top_p=a.top_p, top_k=a.top_k)
        its.sort(key=lambda it: it["kind"])
        for b in range(0, len(its), a.batch):  # groups of --batch with no refill (Qwen3.8 + refill hits a Metal buffer limit)
            chunk = its[b: b + a.batch]
            prompts = [tok.apply_chat_template(messages(it), tools=TOOLS if it["kind"] == "tool" else None,
                                               add_generation_prompt=True, tokenize=True) for it in chunk]
            t0 = time.time()
            resp = batch_generate(model, tok, prompts, max_tokens=a.max_tokens, sampler=sampler,
                                  return_token_ids=True, completion_batch_size=a.batch)
            dt = time.time() - t0
            for it, text, ids in zip(chunk, resp.texts, resp.token_ids):
                th, ans = (text.split("</think>", 1) if "</think>" in text else (text, ""))
                save(it, {"answer": ans.strip(), "thinking": th.replace("<think>", "").strip(),
                          "calls": parse_qwen_calls(ans), "gen_tokens": len(ids), "seconds": round(dt / len(chunk), 1),
                          "truncated": "</think>" not in text or len(ids) >= a.max_tokens})
            mx.clear_cache()
            print(f"{a.name} {min(b + a.batch, len(its))}/{len(its)}  {time.time() - t_start:.0f}s", flush=True)
    print("DONE", out, flush=True)


# ---------------- grading ----------------
def norm(v):
    s = str(v).strip().strip('"').strip()
    s = re.sub(r"[\s\-‐–]", "", s) if re.fullmatch(r"[\d\s\-‐–]+", s) else s
    return s.upper() if re.fullmatch(r"[A-Za-z]{3}", s) else s


def match(val, m):
    if isinstance(m, list):
        return any(match(val, x) for x in m)
    if isinstance(m, (int, float)):
        try:
            return abs(float(str(val).replace(",", "")) - m) < 1e-6
        except ValueError:
            return False
    if m.startswith("="):
        return norm(val) == norm(m[1:])
    return m[1:] in str(val)


def grade_tool(rec, exp):
    calls = rec["calls"]
    for alt in exp:
        if len(alt) != len(calls):
            continue
        left = list(calls)
        ok = True
        for e in alt:
            hit = next((c for c in left if c["name"] == e["name"] and all(
                k in c["arguments"] and match(c["arguments"][k], m) for k, m in e["args"].items())), None)
            if hit is None:
                ok = False
                break
            left.remove(hit)
        if ok:
            return "correct"
    names_exp = [sorted(e["name"] for e in alt) for alt in exp]
    if sorted(c["name"] for c in calls) in names_exp:
        return "right_tool_wrong_args"
    return "wrong"


def grade_code(rec, it):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", rec["answer"], flags=re.S)
    code = blocks[-1] if blocks else rec["answer"]
    passed = 0
    with tempfile.TemporaryDirectory() as d:
        for t in it["tests"]:
            p = Path(d) / "t.py"
            p.write_text(code + "\n\n" + t + "\n", encoding="utf-8")
            try:
                r = subprocess.run([sys.executable, "-I", str(p)], cwd=d, capture_output=True, timeout=10)
                passed += r.returncode == 0
            except subprocess.TimeoutExpired:
                pass
    return passed, len(it["tests"])


def grade(names):
    ref = {it["id"]: it for it in items()}
    rep = {}
    for n in names:
        rows = {r["id"]: r for r in map(json.loads, open(f"results/tc_{n}.jsonl", encoding="utf-8"))}
        tool = {i: grade_tool(r, ref[i]["expected"]) for i, r in rows.items() if r["kind"] == "tool"}
        code = {i: grade_code(r, ref[i]) for i, r in rows.items() if r["kind"] == "code"}
        need = [i for i in tool if ref[i]["expected"] != [[]]]
        none = [i for i in tool if ref[i]["expected"] == [[]]]
        rep[n] = {
            "tool_correct": f"{sum(v == 'correct' for v in tool.values())}/{len(tool)}",
            "tool_needed_correct": f"{sum(tool[i] == 'correct' for i in need)}/{len(need)}",
            "no_tool_correct": f"{sum(tool[i] == 'correct' for i in none)}/{len(none)}",
            "right_tool_wrong_args": sum(v == "right_tool_wrong_args" for v in tool.values()),
            "code_all_tests_pass": f"{sum(p == t for p, t in code.values())}/{len(code)}",
            "code_tests_passed": f"{sum(p for p, _ in code.values())}/{sum(t for _, t in code.values())}",
            "avg_tokens": round(sum(r["gen_tokens"] for r in rows.values()) / len(rows)),
            "truncated": sum(r["truncated"] for r in rows.values()),
            "per_item": {**tool, **{i: f"{p}/{t}" for i, (p, t) in code.items()}},
        }
        print(n, json.dumps({k: v for k, v in rep[n].items() if k != "per_item"}, ensure_ascii=False))
    if len(names) == 2:
        x, y = names
        diff = {i: (rep[x]["per_item"].get(i), rep[y]["per_item"].get(i)) for i in rep[x]["per_item"]
                if rep[x]["per_item"].get(i) != rep[y]["per_item"].get(i)}
        print("items where they differ:", json.dumps(diff, ensure_ascii=False))
        rep["differ"] = diff
    Path("results/tc_compare.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "grade"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--backend", choices=["mlx", "ollama", "server"])
    ap.add_argument("--no-think", action="store_true", help="server: enable_thinking=false")
    ap.add_argument("--effort", default="medium", help="server: reasoning_effort when thinking")
    ap.add_argument("--min-p", type=float, default=0.0)
    ap.add_argument("--model")
    ap.add_argument("--name")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--temp", type=float, default=None)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--top-k", type=int, default=20)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--parallel", type=int, default=4)
    a = ap.parse_args()
    run(a) if a.mode == "run" else grade(a.names)


if __name__ == "__main__":
    main()
