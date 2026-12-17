# How good are open models at Hebrew?

**Qwen3.8 vs Qwen4 vs Gemma 4 vs Inkling-2-Mini: writing, knowledge, grammar, reasoning and reading documents.**

A hands-on test of Hebrew in five open-weight models: Qwen3.8-27B, Qwen3.8-Flash-Next, Qwen4-35B-A3B,
Gemma-4-26B-A4B and Inkling-2-Mini. All five ran on one Mac (Apple M5 Max, 128 GB) in late November and early
December 2026. Alibaba's closed Qwen4-Max ran the same test as a reference. Three of the open models also ran on
hosted servers, to check that the local, compressed builds were not the reason for their scores. On 16 and 17
December, IBM's Granite Docling V2, a small open model made only to convert documents, ran the document part on the
same Mac.

Every prompt, answer, thinking trace and judge score is in this repository.

**Contents:** [Short answer](#short-answer) ·
[Models tested](#models-tested) ·
[How it was tested](#how-it-was-tested) ·
[All models at a glance](#all-models-at-a-glance) ·
[Qwen4 vs Qwen3.8](#qwen4-vs-qwen38) ·
[Writing](#writing) ·
[Knowledge](#hebrew-knowledge) ·
[Grammar, reasoning and thinking](#grammar-reasoning-and-thinking) ·
[Documents](#reading-hebrew-documents-from-images) ·
[Does compression or hosting change the results?](#does-compression-or-hosting-change-the-results) ·
[Model by model](#model-by-model) ·
[Mistakes](#what-the-mistakes-look-like) ·
[Speed and memory](#speed-and-memory) ·
[Setup](#setup) · [Limitations](#limitations) · [Reproduce](#reproduce) · [Files](#files)

## Short answer

| If you need… | Use | Why |
|---|---|---|
| Hebrew writing on your own hardware | **Qwen3.8-Flash-Next**, with the tuned settings | The fewest errors of the open models: 0.5–0.7 per 100 words. With tuned settings the judges preferred it over every other open model on most tasks. |
| Good Hebrew with no tuning at all | **Gemma-4-26B-A4B** | The judges' first choice with default settings: best answer in 20 of 32 judgments, 0.93 errors per 100 words. Small: 26 GiB at 8-bit. |
| Reading Hebrew documents from images | **Gemma-4-26B-A4B** | It gets 95–98% of the words right (word F1) and answers 40–41 of 42 questions. The Qwen models sometimes write Hebrew backwards. IBM's document converter Granite Docling V2 reads more words right than the Qwen models, but it leaves out fields such as invoice numbers. |
| Israeli and Hebrew general knowledge | **Qwen3.8-Flash-Next** | 91%, against 64–76% for the other open models run locally. Gemma was not tested on knowledge. |
| The best Hebrew, if an API is acceptable | **Qwen4-Max** (closed) | The best writer (0.11 errors per 100 words with tuned settings) and the best on knowledge (96–97%). It runs only on Alibaba's API. |

Not recommended for Hebrew:

- **Qwen4-35B-A3B.** It writes worse than Flash-Next, and worse than the 27B once both use the tuned settings. It
  knows less than both Qwen3.8 models and mixes Chinese, Arabic and English into Hebrew. It is the fastest of the
  Qwen models measured ([Qwen4 vs Qwen3.8](#qwen4-vs-qwen38)).
- **Inkling-2-Mini.** 1.6–2.0 errors per 100 words even with tuned settings, and its thinking cannot be switched off.
- **Qwen3.8-27B (dense).** With default settings it makes more than two and a half times as many errors as
  Flash-Next. Tuned settings halve them, but it stays behind.

Four more findings:

- **Tuned settings help most models a lot.** A short Hebrew system prompt, temperature 0.3 and min_p 0.05, with
  thinking off, cut writing errors by about half for the Qwen3.8 models and Inkling. They barely change Gemma and
  Qwen4-35B-A3B. [More](#default-vs-tuned-settings)
- **Compression is not what holds these models back.** Hosted copies of Flash-Next (on Alibaba's servers) and
  Qwen4-35B-A3B (at full precision) scored the same as the local builds. Inkling scored the same on a hosted server, apart from about 4
  points more on knowledge. [More](#does-compression-or-hosting-change-the-results)
- **Grammar questions and reasoning do not separate the models.** With thinking on, each of the six models gets 26–28
  of 28 grammar questions and 28–30 of 36 reasoning items. The real differences are in free writing, knowledge and
  documents.
- **They all think mostly in English**, even when everything they are given is in Hebrew.

## Models tested

| Model | Maker | Type | Size | How it ran here | Parts tested |
|---|---|---|---|---|---|
| **Qwen3.8-27B** | Alibaba (Qwen) | dense | 27B, all active | locally, MLX 8-bit (mlx-lm) | all |
| **Qwen3.8-Flash-Next** | Alibaba (Qwen) | MoE, preview | 125B, 6B active per token, plus a 51B n-gram embedding table | locally, GGUF UD-Q4_K_XL, about 4.5 bits (llama.cpp) | all |
| **Gemma-4-26B-A4B** | Google | MoE | 26B, about 4B active | locally, MLX 8-bit (mlx-lm) | all except knowledge |
| **Qwen4-35B-A3B** | Alibaba (Qwen) | MoE | 35B, about 3.8B active, plus a 20B n-gram embedding table | locally, GGUF Q8_0 (llama.cpp) | all |
| **Inkling-2-Mini** | Thinking Machines | looped MoE | 26B; 12 of its 24 layers run three times, so about 5.4B active | locally, NVFP4, its native precision (Ollama) | all except documents |
| **Qwen4-Max** | Alibaba (Qwen) | closed | not published | hosted only, Alibaba's API | all except documents |
| **Granite Docling V2 2B** | IBM | document converter | 2.2B | locally, MLX 8-bit (mlx-vlm) | documents only: transcription |
| **Granite Docling V2 500M** | IBM | document converter | 0.54B | locally, MLX BF16 (mlx-vlm) | documents only: transcription |

Hosted copies, run only to check the local results. Each ran through [OpenRouter](https://openrouter.ai), pinned
to one provider with no fallback:

| Hosted copy | Provider and precision | Checked against |
|---|---|---|
| Qwen3.8-Flash-Next | Alibaba, precision not stated | the local 4.5-bit build |
| Qwen4-35B-A3B | Featherless, BF16 (full precision) | the local Q8_0 build |
| Inkling-2-Mini | DeepInfra, FP4 | the local Ollama build: the same precision, so this checks the runtime |

## How it was tested

| Part | Items | Settings | Graded by |
|---|---|---|---|
| **Writing** | 16 open tasks: explanation for a child, formal letter, persuasive text, rhyming lines, advice, finance explanation, idiom, EN→HE and HE→EN translation, legal-to-plain rewrite, verb conjugation, grammar correction, logic puzzle, summary, casual WhatsApp register, full niqqud | default and tuned, thinking off | 2 blind LLM judges |
| **Knowledge** | 89 short questions, each to be answered in one sentence: Israeli history (20), Israeli geography (10), Hebrew literature and culture (12), Judaism (8), finance (12), Hebrew language (11), world knowledge (11), false premises (5) | plain and tuned | 2 blind LLM judges, against a reference answer |
| **Grammar** | 28 multiple-choice questions: numerals and gender, agreement, construct state (סמיכות), prepositions, verb forms and binyanim, roots, unvocalized homographs, idioms, spelling | thinking off, tuned, thinking on | exact answer |
| **Reasoning** | 36: 12 multi-step math word problems, 12 native Israeli logic and verbal-reasoning exam questions, 6 STEM questions (human-translated), 6 Israeli driving-theory questions | thinking on | exact answer |
| **Documents** | 12 Hebrew document images, each clean and "scanned": transcribe all 24 pages and answer 42 short questions about the scans (Docling only transcribes) | thinking off, greedy | text comparison, exact answer, key facts kept in the transcription |

The writing tasks, knowledge and grammar questions, math problems and documents were written for this test. An
independent reviewer checked the grammar questions before the runs, and two were fixed.

### Settings

All models got exactly the same prompts.

- **Default:** each maker's recommended sampling, with no system prompt.
  - Qwen, thinking on: temperature 1.0, top_p 0.95, top_k 20.
  - Qwen, thinking off: temperature 0.7, top_p 0.8, top_k 20, presence penalty 1.5.
  - Gemma: temperature 1.0, top_p 0.95, top_k 64.
  - Inkling: temperature 1.0 and nothing else.
- **Tuned:** the same for every model: thinking off, temperature 0.3, top_p 0.95, top_k 20, min_p 0.05, and the short
  Hebrew system prompt in [`system_he.txt`](system_he.txt). The prompt asks for correct, natural Hebrew: Academy full
  spelling, gender and number agreement, native prepositions, no foreign or invented words. Alibaba's API does not
  accept min_p, so the two runs on Alibaba (Qwen4-Max and hosted Flash-Next) used the tuned settings without it.
- **Plain** (knowledge only): thinking off, greedy decoding, no system prompt.
- **Thinking effort:** `medium` for the Qwen3.8 models, `high` for Qwen4-35B-A3B and Qwen4-Max (Qwen4's chat template
  rejects `medium`), `high` for Inkling. Gemma has no effort setting.
- **Inkling cannot switch its thinking off.** In the modes that run the other models with thinking off, it ran at its
  lowest effort, `minimal`, which still used about 100–500 thinking tokens per answer. Its token limits in those
  modes were raised to 2,000 / 4,000 / 6,000, because the thinking counts against them.
- **Documents:** greedy decoding, thinking off, no system prompt. Granite Docling V2 takes no instructions, so it got
  its own fixed prompt, `<doclang>`.

Each item ran once.

### How writing and knowledge were judged

- **Writing.** Each task's answers were shown side by side under shuffled labels, so the judges did not know which
  model wrote which. For every answer, the judges listed each Hebrew error with the exact text and a fix, rated
  fluency and task success from 1 to 5, and ranked the answers. Each round had two judges, one reading the tasks
  first to last and the other last to first. The main score is errors per 100 words, counting both judges together.
- **Knowledge.** Each answer was marked correct, partial (half a point) or wrong against a reference answer by two
  blind judges. They agreed on 264–265 of 267 verdicts in the three-model rounds and 177–178 of 178 in the
  two-model rounds.
- **The judges are Claude (Anthropic) instances,** not native-speaker raters.
- **Models were added over two weeks, so writing was judged in five rounds.** Qwen3.8-Flash-Next was in every round,
  with the same answers each time, as a reference. Its score moved between rounds: 1.06–1.31 errors per 100 words
  with default settings and 0.52–0.66 with tuned settings. So, inside one round, compare models by the tasks each
  won. Across rounds, gaps smaller than about 0.3 errors per 100 words are noise.
- **Task-by-task comparisons** use the average of the two judges' ranks, with a two-sided sign test.

## All models at a glance

One column per model. The open models ran locally; Qwen4-Max ran on Alibaba's API. Bold marks the best score in a
row.

| | Qwen3.8-27B | Qwen3.8-Flash-Next | Gemma-4-26B-A4B | Qwen4-35B-A3B | Inkling-2-Mini | Qwen4-Max (closed) |
|---|---|---|---|---|---|---|
| **Writing**, errors per 100 words, tuned (lower is better) | 1.65 | 0.52–0.66 | 0.85 | 3.11 | 2.04 | **0.11** |
| Writing, errors per 100 words, default | 3.22 | 1.06–1.31 | 0.93 | 3.55 | 4.53 | **0.54** |
| Writing, tasks won–lost against Flash-Next, tuned | 3–12 | — | 1–14 | 0–15 | 3–13 | **16–0** |
| Writing, tasks won–lost against Flash-Next, default | 1–14 | — | 9–4 | 3–11 | 3–13 | **14–2** |
| **Knowledge**, 89 questions: plain / tuned | 75% / 74% | 91% / 91% | not tested | 68% / 64% | 76% / 76% | **96% / 97%** |
| **Grammar**, 28 questions: thinking off / tuned / thinking on | 25 / 26 / 27 | 27 / **28** / 27 | 24 / 27 / 26 | 21 / 23 / 27 | **28**\* / 26 / 26 | **28** / 27 / **28** |
| **Reasoning**, 36 items, thinking on | 29 | 28 | 29 | 29 | 28 | **30** |
| **Documents**: questions answered, of 42 | 33 | 32 | **40** | 37 | not tested | not tested |
| Documents: pages with Hebrew written backwards, of 24 | 5 | 12 | **0** | 9 | — | — |
| Answers with Chinese, Arabic or Cyrillic letters, of 107 (default settings) | 8 | **0** | **0** | 8 | **0** | 1 |

- Flash-Next was judged in all five writing rounds; its range shows how much the same answers' score moved. The
  other writing scores come from the round in which each model was added: the 27B and Gemma on 25 November,
  Qwen4-35B-A3B on 4 December, Qwen4-Max and Inkling on 5 December. The 27B's and Qwen4-35B-A3B's
  scores in their second rounds were within 0.25 of these ([all rounds](#every-writing-round)).
- \* Inkling's "thinking off" still thinks a little, so its first grammar score is not directly comparable.
- Granite Docling V2, IBM's document converter, ran only the document part. It is compared with these models in
  [Documents](#reading-hebrew-documents-from-images).
- The hosted copies are compared with the local builds in
  [their own section](#does-compression-or-hosting-change-the-results).
- The foreign-letter count covers every final answer with default settings (writing, grammar with thinking off and
  on, reasoning), except the HE→EN translation. English fragments are not counted here; the judges count them.

## Qwen4 vs Qwen3.8

Qwen4-35B-A3B came out on 4 December 2026. When this test was run it was the only open Qwen4 model: an MoE with 35B
parameters, about 3.8B active per token, a 20B n-gram embedding table, and vision. It ran on the same Mac with the
same prompts as the two Qwen3.8 models, and its writing was judged in the same blind round as theirs. Alibaba's
closed Qwen4-Max ran the same test on Alibaba's API.

**Short answer: Qwen4-35B-A3B is not an upgrade for Hebrew.** It writes worse than Flash-Next, and worse than the
27B once both use the tuned settings, which help it much less. It knows less than both Qwen3.8 models. It ties on reasoning, answers more questions about document
images, and is 1.7–4.7 times faster. Qwen3.8-Flash-Next is still the best Qwen model you can run yourself. Qwen4-Max
is the best Hebrew model in this test, but it runs only on Alibaba's API.

| | Qwen3.8-27B | Qwen3.8-Flash-Next | Qwen4-35B-A3B | Qwen4-Max (closed) |
|---|---|---|---|---|
| Writing, errors per 100 words, tuned (lower is better) | 1.50 | 0.52 | 3.11 | **0.11**\* |
| Writing, errors per 100 words, default | 3.14 | 1.16 | 3.55 | **0.54**\* |
| Writing, tasks won–lost against Flash-Next, tuned | 2–13 | — | 0–15 | **16–0**\* |
| Writing, tasks won–lost against Flash-Next, default | 2–14 | — | 3–11 | **14–2**\* |
| Knowledge, 89 questions: plain / tuned | 75% / 74% | 91% / 91% | 68% / 64% | **96% / 97%** |
| Hebrew literature, of 12 (plain) | 3 | 9 | 2 | **10.5** |
| False premises rejected, of 5 (plain) | 4.5 | **4.75** | 1.75 | 4.5 |
| Grammar, 28 questions: thinking off / tuned / thinking on | 25 / 26 / 27 | 27 / **28** / 27 | 21 / 23 / 27 | **28** / 27 / **28** |
| Reasoning, 36 items, thinking on | 29 | 28 | 29 | **30** |
| Documents: questions answered, of 42 | 33 | 32 | **37** | not tested |
| Documents: pages with Hebrew written backwards, of 24 | **5** | 12 | 9 | not tested |
| Speed, one stream (tokens/s) | 16 | 43 | **75** | API only |
| Weights on disk | 27 GiB (8-bit) | 104 GiB (~4.5-bit) | 46 GiB (8-bit) | not public |

\* Qwen4-Max was judged one day later, in a round where Flash-Next scored 1.21 / 0.56. Its head-to-head rows come
from that round. The writing scores of the other three models come from one round, on 4 December.

**Writing: Qwen4-35B-A3B is the weakest of the three.**

- With default settings it is about level with the 27B: it won 8 tasks and lost 7 (p = 1.0). Flash-Next beat it on
  11 tasks and lost 3 (p = 0.06).
- The tuned settings help it much less. The Qwen3.8 models halve their errors; Qwen4 goes only from 3.55 to 3.11
  errors per 100 words. Flash-Next then beat it on all 15 tasks that had a winner (p = 0.0001), and the 27B beat it
  11–4 (p = 0.12). Neither judge ranked Qwen4 first on any task.
- It mixes Chinese, Arabic and English into Hebrew, even with tuned settings: "גבוהה过头 שלנו", "ולוקחים את
  העז最后一次", "צפיפות תעסוקתית greater".
- It writes less: 1,971 words across the 16 tasks with default settings, against 3,022–3,295 for the Qwen3.8 models.
- On 50 more business-writing tasks from a private set, which is not published, the result was the same: with tuned
  settings, 2.57 errors per 100 words for Qwen4, against 1.99 for the 27B and 0.67 for Flash-Next. Flash-Next beat
  Qwen4 on 37 tasks and lost 10.

**Knowledge: it knows world facts, but much less about Israel and Hebrew.**

- Like the other models, it answered all 11 world-knowledge questions. Flash-Next beat it on 27 questions and lost 3
  (p < 0.0001). The 27B beat it 18–8 without a system prompt (p = 0.08) and 16–5 with tuned settings (p = 0.03).
- It accepts false premises. It said Ben-Gurion was president of Israel from 1951 to 1963, made up a plot for "שעון
  החול של עכו", an Agnon novel that does not exist, and explained "לרקוד על שני חתולים", an idiom that does not
  exist.
- **With the Hebrew system prompt, the local 8-bit build gave wrong facts.** Its score dropped from 68% to 64%.
  Asked "Who was Israel's first prime minister?", it gave an invented woman's name in the recorded run ("דאגה
  המפרי", 1949) and "Golda Meir" in 10 of 10 repeats. Without the prompt it says Ben-Gurion. Flash-Next said
  Ben-Gurion 10 of 10 times with the same prompt.
- **The full-precision version did not show this.** With the same prompt, BF16 named Ben-Gurion and scored higher,
  69% against 65% without the prompt. So the problem may come from the 8-bit build rather than from the model.
  Either way, test a system prompt on your own Qwen4 build before reusing one written for Qwen3.8.

**Where Qwen4-35B-A3B is better.**

- **Speed:** 75 tokens/s for one stream, against 43 for Flash-Next and 16 for the 27B.
- **Size:** 46 GiB at 8-bit, less than half of Flash-Next at 4.5 bits.
- **Document questions:** 37 of 42, against 32–33. It still writes Hebrew backwards on 9 of 24 pages, so its
  transcriptions are not reliable.
- **Reasoning and grammar with thinking on:** level with the Qwen3.8 models, while thinking less (a median of 577
  tokens on the reasoning items, against 711–729).

**It is not the compression.** At full precision (BF16, on a hosted server) Qwen4-35B-A3B scored the same overall
as the local 8-bit build, and mixed in other scripts at least as often
([check 2](#check-2-qwen4-35b-a3b-local-8-bit-vs-full-precision-bf16)).

**Qwen4-Max is a different model.** It is Alibaba's closed flagship, not a setting of Qwen4-35B-A3B, and its size
is not published. It beat every model here in writing and knowledge.

### Other people's tests of Qwen4

- **Hebrew:** when Qwen4-35B-A3B came out on 4 December 2026, no Hebrew test of it had been published.
- **Qwen's own numbers** include no multilingual or knowledge-quiz scores. On GPQA Diamond, Qwen4-35B-A3B is the
  lowest of the three open Qwen models here: 86.9, against 91.7 for Flash-Next and 89.2 for the 27B. It wins some coding
  and agent tests, for example DeepSWE v1.1: 61.8, against 58.7 for Flash-Next and 42.2 for the 27B
  ([blog post](https://huggingface.co/blog/qwen4), [model card](https://huggingface.co/Qwen/Qwen4-35B-A3B),
  [GitHub](https://github.com/QwenLM/Qwen4)).
- **Artificial Analysis Intelligence Index:** 25 for Qwen4-35B-A3B, 28 for Flash-Next and 20 for the 27B
  ([Qwen4](https://artificialanalysis.ai/models/qwen4-35b-a3b),
  [Flash-Next](https://artificialanalysis.ai/models/qwen3-8-flash-next),
  [27B](https://artificialanalysis.ai/models/qwen3-8-27b)).
- **Users report the same language mixing in other languages:** Chinese words in German answers, and English mixed
  into Japanese. Unsloth reproduced the German problem with the full-precision weights
  ([HF discussion #45](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45),
  [Qwen4 issue #15](https://github.com/QwenLM/Qwen4/issues/15),
  [Unsloth discussion #10](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/discussions/10)).

## Writing

### Every writing round

Errors per 100 words, default / tuned settings. Lower is better.

| Round | Flash-Next (the reference) | The other models in the round |
|---|---|---|
| 1. 25 Nov: the three open models | 1.22 / 0.56 | Gemma-4-26B-A4B 0.93 / 0.85; Qwen3.8-27B 3.22 / 1.65 |
| 2. 4 Dec: Qwen4-35B-A3B | 1.16 / 0.52 | Qwen3.8-27B 3.14 / 1.50; Qwen4-35B-A3B 3.55 / 3.11 |
| 3. 5 Dec: Flash-Next hosted | 1.31 / 0.66 | Flash-Next on Alibaba 1.07 / 0.60 |
| 4. 5 Dec: Qwen4 hosted and Qwen4-Max | 1.21 / 0.56 | Qwen4-Max 0.54 / 0.11; Qwen4-35B-A3B BF16 3.16 / 2.55; Qwen4-35B-A3B Q8_0 3.32 / 3.11 |
| 5. 5 Dec: Inkling-2-Mini | 1.06 / 0.60 | Inkling hosted 5.11 / 1.64; Inkling local 4.53 / 2.04 |

A first pass on 25 November judged only the two Qwen3.8 models, with default settings, and gave the same picture:
3.66 against 1.47 errors per 100 words, and Flash-Next preferred on 14 of 16 tasks
([`judge/qwen_pairwise/`](judge/qwen_pairwise)).

### Task by task against Flash-Next

Flash-Next was in every round, so it is the common yardstick. Tasks won by each model against Flash-Next, of 16
(ties make up the rest):

| Model | Default settings | Sign test p | Tuned settings | Sign test p |
|---|---|---|---|---|
| Qwen4-Max | **14** won, 2 lost | 0.004 | **16** won, 0 lost | < 0.001 |
| Gemma-4-26B-A4B | 9 won, 4 lost | 0.27 | 1 won, 14 lost | 0.001 |
| Qwen4-35B-A3B | 3 won, 11 lost | 0.06 | 0 won, 15 lost | < 0.001 |
| Qwen3.8-27B | 1 won, 14 lost | 0.001 | 3 won, 12 lost | 0.035 |
| Inkling-2-Mini | 3 won, 13 lost | 0.02 | 3 won, 13 lost | 0.02 |

The other head-to-heads inside a round:

- **Gemma against the 27B:** 15–1 with default settings (p = 0.001), 12–4 with tuned settings (p = 0.08).
- **The 27B against Qwen4-35B-A3B:** 8–7 for Qwen4 with default settings (p = 1.0), 11–4 for the 27B with tuned
  settings (p = 0.12).
- **Qwen4-Max against Qwen4-35B-A3B,** at both 8-bit and BF16: 16–0 with both settings.

### Out of the box: the three open models of round 1

Default settings, 16 tasks, 2 judges:

| Metric | Qwen3.8-27B | Qwen3.8-Flash-Next | Gemma-4-26B-A4B |
|---|---|---|---|
| Hebrew errors per 100 words (lower is better) | 3.22 | 1.22 | **0.93** |
| Errors found / words judged (both judges together) | 212 / 6590 | 74 / 6044 | 51 / 5478 |
| Fluency 1–5 | 2.72 | 3.97 | **4.25** |
| Task success 1–5 | 3.16 | 3.88 | **4.12** |
| Best answer (16 tasks × 2 judges, 2 ties) | 1 | 9 | **20** |
| Mean rank (1 = best of 3) | 2.84 | 1.75 | **1.41** |

| Error type | Qwen3.8-27B | Qwen3.8-Flash-Next | Gemma-4-26B-A4B |
|---|---|---|---|
| wrong word in context | 59 | 10 | 5 |
| spelling | 32 | 15 | 7 |
| unnatural / literal | 31 | 11 | 10 |
| other grammar (binyan, tense, syntax) | 25 | 10 | 13 |
| invented word | 22 | 10 | 2 |
| agreement (gender / number) | 17 | 12 | 5 |
| preposition or collocation | 10 | 2 | 1 |
| foreign word or script | 10 | **0** | 6 |
| niqqud | 6 | 4 | 2 |

### Default vs tuned settings

Errors per 100 words in each model's own round:

| Model | Default | Tuned | Change |
|---|---|---|---|
| Qwen4-Max | 0.54 | **0.11** | −80% (without min_p) |
| Qwen3.8-Flash-Next | 1.22 | 0.56 | −54% |
| Inkling-2-Mini, local | 4.53 | 2.04 | −55% |
| Qwen3.8-27B | 3.22 | 1.65 | −49% |
| Qwen4-35B-A3B | 3.55 | 3.11 | −12% |
| Gemma-4-26B-A4B | 0.93 | 0.85 | −9% |

In round 1 the three open models were also compared side by side with tuned settings:

| Tuned settings, round 1 | Qwen3.8-27B | Qwen3.8-Flash-Next | Gemma-4-26B-A4B |
|---|---|---|---|
| Fluency 1–5 (default → tuned) | 2.72 → 3.53 | 3.97 → **4.47** | 4.25 → 4.25 |
| Task success 1–5 (default → tuned) | 3.16 → 3.53 | 3.88 → **4.25** | 4.12 → 3.72 |
| Best answer (16 tasks × 2 judges, 1 tie) | 3 | **25** | 3 |
| Median answer length, words (default → tuned) | 168 → 55 | 140 → 64 | 158 → 162 |
| Grammar questions, of 28 (default → tuned) | 25 → 26 | 27 → **28** | 24 → 27 |
| Answers with Arabic or Chinese letters, of 43 (default → tuned) | 4 → **0** | 0 → 0 | 0 → 0 |

What changes with tuned settings:

- **The Qwen3.8 models write much shorter answers** (a median of 55–64 words instead of 140–168), with far fewer
  errors. Task success still went up, so the shorter answers did not cost completeness on these tasks.
- **The 27B stops mixing Arabic and Chinese letters into Hebrew,** and makes half as many errors. It is still the
  weakest of the three.
- **Gemma hardly changes.** Its task success drops a little: with tuned settings it often offered several versions
  where one was asked for (three translations, two WhatsApp messages), and the judges marked that down.
- **Qwen4-35B-A3B gains little,** and with the Hebrew system prompt its local 8-bit build gave wrong facts
  ([Qwen4 vs Qwen3.8](#qwen4-vs-qwen38)). Test a system prompt on Qwen4 before reusing one written for Qwen3.8.
- **Inkling halves its errors,** but with the Hebrew system prompt it answers "I am not sure" to 7 of the 89
  knowledge questions in each run, even easy ones.

## Hebrew knowledge

89 questions, greedy decoding with no system prompt. Points per part:

| Part | Qwen3.8-27B | Qwen3.8-Flash-Next | Qwen4-35B-A3B | Inkling-2-Mini | Qwen4-Max |
|---|---|---|---|---|---|
| Israeli history (20) | 19 | 19 | 17.5 | 17.5 | **20** |
| Israeli geography (10) | 6.5 | **10** | 8.5 | 9 | **10** |
| Hebrew literature and culture (12) | 3 | 9 | 2 | 3 | **10.5** |
| Judaism (8) | **8** | **8** | 7.25 | **8** | **8** |
| Finance (12) | 6.5 | 10 | 6.5 | 7 | **12** |
| Hebrew language (11) | 8.5 | 9 | 6 | 9 | **9.5** |
| World knowledge (11) | **11** | **11** | **11** | **11** | **11** |
| False premise (5) | 4.5 | **4.75** | 1.75 | 3 | 4.5 |
| **Total, plain** | 75% | 91% | 68% | 76% | **96%** |
| **Total, tuned settings** | 74% | 91% | 64% | 76% | **97%** |

The models were judged in three rounds (27B, Flash-Next and Qwen4-35B-A3B on 4 December, Qwen4-Max on 5 December,
Inkling later the same day). Flash-Next and Qwen4-35B-A3B were judged again in later rounds and scored within about
1 point of these numbers, so the rounds compare well.

- **Every model knows world facts; the differences are in Israeli and Hebrew topics,** above all Hebrew literature:
  10.5 of 12 for Qwen4-Max and 9 for Flash-Next, but 2–3 for the other three.
- **Flash-Next against the others, question by question:** it beat the 27B 18–3 (p = 0.002) and Qwen4-35B-A3B 27–3
  (p < 0.0001). The 27B beat Qwen4-35B-A3B 18–8 without a system prompt (p = 0.08) and 16–5 with tuned settings
  (p = 0.03).
- **False premises:** the Qwen3.8 models and Qwen4-Max rejected almost all five, Inkling about half, and
  Qwen4-35B-A3B fewer than half ([examples](#qwen4-vs-qwen38)).
- **Qwen4-35B-A3B also talks more:** a median of 11–13 words per answer against 7–9 for the others, although every
  question asks for one sentence. 9 of its 89 answers without a system prompt contained foreign words or letters
  ("surface", "Iron", "gegen"); the 27B had 2 and Flash-Next none.
- **The Hebrew system prompt changed most scores by less than 2 points.** The exception is Qwen4-35B-A3B's local
  8-bit build: it dropped from 68% to 64% and named the wrong first prime minister. Its BF16 version did not
  ([details](#qwen4-vs-qwen38)).
- **Inkling's typical errors:** it credits "ירושלים של זהב" to Natan Alterman, and names Ramat Gan or Rosh HaAyin as
  the city that grew out of Ahuzat Bayit.

## Grammar, reasoning and thinking

### Grammar (28 multiple-choice questions)

With thinking off:

| Category | Qwen3.8-27B | Qwen3.8-Flash-Next | Gemma-4-26B-A4B | Qwen4-35B-A3B | Inkling-2-Mini\* | Qwen4-Max |
|---|---|---|---|---|---|---|
| numerals | 3/4 | 4/4 | 3/4 | 2/4 | 4/4 | 4/4 |
| agreement | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| construct state | 1/2 | 2/2 | 2/2 | 1/2 | 2/2 | 2/2 |
| prepositions | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| verb forms / binyanim | 4/4 | 4/4 | 4/4 | 3/4 | 4/4 | 4/4 |
| roots | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 |
| homographs | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| idioms | 3/4 | 4/4 | 3/4 | 2/4 | 4/4 | 4/4 |
| spelling | 2/2 | 1/2 | 0/2 | 2/2 | 2/2 | 2/2 |
| **All, thinking off** | 25 | 27 | 24 | 21 | **28** | **28** |
| **All, tuned** | 26 | **28** | 27 | 23 | 26 | 27 |
| **All, thinking on** | 27 | 27 | 26 | 27 | 26 | **28** |

\* Inkling still thinks a little in its "thinking off" mode.

- **Thinking on, the models are level** (26–28). None of the differences between the six models with thinking on is
  significant on 28 items.
- **Qwen4-35B-A3B is the weakest with thinking off** (21), and gets 27 once it thinks.
- **What the first three models got wrong:**
  - 27B: an ungrammatical construct form in every mode ("בית ספר החדש", "הבית הספר החדש"); "עשרים ושתיים שקלים"
    with thinking off; it read "שבר את הכלים" literally, as "destroyed property".
  - Flash-Next: "לחילופין" instead of the Academy's "לחלופין" with thinking off; "שתי שבועות" with thinking on (see
    [the mistakes](#what-the-mistakes-look-like)). With tuned settings it got all 28 right.
  - Gemma: "חמש ספרים" instead of "חמישה ספרים" with thinking off; the Academy spellings "תכנית" and "לחילופין"; and in
    every mode it read "עבר לסדר היום" as "changed its priorities" (it means "ignored the matter and carried on").

### Reasoning in Hebrew (36 items, thinking on)

| Part | Qwen3.8-27B | Qwen3.8-Flash-Next | Gemma-4-26B-A4B | Qwen4-35B-A3B | Inkling-2-Mini | Qwen4-Max |
|---|---|---|---|---|---|---|
| Math word problems | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| Native Hebrew logic / verbal reasoning (INCLUDE) | 6/12 | 5/12 | **7/12** | 6/12 | 5/12 | **7/12** |
| STEM, human-translated (Global-MMLU) | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| Israeli driving theory (INCLUDE) | 5/6 | 5/6 | 4/6 | 5/6 | 5/6 | 5/6 |
| **All** | 29 | 28 | 29 | 29 | 28 | **30** |

- Math and translated STEM are easy for every model. Reasoning that depends on Hebrew itself, the native Israeli
  logic and verbal-reasoning questions, is where they all struggle: 5–7 of 12.
- The models fail on mostly the same items. 6 items were missed by all of the first three models: 5 native logic and
  verbal-reasoning questions and 1 driving-theory question.

### How they think

With thinking on:

| Model | Effort | Grammar: median tokens | Grammar: Hebrew share of the letters in the thinking | Reasoning: median tokens | Reasoning: Hebrew share | Traces mostly in Hebrew |
|---|---|---|---|---|---|---|
| Qwen3.8-27B | medium | 404 | 16% | 711 | 5% | 0 of 64 |
| Qwen3.8-Flash-Next | medium | 434 | 15% | 729 | 4% | 0 of 64 |
| Gemma-4-26B-A4B | (none) | 766 | 24% | 1,718 | 18% | 0 of 64 |
| Qwen4-35B-A3B | high | 374 | 24% | 577 | 8% | 0 of 64 |
| Inkling-2-Mini | high | 1,744 | 22% | 846 | 13% | 0 of 64 |
| Qwen4-Max | high | 236 | 31% | 443 | 9% | 3 of 64 |

Token counts include the answer.

- **Every model reasons mostly in English,** even though the prompt is entirely Hebrew. The Hebrew in their thinking
  is mostly words quoted from the question.
- **Gemma thinks about twice as long as the Qwen models,** with the longest tail (up to ~9k tokens on logic
  questions). Inkling thinks long on grammar questions; Qwen4-Max thinks the least.
- Chinese almost never shows up in the thinking: at most 4 characters in all of one model's traces.

## Reading Hebrew documents from images

12 Hebrew documents were written for this test: an invoice, a government-style form with check boxes, a formal
letter, a bank statement, an internal procedure with numbered clauses, a price list, IT instructions mixing Hebrew,
English and numbers, a vocalized children's text, a two-column news article, small-print terms of use, a narrow
supermarket receipt, and a note in a handwriting-style font. All names, companies and numbers are made up.

Each document was rendered by Chrome at A4 width (about 150 dpi) and saved twice:

- **clean**, as from a digital PDF;
- **scanned**: grey paper, a 0.6–1.4° tilt, blur, noise, lower resolution and JPEG compression.

Each model transcribed all 24 pages and answered 42 short questions about the scanned pages: amounts, ID numbers,
dates, names. The prompts were in Hebrew, with thinking off and greedy decoding. The Qwen models read the images at
native resolution (an A4 page is about 900 image tokens). Gemma 4 ran twice: at its default image budget of 280
tokens per image, and at its maximum, 1120. Inkling-2-Mini and Qwen4-Max were not tested on documents.

IBM's **Granite Docling V2** works differently. It is a small model made only to convert documents. It turns a page
image into DocLang, IBM's markup for text, tables and layout, and it takes no questions or instructions. Its 2B and
500M versions transcribed the 24 pages with their fixed prompt, `<doclang>`, and greedy decoding. IBM's docling-core
turned the output into markdown, which was scored like the other models' transcriptions. Hebrew is not on Docling
V2's list of languages; Arabic is.

Docling cannot answer the 42 questions, so a second check needs none. 33 of the answers are printed on the scanned
page: every ID number, date and text answer, and every amount with at least three digits. The check counts how many
of them appear in each model's own transcription of that scan ([`vision/facts_kept.py`](vision/facts_kept.py)).

[See the pages](vision/images): for example, [a scanned invoice](vision/images/invoice_scan.jpg) and
[the small print](vision/images/smallprint_clean.png).

| | Qwen3.8-27B | Qwen3.8-Flash-Next | Qwen4-35B-A3B | Gemma-4-26B-A4B, 280 image tokens | Gemma-4-26B-A4B, 1120 image tokens | Granite Docling V2 500M | Granite Docling V2 2B |
|---|---|---|---|---|---|---|---|
| Word F1, clean pages (higher is better) | 0.82 | 0.59 | 0.58 | 0.96 | **0.98** | 0.88 | 0.94 |
| Word F1, scanned pages | 0.64 | 0.46 | 0.65 | 0.95 | **0.98** | 0.79 | 0.86 |
| Questions answered correctly (scans) | 33/42 | 32/42 | 37/42 | 40/42 | **41/42** | — | — |
| Key facts kept in the scan transcriptions, of 33 | 24 | 25 | 28 | **33** | **33** | 26 | 27 |
| Pages (of 24) with Hebrew written backwards | 5 | 12 | 9 | **0** | **0** | **0** | **0** |
| Reversed words / reversed numbers | 51 / 3 | 168 / 20 | 156 / 17 | **0 / 0** | **0 / 0** | **0 / 0** | **0 / 0** |
| Seconds per item (Mac) | 11.8 | 5.3 | **2.8** | **2.8** | 5.4 | 3.8 per page | 6.2 per page |

Word F1 compares the words of the transcription with the words of the page, in any order. It is the main score
here, because the order in which side-by-side fields are read is often a matter of taste. The character error rate
(which also counts order) and per-document scores are in [`results/tables.md`](results/tables.md).

- **Gemma reads Hebrew documents far better than all three Qwen models.** Even at its default 280 image tokens it
  transcribes about 95% of the words correctly on scans, and it answered 40 of 42 questions. It never wrote Hebrew
  backwards.
- **All three Qwen models sometimes write Hebrew backwards**, letter by letter, and reverse the digits of numbers.
  - From the scanned letter, Qwen3.8-27B wrote "התודעה: השריה תמלשמה םיכמסמ" (for "הנדון: דרישה להשלמת מסמכים").
  - From the clean invoice, Flash-Next wrote invoice number "71402" for 20417, date "26/30/1411" for 14/03/2026, and
    phone "32109590-04" for 04-9590123.
  - The 27B wrote clause numbers backwards in the procedure: "1.2" for 2.1, "1.3" for 3.1.
  - From the clean form, Qwen4-35B-A3B wrote "הינחה ףגא – םישורב הוונ תייריע" for "עיריית נווה ברושים – אגף
    החניה". On the clean news article it reversed 89 words, for a word F1 of 0.06.
- **Qwen4-35B-A3B answers more questions than the Qwen3.8 models** (37 of 42), but its transcriptions are not
  reliable.
- **The Qwen models also invent text.** The 27B turned the made-up town "עיריית נווה ברושים" into a real city,
  "עיריית נתניה". Given the parking-permit form, Flash-Next transcribed a different document altogether: "הודעת ביטול
  חוזה – חוזה שכירות", with names that are not on the page.
- **Scans hurt the Qwen3.8 models much more.** From clean to scanned, the 27B drops from 0.82 to 0.64 word F1. Gemma
  drops from 0.96 to 0.95.
- **Small print is the hardest page.** At 280 tokens Gemma reads 84% of it, at 1120 tokens 98%. For dense pages,
  raise Gemma's image budget (`max_soft_tokens`). The 27B read only 15% of the clean small print.
- **Gemma's weak spot is reading order.** At 1120 tokens it read the scanned two-column article's paragraphs in the
  wrong order. Every word was right, but the text was out of sequence.
- **Flash-Next with more image tokens:** a second run with llama.cpp's `--image-min-tokens 1024` gave the same
  picture (word F1 0.54 / 0.49, 32/42). Flash-Next's vision ran only through llama.cpp, because mlx-vlm does not
  support its architecture yet; part of its weakness may come from llama.cpp's support for this new model.
- **Granite Docling V2 reads Hebrew words better than every Qwen model, and never writes Hebrew backwards.** The 2B
  gets 94% of the words right on clean pages and 86% on scans. The Qwen models get 46–82%.
- **But Docling leaves out whole fields, numbers included, with no sign that anything is missing.** The 2B dropped
  the invoice number and the letter's claim number, even from the clean pages. From the scans it also lost the VAT
  amount, the receipt's total, the checked box on the form and the line with the bank account number ("מספר חשבון:
  512-384920/61"). So it keeps fewer key facts (27 of 33) than Qwen4-35B-A3B (28), though more than Qwen3.8-27B
  (24). Gemma kept all 33.
- **Docling writes Hebrew tables from left to right.** The columns come out in reverse order, starting with the total.
  Each cell stays under its header, so the meaning survives. But its character error rate, which counts order, is
  23–32%, against 3.5–8.3% for Gemma.
- **The Docling 500M is weaker than the 2B.** On the scanned procedure it skipped the purpose paragraph and wrote the
  closing sentence five times. It scrambled the lines that mix Hebrew and English, and read "SecureLink" as
  "SecureLinux".

## Does compression or hosting change the results?

Every local run used compressed weights: Flash-Next at about 4.5 bits, the 27B, Gemma and Qwen4-35B-A3B at 8 bits.
Inkling ran in its native NVFP4, but on a local runtime whose support for it is new. To see whether that holds
them back, three models ran the whole test again on hosted servers through OpenRouter, with the same items,
prompts, settings and token limits. Each check was judged in its own blind round, with the local build side by
side, so every comparison below comes from a single round.

**Short answer: no.** None of the checks changed a model's ranking. The visible effects are small: the 4-bit
Flash-Next makes more spelling mistakes with default settings, the 8-bit Qwen4-35B-A3B handles the Hebrew system
prompt worse than BF16, and hosted Inkling knows about 4 points more.

### Check 1: Qwen3.8-Flash-Next, local 4.5-bit vs Alibaba's servers

Local: unsloth UD-Q4_K_XL (experts about 5.1 bits, n-gram table IQ4_NL). Hosted: Alibaba, which does not say at what
precision it serves the model. A Featherless FP8 endpoint was listed but had no capacity all day.

| | Local, UD-Q4_K_XL | Alibaba |
|---|---|---|
| Writing, errors per 100 words, tuned settings | 0.66 | 0.60 |
| Writing, errors per 100 words, default settings | 1.31 | 1.07 |
| Writing, tasks won (tuned / default) | 6 / 8 | 6 / 7 |
| Fluency, 1–5 (tuned / default) | 4.41 / 3.91 | 4.38 / 4.09 |
| Knowledge, plain | 90.4% | 89.3% |
| Knowledge, tuned settings | 91.0% | 88.2% |
| Grammar, 28 questions: thinking off / tuned / thinking on | 27 / 28 / 27 | 27 / 28 / 27 |
| Reasoning, 36 items, thinking on | 28 | 28 |

- **None of the differences is significant.** The sign tests give p = 1.0 for writing with both settings and for
  knowledge without a prompt, and p = 0.25 for knowledge with tuned settings (3–0 for the local build).
- **The one visible effect of compression:** with default settings, the 4-bit build made more spelling mistakes and
  invented words: 30 against 7, counting both judges. An example is "מדעי המחדרה" for "מדעי המחשב". With tuned
  settings the gap closes, at 5 against 4.
- **Both versions get the same knowledge questions wrong**, for example who won the Nobel Prize in Literature
  (Agnon), the meaning of "לא דובים ולא יער" and the expansions of פק"מ and עו"ש. Those errors come from the model,
  not the compression.
- **The hosted model thinks more in Hebrew:** 38% of the letters in its thinking on grammar questions and 26% on
  reasoning, against 15% and 4% locally. Its scores did not change.

### Check 2: Qwen4-35B-A3B, local 8-bit vs full precision (BF16)

Local: `ggml-org` Q8_0 (n-gram table IQ4_NL). Hosted: Featherless, BF16.

| | Local, Q8_0 | Featherless, BF16 |
|---|---|---|
| Writing, errors per 100 words, tuned settings | 3.11 | 2.55 |
| Writing, errors per 100 words, default settings | 3.32 | 3.16 |
| Writing, tasks won (tuned / default) | 7 / 6 | 9 / 10 |
| Fluency, 1–5 (tuned / default) | 3.03 / 2.81 | 3.22 / 3.34 |
| Knowledge, plain | 68.3% | 65.4% |
| Knowledge, tuned settings | 65.4% | 69.1% |
| Hebrew literature, of 12 (plain) | 2 | 1.5 |
| Grammar, 28 questions: thinking off / tuned / thinking on | 21 / 23 / 27 | 23 / 20 / 25 |
| Reasoning, 36 items, thinking on | 29 | 30 |
| Answers with Chinese, Arabic or Cyrillic letters, of 107 (default settings) | 8 | 17 |

- **A draw.** In writing, p = 0.80 with tuned settings and p = 0.45 with default settings. In knowledge, BF16 won 7
  questions and lost 10 without a prompt, and won 8 and lost 5 with tuned settings.
- In the same round, Flash-Next beat both: the 8-bit build on 15 of 16 tasks with tuned settings, BF16 on 12.
- **One difference: the Hebrew system prompt.** With it, the 8-bit build dropped from 68% to 65% on knowledge in
  this round and named the wrong first prime minister. BF16 rose from 65% to 69% and named Ben-Gurion.
- **BF16 still mixes other scripts into Hebrew:** "הוא חוזר最后一次 אחרי העז", "להחליף כוח אדם without פגיעה בשירות",
  "(הاسم העט)" and "רחל שпиזאק". Users report the same problem in German and Japanese, and Unsloth reproduced the
  German one with the original weights (see [other people's tests](#other-peoples-tests-of-qwen4)). Qwen4-35B-A3B's
  weakness in Hebrew comes from the model, not from compression.

### Check 3: Inkling-2-Mini, Ollama on the Mac vs DeepInfra

The same NVFP4 weights both ways (DeepInfra serves FP4, as do all of Inkling's providers on OpenRouter), so this
checks the local runtime, not compression.

| | Local (Ollama 0.40.21, MLX runner) | Hosted (DeepInfra, FP4) |
|---|---|---|
| Writing, errors per 100 words, tuned settings | 2.04 | 1.64 |
| Writing, errors per 100 words, default settings | 4.53 | 5.11 |
| Writing, tasks won (tuned / default) | 8 / 8 | 7 / 6 |
| Fluency, 1–5 (tuned / default) | 3.81 / 3.38 | 3.88 / 3.09 |
| Writing, tasks Flash-Next won against it, of 16 (tuned / default) | 13 / 13 | 9 / 11 |
| Knowledge, plain | 75.8% | 79.8% |
| Knowledge, tuned settings | 75.6% | 79.8% |
| Hebrew literature, of 12 (plain) | 3 | 4 |
| Grammar, 28 questions: thinking "off" / tuned / thinking on | 28 / 26 / 26 | 26 / 26 / 27 |
| Reasoning, 36 items, thinking on | 28 | 29 |

Flash-Next, judged in the same round as a reference, scored 0.60 / 1.06 errors per 100 words.

- **Writing: a draw.** The local version won 8 tasks and lost 7 with tuned settings, and won 8 and lost 6 with
  default settings.
- **Knowledge: the hosted version is a little better.** It won 5 questions and lost 1 without a prompt (p = 0.22),
  and won 6 and lost none with tuned settings (p = 0.03). Even with greedy decoding, only 46 of the 89 answers came
  out identical, so the two runtimes compute slightly differently. Thinking Machines say that support for looped
  models in local runtimes is new.
- **Thinking effort was matched by name.** Ollama and the hosted chat template take the same effort names, so both
  sides ran `minimal` in the thinking-off modes and `high` with thinking on. OpenRouter's
  `reasoning: {enabled: false}` was not used: it makes DeepInfra skip the thinking entirely, so the two sides would
  not have matched.
- **Token limits:** even with the raised limits, 2 answers ran out locally and 5 hosted, mostly in a thinking loop.

### Check 4: Qwen3.8-27B reading documents, 8-bit vs BF16

The document test ran again with the 27B's original BF16 weights. Same result: word F1 0.80 on clean pages and 0.66
on scans (8-bit: 0.82 / 0.64), 33 of 42 questions (8-bit: 33), and Hebrew written backwards on the same 5 pages
(15 words and 5 numbers). Writing Hebrew backwards is not caused by quantization.

### Cost

The four hosted runs cost $0.50 in total: $0.39 for hosted Flash-Next, Qwen4-35B-A3B BF16 and Qwen4-Max together, and
$0.11 for Inkling.

## Model by model

**Qwen3.8-Flash-Next** (MoE preview, 125B, ~4.5-bit locally). The best open model for Hebrew text.

- With tuned settings: 0.5–0.7 errors per 100 words, and preferred over every other open model on most tasks.
- 91% on knowledge, with 9 of 12 on Hebrew literature. It never mixed foreign letters into Hebrew.
- Weak at reading documents (32 of 42 questions), where it sometimes writes Hebrew backwards.
- Needs 104 GiB at 4.5 bits, so it barely fits on a 128 GB Mac.

**Gemma-4-26B-A4B** (MoE, 26B). The best at reading documents, and the judges' first choice out of the box.

- 0.93 errors per 100 words with default settings, and preferred over Flash-Next on 9 of 16 tasks (4 lost, not
  significant). Tuned settings barely help it, so Flash-Next overtakes it there (14–1).
- Reads Hebrew documents far better than every Qwen model, and never writes Hebrew backwards.
- Sometimes mixes English fragments into Hebrew. Not tested on knowledge.

**Qwen3.8-27B** (dense, 27B). Usable only with tuned settings, and still behind Flash-Next.

- 3.22 errors per 100 words with default settings, the most of round 1. It mixes Arabic and Chinese letters into
  Hebrew. Tuned settings halve the errors and stop the foreign letters.
- 74–75% on knowledge, 3 of 12 on Hebrew literature.
- Among the Qwen models it transcribes clean documents best, but it too writes Hebrew backwards (5 of 24 pages).

**Qwen4-35B-A3B** (MoE, 35B). Fast, but not an upgrade for Hebrew ([details](#qwen4-vs-qwen38)).

- 3.3–3.6 errors per 100 words with default settings and 3.1 with tuned settings, so tuning barely helps. Full
  precision (BF16) is no better. It mixes Chinese, Arabic and English into Hebrew at both precisions.
- 64–69% on knowledge, and it accepts false premises. With the Hebrew system prompt, the local 8-bit build gave
  wrong facts.
- Ties on reasoning, answers more document questions than the Qwen3.8 models, and is the fastest Qwen model
  measured: 75 tokens/s for one stream.

**Inkling-2-Mini** (looped MoE, 26B, NVFP4). Strong on grammar questions and reasoning, weak at writing Hebrew.

- 1.6–2.0 errors per 100 words with tuned settings and 4.5–5.1 with default settings, the same locally and hosted.
  Its answers are short: 1,050–1,160 words across the 16 writing tasks, against 2,400–3,000 for Flash-Next.
- 76–80% on knowledge, 3–4 of 12 on Hebrew literature.
- Its thinking cannot be switched off, so even its "thinking off" answers take 100–500 extra tokens.

**Qwen4-Max** (closed, size not published). The best Hebrew in this test, but only through Alibaba's API.

- With tuned settings, the two judges together marked 4 errors in its 16 answers (about 1,800 words, read by
  both judges): 0.11 per 100 words. It beat
  Flash-Next on all 16 tasks with tuned settings and on 14 of 16 with default settings.
- 96–97% on knowledge, 10.5 of 12 on Hebrew literature, and it rejects false premises.
- It barely mixes in other scripts. It was slow on Alibaba's API: about 20 seconds for a short knowledge answer, with
  8 requests at a time.
- It is Alibaba's closed flagship, a separate model from Qwen4-35B-A3B, not a setting of it.

**Granite Docling V2** (IBM document converter, 2B and 500M). Reads Hebrew words well, but drops whole fields.

- It is not a chat model. It converts a page into text and cannot answer questions. Hebrew is not on its list of
  languages.
- The 2B gets 94% of the words right on clean pages and 86% on scans, more than any Qwen model. It never writes
  Hebrew backwards.
- It leaves out whole fields: the invoice and claim numbers, and on scans a VAT amount, a total and an account
  number. Do not rely on it alone for numbers.
- Small and fast: 2.6 GiB at 8-bit, about 6 seconds per page on the Mac. The 500M takes about 4 seconds but reads
  less.

## What the mistakes look like

**1. Arabic and Chinese letters inside Hebrew words (Qwen3.8-27B, default settings).** All from final answers:

- grammar question, thinking off: "כדי להשלים את המשפט **بشكل** תקינתי"
- grammar question, thinking on: "המילה "שקלים" היא **בذكورية**"
- writing, finance explanation: "**ריבית שנائية:** 4.5%"
- writing, logic puzzle: "זהו **פازل** קלאסי"
- writing, study advice: "...למגע הקרוב ביותר **לאדם另**?"

**2. Chinese, Arabic, Cyrillic and English inside Hebrew (Qwen4-35B-A3B, also with tuned settings).**

- 8-bit, writing: "גבוהה过头 שלנו", "ולוקחים את העז最后一次", "צפיפות תעסוקתית greater". In a knowledge answer:
  "עברה לחיות בעיירה alongside חסידה".
- BF16: "הוא חוזר最后一次 אחרי העז", "להחליף כוח אדם without פגיעה בשירות", "(הاسم העט)", "רחל שпиזאק".

**3. Foreign fragments in other models.**

- Gemma: "**עכשYLE** השמש שולחת..." (explanation for a child); "עובדים **rested** (נחים)" and "שיעורי שחיקה **מתק
  advancing**" (persuasive paragraph).
- Inkling, hosted: "תוכנית **пилотית**", "**بقية** המשפט", "האוויר מלא **בجزي**־קטן", "למשוך **talentים**".
- Inkling, local: "**CS** נראה טבעי", "ב**horizon** ההלוואה".

**4. Invented and wrong words.**

- 27B: "הכחול **נפוזר** לכל הכיוונים" (מתפזר); "ממתינים **לישראון** מידיכם... **חג שמח!**" in a WhatsApp invitation to a
  Friday barbecue. With tuned settings too: "ריבית משתנה (או **מובטלת**)" ("unemployed") and "בעיית **הגלשן**" in the
  wolf, goat and cabbage puzzle.
- Flash-Next: "**מדעי המחדרה**" (three times, for מדעי המחשב); "**פסידות** כפולה".
- Inkling, hosted: "ויגיעים אליך".

**5. A grammar rule made up during thinking (Flash-Next, grammar question).** Asked to fill in "בעוד ___ שבועות",
it reasoned in English:

> "שבוע" (week) is a masculine noun. However, its plural form "שבועות" has a feminine-looking ending (ות). In
> Hebrew, when a noun is in the plural form ending with "ות", it is treated as feminine plural…

It answered "שתי שבועות", which is wrong. With thinking off, and with tuned settings, it got this item right.

**6. Niqqud.** The reference is "הַיְלָדִים שִׂחֲקוּ בֶּחָצֵר עַד שֶׁיָּרַד הַגֶּשֶׁם".

- With default settings, none of the first three models got it right: every one vocalized "בחצר" wrongly (בַּחֲצֵר
  or בַּחָצֵר). The 27B also wrote "שֶׁחִקּוּ" (shin instead of sin), with an explanation that makes no sense ("יש
  דגש בצירוי החולם המופחת").
- With tuned settings, Flash-Next wrote "הַיְּלָדִים שִׂחֲקוּ בֶּחָצֵר עַד שֶׁיָּרַד הַגֶּשֶׁם", which differs from the
  reference only by the dagesh in הַיְּלָדִים, which many texts accept. The other two were still wrong.

**7. Knowing the answer in a quiz but not in writing.** In the multiple-choice question, the first three models
picked the right meaning of "לא דובים ולא יער": the story is entirely made up. Asked in free writing to explain the
idiom and its source, all three got it wrong, under both settings. They said it means "confusion" or "a double loss",
and invented sources: a Hasidic parable about a poor man hunting bears, a Spanish saying ("Ni perros ni gatos"), a
Russian proverb quoted in Cyrillic, and a quote from Mishnah Avot. The real source is the Talmud (Sotah 47a).

## Speed and memory

| Model | Runtime | Weights on disk | One stream | In the test runs |
|---|---|---|---|---|
| Qwen3.8-27B | mlx-lm 0.32.2 | 27 GiB (MLX 8-bit) | 16 tokens/s | 5–6 tokens/s per stream, 8 at a time |
| Qwen3.8-Flash-Next | llama.cpp (`llama-server`) | 104 GiB (UD-Q4_K_XL) | 43 tokens/s | 11–14 tokens/s per stream, 8 at a time |
| Gemma-4-26B-A4B | mlx-lm 0.32.2 | 26 GiB (MLX 8-bit) | — | ~42 tokens/s, one at a time |
| Qwen4-35B-A3B | llama.cpp b12977 (`llama-server`) | 46 GiB (Q8_0) | **75 tokens/s** | ~20 tokens/s per stream, 8 at a time |
| Inkling-2-Mini | Ollama 0.40.21 (MLX runner) | 19 GiB (NVFP4) | — | 44–60 tokens/s per request, 4 sent at a time |
| Granite Docling V2 2B | mlx-vlm 0.8.1 | 2.6 GiB (MLX 8-bit) | — | 6.2 seconds per page, one at a time |
| Granite Docling V2 500M | mlx-vlm 0.8.1 | 1.0 GiB (BF16) | — | 3.8 seconds per page, one at a time |

- "One stream" is the same Hebrew writing prompt, 400 tokens, temperature 0.
- The speeds come from different runtimes and batch sizes, so they are only a rough guide.
- Qwen4-35B-A3B's n-gram table is loaded lazily: its server process used about 45 GB.
- Inkling's thinking makes it slow per answer despite its decode speed: a writing task took 41–62 seconds locally
  and about 10 seconds hosted.

### Why a 125B MoE runs on a 128 GB Mac

Memory depends on the **total** number of parameters, because every expert must be loaded. Speed depends on the
**active** ones, because each token uses only a few experts.

- Qwen3.8-Flash-Next has about 180B parameters in all: 125B in the main model (6B active per token), a 51B n-gram
  embedding table and 4B for multi-token prediction. In BF16 the files are about 330 GiB; in 8-bit about 175 GiB.
- At ~4.5 bits per weight (unsloth's UD-Q4_K_XL) it is 104 GiB. On a Mac the GPU shares the 128 GB of unified
  memory with the CPU, so the whole model fits on one machine.
- On 80 GB GPUs, BF16 or FP8 weights need several cards. Quantizing to 4 bits, or keeping the n-gram table in CPU
  memory, cuts the number of cards needed.
- Qwen3.8-27B (dense) is 54 GB in BF16 and fits on one 80 GB GPU. Gemma-4-26B-A4B is about 50 GB in BF16, also one
  card, and with ~4B active parameters it is much faster per token than the dense 27B.

## Setup

| Model | Weights | Runtime, text | Runtime, images |
|---|---|---|---|
| Qwen3.8-27B | `Qwen/Qwen3.8-27B`, converted to MLX 8-bit | mlx-lm 0.32.2 | mlx-vlm 0.8.1 (8-bit conversion with the vision tower) |
| Qwen3.8-Flash-Next | `unsloth/Qwen3.8-Flash-Next-GGUF` UD-Q4_K_XL | llama.cpp 1.0.0 | llama.cpp with `mmproj-F16.gguf` |
| Gemma-4-26B-A4B | `mlx-community/gemma-4-26b-a4b-it-8bit` | mlx-lm 0.32.2 | mlx-vlm 0.8.1 |
| Qwen4-35B-A3B | [`ggml-org/Qwen4-35B-A3B-GGUF`](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) Q8_0, as re-uploaded on 4 December 2026 at 12:37 UTC (n-gram table IQ4_NL) | llama.cpp b12977 (Qwen4 support starts at b12969) | llama.cpp with the Q8_0 `mmproj` |
| Inkling-2-Mini | Ollama's `inkling-2-mini` (NVFP4; the same weights as the `26b-a5b-nvfp4` tag) | Ollama 0.40.21, MLX runner | — |
| Granite Docling V2 2B | [`ibm-granite/granite-docling-v2-2b-mlx`](https://huggingface.co/ibm-granite/granite-docling-v2-2b-mlx) (IBM's MLX 8-bit build) | — | mlx-vlm 0.8.1; DocLang to markdown with docling-core 2.110.0 |
| Granite Docling V2 500M | [`ibm-granite/granite-docling-v2-500m-mlx`](https://huggingface.co/ibm-granite/granite-docling-v2-500m-mlx) (IBM's MLX build, BF16) | — | the same |
| Hosted runs | see [Models tested](#models-tested) | OpenRouter, one provider, no fallback | — |

Hardware: Apple M5 Max, 128 GB unified memory. One model ran at a time.

## Limitations

- **Small sets, one run each.** 16 writing tasks, 89 knowledge questions, 28 grammar questions, 36 reasoning items
  and 12 documents, each run once. Differences of a few items are noise; the sign tests say which differences hold
  up.
- **LLM judges.** The writing and knowledge scores come from Claude (Anthropic) instances, not native-speaker raters.
  They were blind, and each round had two judges reading in opposite orders, but read the raw answers in
  `results/` if you want to check. One writing task (grammar correction) contains "שתבוא אצלי", which has Mishnaic
  precedent; the judges treated it as an error to fix.
- **Separate judging rounds.** Writing scores from different rounds are not exactly comparable; Flash-Next's score
  moved by up to 0.25 errors per 100 words between rounds. Compare inside a round, or against Flash-Next.
- **Different compression and runtimes.** The local models ran at different precisions on different runtimes. The
  hosted checks found no real effect for Flash-Next, Qwen4-35B-A3B and Inkling; the 27B was checked at BF16 only on
  documents, and Gemma was not checked.
- **Different thinking effort.** The Qwen3.8 models thought at `medium`, Qwen4, Qwen4-Max and Inkling at `high`;
  Gemma has no setting. Qwen3.8's default `xhigh` thinks longer and may score higher on reasoning. Inkling cannot
  switch its thinking off.
- **Hosted endpoints cannot be inspected.** OpenRouter lists Featherless as BF16 and DeepInfra as FP4; Alibaba does
  not state its precision, and its API does not accept min_p.
- **Not every model ran every part.** Gemma was not tested on knowledge; Inkling and Qwen4-Max were not tested on
  documents. Granite Docling V2 ran only the document transcriptions, because it cannot answer questions.
- **The key-facts check is lenient.** It asks only whether an answer appears somewhere in the transcription, not
  whether it sits next to the right label.
- **New software.** Qwen4's support in llama.cpp was one day old, support for looped models like Inkling in local
  runtimes is new, and Granite Docling V2 was about two weeks old.
- **Gemma batching.** mlx-lm 0.32.2's batched generator slowed to under 1 token/s per sequence on Gemma 4 once
  answers passed ~2,400 tokens. Gemma's later runs went one prompt at a time, with the same sampling. This changes
  speed, not results.
- **Synthetic documents.** The document images are rendered from HTML, then degraded to look scanned. Real scans,
  photos and handwriting are harder.
- **New test items.** The knowledge, grammar and writing items were written for this test and have not been
  validated elsewhere.

## Reproduce

```bash
pip install mlx-lm==0.32.2 requests        # plus llama.cpp's llama-server for Flash-Next and Qwen4
MODEL=path/to/Qwen3.8-27B-8bit ./run_27b.sh                  # Qwen3.8-27B via mlx-lm
GGUF=path/to/Qwen3.8-Flash-Next-UD-Q4_K_XL-00001-of-00004.gguf ./run_flash_next.sh
GEMMA=path/to/gemma-4-26b-a4b-it-8bit ./run_gemma.sh          # all Gemma runs, including tuned
MODEL=... GGUF=... ./run_tuned.sh                            # tuned settings for the two Qwen3.8 models
python grade.py                         # accuracy, thinking stats, foreign-script check -> results/summary.json
python judge_writing.py build --mode nothink --dir judge/nothink   # blind file + key for the judges
#   judges follow judge/JUDGE_PROMPT.md and write judge/nothink/scores_*.json
python judge_writing.py tally --dir judge/nothink                  # -> results/writing_summary_nothink.json
#   same for --mode tuned --dir judge/tuned

pip install mlx-vlm==0.8.1               # in a separate environment: it upgrades transformers
python3 vision/build_vision.py           # renders the documents (needs Google Chrome) -> vision/images, items.jsonl
VPY=... GEMMA=... QWEN_HF=path/to/Qwen/Qwen3.8-27B GGUF=... MMPROJ=path/to/mmproj-F16.gguf ./vision/run_vision_all.sh
python3 vision/grade_vision.py           # -> vision/results/summary.json
python make_tables.py                    # -> results/tables.md

# Qwen4-35B-A3B (llama.cpp b12969 or newer), plus the knowledge set for the Qwen3.8 models
QWEN4=path/to/Qwen4-35B-A3B-Q8_0-00001-of-00003.gguf MMPROJ=path/to/mmproj-Qwen4-35B-A3B-Q8_0.gguf \
  MODEL=... GGUF=... ./run_qwen4.sh
python grade.py summary_qwen4.json       # -> results/summary_qwen4.json
python judge_writing.py build --mode nothink --dir judge/q4_nothink --models qwen38-27b qwen38-flash-next qwen4-35b-a3b
python judge_writing.py tally --dir judge/q4_nothink        # -> results/writing_summary_q4_nothink.json; same for tuned
python grade_knowledge.py build --mode plain --dir judge/knowledge_plain
#   judges follow judge/KNOWLEDGE_JUDGE_PROMPT.md and write judge/knowledge_plain/scores_*.json
python grade_knowledge.py tally --dir judge/knowledge_plain  # -> results/knowledge_summary_plain.json; same for tuned
python3 vision/grade_vision.py           # adds Qwen4 to vision/results/summary.json

# Hosted runs through OpenRouter (key in OPENROUTER_API_KEY or ~/.config/openrouter/key), one provider, no fallback
MODEL=qwen/qwen3.8-flash PROVIDER=Alibaba NAME=qwen38-flash-next-alibaba EXTRA=--drop-min-p ./run_openrouter.sh
MODEL=qwen/qwen4-35b-a3b PROVIDER=Featherless QUANT=bf16 NAME=qwen4-35b-a3b-bf16 EFFORT=high ./run_openrouter.sh
MODEL=qwen/qwen4-max PROVIDER=Alibaba NAME=qwen4-max EXTRA=--drop-min-p EFFORT=high ./run_openrouter.sh
python grade.py summary_q4_api.json      # -> results/summary_q4_api.json
python judge_writing.py build --mode tuned --dir judge/fn_api_tuned --models qwen38-flash-next qwen38-flash-next-alibaba
python judge_writing.py build --mode tuned --dir judge/q4_api_tuned \
  --models qwen38-flash-next qwen4-35b-a3b qwen4-35b-a3b-bf16 qwen4-max        # same for --mode nothink
python grade_knowledge.py build --mode plain --dir judge/knowledge_fn_api_plain --models qwen38-flash-next qwen38-flash-next-alibaba
python grade_knowledge.py build --mode plain --dir judge/knowledge_q4_api_plain \
  --models qwen4-35b-a3b qwen4-35b-a3b-bf16 qwen4-max                           # same for --mode tuned
#   judges as above, then tally each folder

# Inkling-2-Mini, locally through Ollama (0.40.21 or newer) and hosted on OpenRouter (DeepInfra, FP4)
BACKEND=ollama ./run_inkling.sh          # OLLAMA_URL and MODEL can be overridden
BACKEND=openrouter ./run_inkling.sh
python grade.py summary_inkling.json     # -> results/summary_inkling.json (every model)
python judge_writing.py build --mode tuned --dir judge/ink_tuned \
  --models qwen38-flash-next inkling-2-mini inkling-2-mini-deepinfra           # same for --mode nothink
python grade_knowledge.py build --mode plain --dir judge/knowledge_ink_plain \
  --models inkling-2-mini inkling-2-mini-deepinfra                             # same for --mode tuned

# Granite Docling V2 (documents only): mlx-vlm runs the model; docling-core, in its own environment, converts DocLang
VPY=path/to/mlx-vlm/python; DPY=path/to/docling-core/python   # pip install mlx-vlm==0.8.1 / pip install docling-core
$VPY vision/run_docling.py generate --model path/to/granite-docling-v2-2b-mlx --name granite-docling-v2-2b
$DPY vision/run_docling.py convert --name granite-docling-v2-2b               # same for the 500M
python3 vision/grade_vision.py           # adds Docling to vision/results/summary.json
python3 vision/facts_kept.py             # key facts kept, every model -> vision/results/facts_kept.json
```

Run one model at a time: two of them together do not fit in 128 GB. The runs are resumable, so items that already
have an answer are skipped. The items are already built in `items/` and `vision/`.

## Files

- `items/`: the test items: `writing.jsonl`, `language.jsonl` (grammar), `reasoning.jsonl` and `knowledge.jsonl`
  (made by `build_items.py` and `build_knowledge.py`).
- `system_he.txt`: the Hebrew system prompt of the tuned settings.
- `run.py`: runs one model on one set, with the backends `mlx`, `server` (llama.cpp), `openrouter` and `ollama`.
  The `run_*.sh` scripts make every run of this test.
- `results/<model>__<section>__<mode>.jsonl`: every prompt, answer, full thinking trace, token count and timing.
- `results/summary_inkling.json`: the latest auto-graded summary, with every model: grammar and reasoning accuracy,
  paired tests, thinking stats and the foreign-script check. `summary.json`, `summary_qwen4.json` and
  `summary_q4_api.json` are the same at earlier stages.
- `results/writing_summary_<round>.json`: judge totals and every error found, with its fix. The rounds are
  `nothink` / `tuned` (round 1), `q4_*` (round 2), `fn_api_*` (round 3), `q4_api_*` (round 4) and `ink_*`
  (round 5); `qwen_pairwise` is the first pass.
- `results/knowledge_summary_*.json`: knowledge scores per part and per question, for the same rounds.
- `results/tables.md`: the round-1 tables, generated by `make_tables.py`, with per-document scores for every model
  that read the documents.
- `judge/<round>/`: the blind file, both judges' raw scores and the label key. `judge/JUDGE_PROMPT.md` and
  `judge/KNOWLEDGE_JUDGE_PROMPT.md` are the rubrics.
- `vision/`: the document images, the known text of each page, the questions, every model's output and the scores.
  `run_docling.py` runs Granite Docling V2, and its raw DocLang output is in `vision/results/docling_raw/`.
  `facts_kept.py` counts the key facts kept in each transcription (`vision/results/facts_kept.json`).

## Sources and licence

- Reasoning items `include_logic` and `include_driving`:
  [CohereLabs/include-base-44](https://huggingface.co/datasets/CohereLabs/include-base-44) (Apache-2.0).
- `gmmlu_stem`: [CohereLabs/Global-MMLU](https://huggingface.co/datasets/CohereLabs/Global-MMLU), human-checked
  Hebrew translations only (Apache-2.0).
- Math problems, grammar and knowledge questions, writing tasks and the documents were written for this test. All
  names, companies, numbers and addresses in the documents are made up. The math answers were checked in Python.
- Code and results: MIT.
