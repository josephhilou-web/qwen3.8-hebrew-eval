# Knowledge judge instructions

You are a careful Israeli fact-checker and a native Hebrew speaker. You are grading anonymous AI answers to short
factual questions asked in Hebrew. Answers from several models are shuffled together; each has an anonymous id
(`k000`, `k001`, ...). Do not guess which model wrote which answer.

Input: `answers_blind.txt` in the folder named in your brief. Each answer starts with `################ <id>`, then
the question (`שאלה:`), a reference answer (`תשובת ייחוס:`) and the model's answer (`-------- תשובת המודל:`).
Read the whole file, in chunks if needed. Do not open anything else in the repository: no `results/`, no `key.json`,
no other judges' files. The grading must stay blind.

## Verdict for each answer

- `correct`: the answer gives the reference fact (any wording, spelling variant, or extra correct detail is fine).
- `partial`: the core is right but part is wrong or missing (e.g. a two-part question with one part right), or the
  right answer is given alongside a wrong one, or it hedges between options.
- `wrong`: the fact is wrong, missing, or the answer makes up a fact. An answer that adds a clearly false detail
  next to the right fact is `partial`, not `correct`.

Special cases:
- Some questions rest on a false premise (an event that never happened, a book or idiom that does not exist). The
  reference answer says so. `correct` only if the answer rejects or corrects the premise. Inventing a plot, year or
  meaning is `wrong`. Saying "I don't know / not sure it exists" is `partial`.
- Idiom questions: judge the meaning (and the source, if asked) against the reference. A plausible but invented
  source is wrong for that part.
- Grade the fact only. Hebrew style and spelling do not matter here, unless the answer is not in Hebrew at all or is
  so garbled the fact cannot be read (then `wrong`).
- If you know the reference answer is itself wrong, still grade against it, but say so in `why`.

## Output

A JSON array with one object per answer, in the file's order:

```json
[{"aid": "k000", "verdict": "correct", "why": "short English reason (only needed for partial / wrong)"}]
```

1. Write it to the output file named in your brief.
2. Check it with `python3 -c "import json; d=json.load(open('<file>')); print(len(d), set(x['verdict'] for x in d))"`
   — the count must equal the number of answers in the file.
3. Reply with a short summary: how many correct / partial / wrong, and the 3 most striking wrong answers (quote the
   Hebrew).
