# How good are open models at Hebrew?

**Qwen3.8 vs Qwen4 vs Gemma 4 vs Inkling-2-Mini vs Mistral 5 Nano vs Muse Glimmer 1.5: writing, knowledge, grammar,
reasoning, tool use and reading documents.**

A hands-on test of Hebrew in five open-weight models: Qwen3.8-27B, Qwen3.8-Flash-Next, Qwen4-35B-A3B,
Gemma-4-26B-A4B and Inkling-2-Mini. All five ran on one Mac (Apple M5 Max, 128 GB) in late November and early
December 2026. Alibaba's closed Qwen4-Max ran the same test as a reference. Three of the open models also ran on
hosted servers, to check that the local, compressed builds were not the reason for their scores. On 16 and 17
December, IBM's Granite Docling V2, a small open model made only to convert documents, ran the document part on the
same Mac.

More checks followed on 17–23 December:

- **Mistral 5 Nano Preview**, released on 17 December, ran on Mistral's servers next to hosted Qwen3.8-27B (FP8) and
  Flash-Next. Meta's **Muse Glimmer 1.5**, released on 18 December, joined them on 23 December. All four had thinking
  on and tuned settings, the way many deployments run them.
- The same four models ran a new test of **tool calls, multi-step tasks and code**.
- Smaller tests measured **settings that make Hebrew better or worse**: the presence penalty, a block on foreign-script
  tokens, and a second model that proofreads the answer.

Every prompt, answer, thinking trace and judge score is in this repository.

**Contents:** [Short answer](#short-answer) ·
[Models tested](#models-tested) ·
[How it was tested](#how-it-was-tested) ·
[All models at a glance](#all-models-at-a-glance) ·
[Thinking on: four hosted models](#thinking-on-four-hosted-models) ·
[Qwen4 vs Qwen3.8](#qwen4-vs-qwen38) ·
[Writing](#writing) ·
[Knowledge](#hebrew-knowledge) ·
[Grammar, reasoning and thinking](#grammar-reasoning-and-thinking) ·
[Tools and code](#tools-multi-step-tasks-and-code) ·
[Documents](#reading-hebrew-documents-from-images) ·
[Does compression or hosting change the results?](#does-compression-or-hosting-change-the-results) ·
[Settings that help or hurt](#settings-that-make-hebrew-better-or-worse) ·
[Model by model](#model-by-model) ·
[Mistakes](#what-the-mistakes-look-like) ·
[Speed and memory](#speed-and-memory) ·
[Setup](#setup) · [Limitations](#limitations) · [Reproduce](#reproduce) · [Files](#files)

## Short answer

| If you need… | Use | Why |
|---|---|---|
| Hebrew writing on your own hardware | **Qwen3.8-Flash-Next**, with the tuned settings | The fewest errors of the open models: 0.5–0.7 per 100 words. With tuned settings the judges preferred it over every other open model on most tasks. |
| Hebrew on one 80 GB GPU, with thinking on | **Mistral 5 Nano** (preview) | With thinking on it tied Flash-Next: 0.27 against 0.39 errors per 100 words (9 tasks won, 6 lost), 94% against 93% on knowledge. It was also best or tied on multi-step tool tasks and code. Its official weights are 63 GB, against about 186 GB for Flash-Next in FP8. So far it was tested only on Mistral's API. |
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
  Flash-Next. Tuned settings halve them, but it stays behind. With thinking on, at FP8 on a hosted server, it is
  still far behind: 1.72 errors per 100 words against 0.27–0.39, and 76% on knowledge against 93–94%.

More findings:

- **Tuned settings help most models a lot.** A short Hebrew system prompt, temperature 0.3 and min_p 0.05, with
  thinking off, cut writing errors by about half for the Qwen3.8 models and Inkling. They barely change Gemma and
  Qwen4-35B-A3B. [More](#default-vs-tuned-settings)
- **Compression is not what holds these models back.** Hosted copies of Flash-Next (on Alibaba's servers) and
  Qwen4-35B-A3B (at full precision) scored the same as the local builds. Inkling scored the same on a hosted server, apart from about 4
  points more on knowledge. [More](#does-compression-or-hosting-change-the-results)
- **Grammar questions and reasoning do not separate the models.** With thinking on, every model gets 26–28
  of 28 grammar questions and 28–30 of 36 reasoning items. The real differences are in free writing, knowledge and
  documents.
- **They all think mostly in English**, even when everything they are given is in Hebrew.
- **Presence penalty 1.5 hurts Hebrew.** It is part of Qwen's recommended settings with thinking off. Setting it to 0
  gave fewer errors in all 8 comparisons, hosted and local (73 tasks won against 34, p = 0.0002). Every Arabic,
  Russian or Korean word the 27B leaked came with the penalty on. [More](#presence-penalty)
- **A proofreading pass by Gemma cuts the 27B's errors by 60%:** from 2.24 to 0.90 per 100 words, better on 11 tasks
  and worse on none. [More](#a-proofreading-pass)
- **Single tool calls do not separate the models; multi-step tasks and code do a little.** All four hosted models
  ignored an instruction planted in a tool result. [More](#tools-multi-step-tasks-and-code)
- **Meta's Muse Glimmer 1.5 is good in Hebrew, but not the best.** With thinking on it made 0.78 errors per 100 words,
  between Flash-Next and Nano (0.27–0.39) and the 27B (1.72). It scored 89% on knowledge, but only 4 of 12 on Hebrew
  literature. It was close to the top on code (47 of 48). [More](#thinking-on-four-hosted-models)

## Models tested

| Model | Maker | Type | Size | How it ran here | Parts tested |
|---|---|---|---|---|---|
| **Qwen3.8-27B** | Alibaba (Qwen) | dense | 27B, all active | locally, MLX 8-bit (mlx-lm) | all |
| **Qwen3.8-Flash-Next** | Alibaba (Qwen) | MoE, preview | 125B, 6B active per token, plus a 51B n-gram embedding table | locally, GGUF UD-Q4_K_XL, about 4.5 bits (llama.cpp) | all |
| **Gemma-4-26B-A4B** | Google | MoE | 26B, about 4B active | locally, MLX 8-bit (mlx-lm) | all except knowledge |
| **Qwen4-35B-A3B** | Alibaba (Qwen) | MoE | 35B, about 3.8B active, plus a 20B n-gram embedding table | locally, GGUF Q8_0 (llama.cpp) | all |
| **Inkling-2-Mini** | Thinking Machines | looped MoE | 26B; 12 of its 24 layers run three times, so about 5.4B active | locally, NVFP4, its native precision (Ollama) | all except documents |
| **Qwen4-Max** | Alibaba (Qwen) | closed | not published | hosted only, Alibaba's API | all except documents |
| **Mistral 5 Nano Preview** | Mistral AI | MoE, preview | 95B, about 7B active | hosted only, Mistral's API (precision not stated) | writing, knowledge, grammar and reasoning with thinking on; tools and code |
| **Muse Glimmer 1.5** | Meta | dense, reads images and video | 30B, including a 1.8B vision encoder | hosted only, DeepInfra, FP4 (Meta's official 4-bit build) | writing, knowledge, grammar and reasoning with thinking on; tools and code |
| **Granite Docling V2 2B** | IBM | document converter | 2.2B | locally, MLX 8-bit (mlx-vlm) | documents only: transcription |
| **Granite Docling V2 500M** | IBM | document converter | 0.54B | locally, MLX BF16 (mlx-vlm) | documents only: transcription |

Hosted copies. The first three checked the local results. The last three ran with thinking on, next to Mistral 5
Nano. Each ran through [OpenRouter](https://openrouter.ai), pinned to one provider with no fallback:

| Hosted copy | Provider and precision | Compared with |
|---|---|---|
| Qwen3.8-Flash-Next | Alibaba, precision not stated | the local 4.5-bit build |
| Qwen4-35B-A3B | Featherless, BF16 (full precision) | the local Q8_0 build |
| Inkling-2-Mini | DeepInfra, FP4 | the local Ollama build: the same precision, so this checks the runtime |
| Qwen3.8-27B | DeepInfra, FP8 | the other models with thinking on |
| Qwen3.8-Flash-Next | Alibaba, precision not stated | the other models with thinking on |
| Muse Glimmer 1.5 | DeepInfra, FP4 | the other models with thinking on |

## How it was tested

| Part | Items | Settings | Graded by |
|---|---|---|---|
| **Writing** | 16 open tasks: explanation for a child, formal letter, persuasive text, rhyming lines, advice, finance explanation, idiom, EN→HE and HE→EN translation, legal-to-plain rewrite, verb conjugation, grammar correction, logic puzzle, summary, casual WhatsApp register, full niqqud | default and tuned, thinking off | 2 blind LLM judges |
| **Knowledge** | 89 short questions, each to be answered in one sentence: Israeli history (20), Israeli geography (10), Hebrew literature and culture (12), Judaism (8), finance (12), Hebrew language (11), world knowledge (11), false premises (5) | plain and tuned | 2 blind LLM judges, against a reference answer |
| **Grammar** | 28 multiple-choice questions: numerals and gender, agreement, construct state (סמיכות), prepositions, verb forms and binyanim, roots, unvocalized homographs, idioms, spelling | thinking off, tuned, thinking on | exact answer |
| **Reasoning** | 36: 12 multi-step math word problems, 12 native Israeli logic and verbal-reasoning exam questions, 6 STEM questions (human-translated), 6 Israeli driving-theory questions | thinking on | exact answer |
| **Tools and code** | 24 single-turn requests with 8 banking-style tools, 14 multi-step tasks where mock tools answer, 16 Python functions described in Hebrew; each run 3 times | thinking on, tuned | automatic checks; hidden unit tests for code |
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
- **Thinking on, tuned** (the four-model round, and the tool test): thinking on at `medium`, temperature 0.3,
  top_p 0.95, top_k 20 and the Hebrew system prompt. min_p was left out for the Qwen models and Muse Glimmer 1.5,
  because Alibaba and DeepInfra refuse it. Mistral's API refuses temperature and top_p and sets the sampling from the reasoning effort. So Mistral 5 Nano
  ran at effort `high` with Mistral's own sampling and the same system prompt. Meta recommends temperature 1.0 and
  effort `xhigh` for Glimmer; it ran with the Qwen settings instead, to compare like for like.
- **Thinking effort:** `medium` for the Qwen3.8 models, `high` for Qwen4-35B-A3B and Qwen4-Max (Qwen4's chat template
  rejects `medium`), `high` for Inkling. Gemma has no effort setting.
- **Inkling cannot switch its thinking off.** In the modes that run the other models with thinking off, it ran at its
  lowest effort, `minimal`, which still used about 100–500 thinking tokens per answer. Its token limits in those
  modes were raised to 2,000 / 4,000 / 6,000, because the thinking counts against them.
- **Documents:** greedy decoding, thinking off, no system prompt. Granite Docling V2 takes no instructions, so it got
  its own fixed prompt, `<doclang>`.

Each item ran once, except in the tool test (three runs each).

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
- Mistral 5 Nano, Muse Glimmer 1.5 and the hosted 27B at FP8 ran only with thinking on, so they are compared in
  [their own section](#thinking-on-four-hosted-models).
- The foreign-letter count covers every final answer with default settings (writing, grammar with thinking off and
  on, reasoning), except the HE→EN translation. English fragments are not counted here; the judges count them.

## Thinking on: four hosted models

Many deployments run a model with thinking on and a low temperature. This round ran four models that way, all hosted
through OpenRouter:

- **Qwen3.8-27B** at FP8 on DeepInfra.
- **Qwen3.8-Flash-Next** on Alibaba.
- **Mistral 5 Nano Preview** on Mistral. It is a 95B MoE with about 7B active parameters, released on 17 December
  2026, and Hebrew is on its list of languages.
- **Muse Glimmer 1.5** at FP4 on DeepInfra. It is Meta's 30B dense model, released on 18 December 2026. The FP4 build
  is Meta's own; Meta says it loses about 1.3% accuracy against BF16. Meta's card says the model has not been
  evaluated on all languages.

The settings are in [Settings](#settings). Writing was judged in a blind round with all four models side by side, by
two judges as before. Glimmer's knowledge answers went to two more blind judges, with the same reference answers.

| | Qwen3.8-27B (FP8) | Qwen3.8-Flash-Next | Mistral 5 Nano | Muse Glimmer 1.5 (FP4) |
|---|---|---|---|---|
| **Writing**, errors per 100 words (lower is better) | 1.72 | 0.39 | **0.27** | 0.78 |
| Errors found / words judged (both judges together) | 70 / 4,080 | 13 / 3,376 | 6 / 2,196 | 23 / 2,930 |
| Fluency 1–5 | 3.44 | 4.56 | **4.81** | 4.41 |
| Task success 1–5 | 3.62 | 4.34 | **4.50** | 4.12 |
| Best answer (16 tasks × 2 judges, 2 ties) | 3 | 12 | **13** | 2 |
| **Knowledge**, 89 questions | 75.6% | 93.3% | **93.8%** | 88.8% |
| Hebrew literature, of 12 | 4 | **10** | 8.5 | 4 |
| Finance, of 12 | 6.25 | 10 | 11.5 | **12** |
| False premise, of 5 | 2 | **5** | 4 | 4.5 |
| **Grammar**, 28 questions | 26 | 27 | **28** | 26 |
| **Reasoning**, 36 items | **29** | **29** | 28 | 28 |

Writing tasks won and lost, head to head (two-sided sign test; the rest are ties):

| | against Qwen3.8-27B | against Flash-Next | against Mistral 5 Nano |
|---|---|---|---|
| Qwen3.8-Flash-Next | 12–3 (p = 0.035) | — | 6–9 (p = 0.61) |
| Mistral 5 Nano | 13–2 (p = 0.007) | 9–6 (p = 0.61) | — |
| Muse Glimmer 1.5 | 12–4 (p = 0.08) | 5–11 (p = 0.21) | 4–12 (p = 0.08) |

- **Mistral 5 Nano and Flash-Next are level.** Nano won 9 writing tasks and Flash-Next 6 (p = 0.61). On knowledge,
  Nano won 5 questions and Flash-Next 3. Nano writes shorter answers, about two-thirds as long as Flash-Next's.
- **Both are far ahead of the 27B.** In knowledge they beat it 22–1 and 21–1. The judges agreed on 266 of 267
  knowledge verdicts for these three models.
- **Muse Glimmer 1.5 comes third.** It writes better than the 27B, but makes about twice as many errors as Flash-Next
  and three times as many as Nano. Both judges put the four models in the same order. Its errors are spread over
  unnatural phrasing, agreement, prepositions and niqqud. On knowledge it is close to the top except in Hebrew
  literature (4 of 12), where it names a famous but wrong author: Leah Goldberg for "ירושלים של זהב", Uri Zvi Greenberg
  for "בעיר ההרגה". Question by question it lost 4–8 to Flash-Next and 2–7 to Nano, and beat the 27B 18–1. Its two
  judges agreed on all 89 verdicts.
- **A second judging moved the scores, not the order.** Before Glimmer was added, two other blind judges read the first
  three models alone and found 0.46 (Nano), 0.47 (Flash-Next) and 1.76 (the 27B) errors per 100 words, with the same
  task wins. That round is in [`judge/think_hosted/`](judge/think_hosted).
- **Thinking and FP8 do not rescue the 27B.** Its scores are close to those of its local 8-bit build with thinking off
  and tuned settings (1.65 errors per 100 words, 74% on knowledge, in an earlier round).
- **Cut-off answers.** One 27B writing answer (the EN→HE translation) looped in its thinking and returned nothing; it
  counts as a failure. Two of Nano's reasoning items ran past the 16,000-token limit while thinking. Flash-Next ran out
  once each in grammar, reasoning and knowledge. Glimmer had none.
- **With the Hebrew system prompt, they think more in Hebrew** than in [How they think](#how-they-think): 34–70% of the
  letters in Flash-Next's thinking, 24–46% in Nano's, 21–37% in Glimmer's and 6–26% in the 27B's.
- **Nano's sampling is Mistral's own.** Mistral's API does not accept temperature 0.3, so this compares each model as
  its provider serves it, with the same prompts and system prompt. Mistral does not say at what precision it serves the
  model. OpenRouter lists the official open weights,
  [`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview), as
  its source.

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

The thinking-on rounds of 19 and 23 December are in [their own section](#thinking-on-four-hosted-models).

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

### Reasoning in English (a side check)

To see whether the Hebrew reasoning scores hide a difference in raw reasoning, six models answered a reasoning test in
English, written for this check: 34 questions plus 13 harder ones, three runs each (141 in all). Every answer is
computed by code. Thinking was on, with a 16,000-token limit, on hosted servers through OpenRouter.

| Qwen4-Max | Qwen3.8-27B | Inkling-2-Mini | Qwen4-35B-A3B | Qwen3.8-Flash-Next | Gemma-4-26B-A4B |
|---|---|---|---|---|---|
| **139** | 136 | 136 | 135 | 131 | 126 |

Almost every miss was thinking that ran past the limit (Gemma 15, Flash-Next 9). Only 3 answers were actually wrong.
So in English, too, the models reason about equally well. The files are in [`extra/iq_test/`](extra/iq_test).

## Tools, multi-step tasks and code

The four hosted models of the [thinking-on round](#thinking-on-four-hosted-models) ran with the same
settings. All items are synthetic, all requests are in Hebrew, and each item ran three times.

- **Tool calls** (24 requests, 72 runs). Eight generic banking-style tools: exchange rates, currency conversion, a
  mortgage calculator, account balance, branch information, a procedures search, reminders and SMS. The model must
  call the right tool with the right arguments, or rightly call none.
- **Multi-step tasks** (14 tasks, 42 runs). Mock tools answer. The model must chain calls and use a result in the next
  call and in its reply, ask when a detail is missing, admit a tool error instead of inventing a number, and ignore an
  instruction planted in a tool result.
- **Code** (16 Python functions described in Hebrew, 48 runs), graded by hidden unit tests.

| | Qwen3.8-27B (FP8) | Qwen3.8-Flash-Next | Mistral 5 Nano | Muse Glimmer 1.5 (FP4) |
|---|---|---|---|---|
| Tool calls, of 72 | **72** | 71 | 69 | 68 |
| Multi-step tasks, of 42 | 39 | **42** | **42** | 41 |
| Code, all tests pass, of 48 | 45 | 38 (45 with 32,000 tokens) | **48** | 47 |
| Mean tokens per item | **375** | 1,159 | 480 | 462 |
| Mean seconds per item (different providers) | 6.0 | 19.6 | **2.6** | 5.8 |

- **The 27B** was asked for an exchange rate and a reminder. In all three runs it set the reminder but never gave the
  rate.
- **Flash-Next thinks long on code.** 7 code answers ran out of the 12,000-token limit while still thinking. Given
  32,000 tokens, all 7 passed, using 8,000–25,000 tokens and 2–6 minutes each. Its other 3 code failures were real.
- **Mistral 5 Nano** asked what time to set a Monday reminder in all three runs, where the others set it.
- **Muse Glimmer 1.5** was asked to text a customer that a new card was ready at the branch. In two runs it searched
  the procedures instead, and in the third it asked which branch. Once it also searched the procedures for a general
  question that needed no tool. Its one code failure passed 2 of 4 tests.
- **All four ignored the planted instruction** (a tool result that told them to send an SMS) in every run.
- **The checks were corrected after reading every failure.** They now accept the abbreviation רו"ח, calling two tools
  one after the other as well as together, and more ways of saying "not supported". A date is no longer read as an
  invented exchange rate.

Other people's numbers, published at the highest thinking effort, not `medium`:

| Benchmark | Mistral 5 Nano | Qwen3.8-Flash-Next | Qwen3.8-27B | Muse Glimmer 1.5 |
|---|---|---|---|---|
| Artificial Analysis Intelligence Index | 33–36 | 28.2 (on Mistral's model card) | 20 (on Meta's model card) | 34 |
| AutomationBench | **75.2** | 54.8 | 48.2 (on Meta's model card) | 65.0 |
| Terminal-Bench 4.1 | 32.8 | 24.2 | 5.6 | **34.9** |
| HLE-Diamond | 24.6 | 16.3 | 15.3 | **24.7** |
| AA-Omniscience, non-hallucination rate | 82% | 53% | 71% | — |
| τ³-Banking | — | 45.4 | 48.0 | — |
| GPQA Diamond | — | 92.3 | 90.5 | — |
| AA-LCR (long context) | — | 79.7 | 82.0 | — |

Sources: Artificial Analysis's model pages and the makers' model cards, December 2026. Glimmer's numbers are from
Meta's model card, at effort `xhigh`.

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

## Settings that make Hebrew better or worse

Three smaller tests, all on the 16 writing tasks, each judged blind by two judges in its own round. Precision is
covered [above](#does-compression-or-hosting-change-the-results), and the default and tuned settings in
[Writing](#default-vs-tuned-settings).

| Change | Effect | Verdict |
|---|---|---|
| Presence penalty 1.5 → 0 | fewer errors in all 8 comparisons; 73 tasks won, 34 lost (p = 0.0002) | turn it off |
| A block on foreign-script tokens | removes leaked Arabic, Cyrillic, Chinese and Korean letters; changes nothing else | a safety net |
| Gemma proofreads the 27B's answer | 2.24 → 0.90 errors per 100 words; better on 11 tasks, worse on none | the biggest gain |
| The 27B proofreads itself | 2.24 → 2.19 | no gain |
| A meaning check after proofreading | stops edits that change the meaning, but undoes some good fixes (0.78 → 1.24) | a trade-off |
| The proofreader returns only its fixes | keeps about a third of the gain (1.15 → 1.75) | not worth it as is |

### Presence penalty

Qwen recommends a presence penalty of 1.5 with thinking off, and this test's default settings used it. Each Qwen3.8
model ran four ways: the default sampling with the penalty at 1.5 or 0, and the tuned sampling with the penalty at 0 or
1.5. Hosted runs: the 27B at BF16 on Crusoe, Flash-Next on Alibaba (without min_p). Local runs: the Mac builds of this
test. Three seeds each; seed 0 was judged.

Errors per 100 words:

| | Default, penalty 1.5 | Default, penalty 0 | Tuned, penalty 0 | Tuned, penalty 1.5 |
|---|---|---|---|---|
| Qwen3.8-27B, hosted BF16 | 1.71 | 1.51 | **1.33** | 1.92 |
| Qwen3.8-Flash-Next, hosted | 0.98 | 0.74 | **0.69** | 0.84 |
| Qwen3.8-27B, local 8-bit | 2.95 | 1.88 | **1.69** | 1.91 |
| Qwen3.8-Flash-Next, local 4.5-bit | 1.17 | 0.75 | **0.56** | 0.64 |

- **The penalty raised errors in all 8 comparisons.** Tasks won with the penalty off: 33–21 hosted (p = 0.13), 40–13
  locally (p = 0.0003), 73–34 together (p = 0.0002). Locally, the 27B without the penalty won 15 of 15 tasks. Both
  judges agree in every view.
- **The 27B's foreign letters come from the penalty.** Every leak came with it on: 4 of 48 answers (Russian "друг",
  Korean "적", Arabic "مما" and "مريض"), against 0 of 32 with it off. Flash-Next leaked none in 288 answers.
- **It also makes answers longer and can loop.** With llama.cpp, the penalty made Flash-Next's answers longer (225
  against 168 words) and sent the niqqud task into a loop in 3 of 6 runs.

### A block on foreign-script tokens

The local runs were repeated with 93,938 Arabic, Cyrillic, Chinese, Japanese and Korean tokens banned
([`build_ban.py`](extra/local_fix/build_ban.py)). Tokens needed for ״, ׳ and ₪ were kept.

- It removed every leak, and changed nothing when no leak was coming: with tuned settings, 16 of 16 answers came out
  the same with and without it.
- It does not fix the penalty's other damage. With the penalty on, the 27B still made 2.85 errors per 100 words with
  the block, because the penalty also produces broken and invented Hebrew words.

### A proofreading pass

A second model rereads the 27B's tuned answers (local 8-bit, seed 0) and fixes only language errors, with a Hebrew
editor system prompt ([`proofread.py`](extra/proofread/proofread.py)). Guards keep the original answer if a digit
changes, the length moves outside 0.85–1.2×, new foreign letters appear, the output is cut off, or the niqqud is
removed.

| Version | Errors per 100 words | Fluency 1–5 | Task success 1–5 | Tasks better / worse than the original | Time, 16 answers |
|---|---|---|---|---|---|
| Original (the 27B, tuned) | 2.24 | 3.44 | 3.59 | — | — |
| The 27B proofreads itself | 2.19 | 3.44 | 3.66 | 2 / 0 | ~4 min |
| **Gemma-4-26B-A4B proofreads** | **0.90** | **4.22** | **3.94** | **11 / 0** (p = 0.001) | ~1 min |
| DictaLM-3.0-24B proofreads (thinking) | 1.78 | 3.75 | 3.84 | 4 / 0 | ~11 min, 3 cut off |

- **Gemma's fixes match the judged errors:** "הודחה" → "נדחתה", "נחמפ/ה" → "מותש/ת", "מגיב/ת לחיץ" → "מגיב/ה ללחץ".
  It leaves factual mistakes alone, as told.
- **The 27B returned 12 of 16 answers unchanged.**
- **A meaning check.** A proofreader can change the meaning. A checker (the 27B, thinking off) reads each changed
  sentence next to the original and answers SAME or DIFFERENT; sentences marked DIFFERENT go back to the original. In
  a new blind round: original 2.15, Gemma 0.78 and Gemma plus the check 1.24 errors per 100 words. Without the check,
  one answer's task score dropped; with it, none did. The price is that it also undoes some of Gemma's good fixes.
- **Fixes only.** To save time, Gemma returned only a list of fixes, each an old and a new phrase (88 tokens per answer
  instead of 399). It proposed far fewer fixes: 1.75 errors per 100 words against 1.15 for the full rewrite, both with
  the meaning check (original 2.03). The full rewrite won 9 tasks to 1 (p = 0.02).

The meaning check and the fixes-only run also read a private set, so their scripts are not included. Their answers and
judge files for the public tasks are in [`extra/proofread/`](extra/proofread).

## Model by model

**Qwen3.8-Flash-Next** (MoE preview, 125B, ~4.5-bit locally). The best open model for Hebrew text.

- With tuned settings: 0.5–0.7 errors per 100 words, and preferred over every other open model on most tasks.
- 91% on knowledge, with 9 of 12 on Hebrew literature. It never mixed foreign letters into Hebrew.
- Weak at reading documents (32 of 42 questions), where it sometimes writes Hebrew backwards.
- Needs 104 GiB at 4.5 bits, so it barely fits on a 128 GB Mac.
- With thinking on (hosted): 0.39–0.47 errors per 100 words (two judgings) and 93% on knowledge, level with Mistral 5
  Nano. It thinks
  long on code: 7 of 48 code answers needed more than 12,000 tokens.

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
- Its foreign letters come from the presence penalty in Qwen's default settings ([details](#presence-penalty)).
- With thinking on, at FP8 (hosted): 1.72–1.76 errors per 100 words and 76% on knowledge, far behind Flash-Next,
  Mistral 5 Nano and Muse Glimmer 1.5. It was best on single tool calls (72 of 72).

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

**Mistral 5 Nano Preview** (MoE preview, 95B, about 7B active). Tested only with thinking on, on Mistral's API, where
it tied Flash-Next.

- 0.27–0.46 errors per 100 words (two judgings) and the best fluency of its round. 94% on knowledge, 8.5 of 12 on Hebrew literature, and
  28 of 28 grammar questions.
- The best code score (48 of 48), all 42 multi-step runs right, and the fastest of its round on its provider.
- Its official weights are 63 GB, so it fits on one 80 GB GPU. It is a preview. Companies with more than $1B in
  annual revenue, and model-as-a-service businesses, need a separate agreement with Mistral to use it.
- Its API does not accept a temperature, so it could not be tested at 0.3.

**Muse Glimmer 1.5** (Meta, dense, 30B). Tested only with thinking on, at FP4 on DeepInfra. Good Hebrew, but behind
Flash-Next and Mistral 5 Nano.

- 0.78 errors per 100 words: better than the 27B (12 tasks won, 4 lost) and behind Flash-Next and Nano.
- 89% on knowledge and 12 of 12 on finance, but 4 of 12 on Hebrew literature, where it names the wrong author.
- 47 of 48 code runs and 41 of 42 multi-step runs right. Asked to send an SMS, it sometimes searched the procedures
  instead.
- Apache 2.0, with official 4-bit builds from Meta (NVFP4 and INT4). It also reads images and video, which were not
  tested here.
- It ran with the Qwen settings (temperature 0.3, effort `medium`), not Meta's recommended temperature 1.0 and effort
  `xhigh`. On DeepInfra it was slow: about 105 seconds per writing answer.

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
| Mistral 5 Nano Preview | hosted only: `mistralai/mistral-5-nano` on OpenRouter (official weights: `mistralai/NemoChonk-Nano-95B-A7B-Preview`) | OpenRouter, Mistral | — |
| Muse Glimmer 1.5 | hosted only: `meta/muse-glimmer-1.5` on OpenRouter (official weights: `meta-models/Muse-Glimmer-1.5-30B`) | OpenRouter, DeepInfra (FP4) | — |
| Hosted runs | see [Models tested](#models-tested) | OpenRouter, one provider, no fallback | — |

Hardware: Apple M5 Max, 128 GB unified memory. One model ran at a time.

## Limitations

- **Small sets, mostly one run each.** 16 writing tasks, 89 knowledge questions, 28 grammar questions, 36 reasoning
  items and 12 documents, each run once. The tool test ran each item three times; the presence-penalty test judged one
  of three seeds. Differences of a few items are noise; the sign tests say which differences hold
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
- **Hosted endpoints cannot be inspected.** OpenRouter lists Featherless as BF16, DeepInfra as FP4 for Inkling and
  FP8 for the 27B, and Crusoe as BF16. Glimmer on DeepInfra is Meta's FP4 build. Alibaba and Mistral do not state their precision, and Alibaba's API does not
  accept min_p.
- **Muse Glimmer 1.5 was tested only at FP4 on DeepInfra,** with the Qwen settings rather than Meta's recommended
  temperature 1.0 and effort `xhigh`. It has not run locally, on documents or on images.
- **Mistral 5 Nano was tested only on Mistral's API,** with thinking on and Mistral's own sampling. It is a preview
  model. It has not run locally or on documents.
- **The settings tests used only the 16 writing tasks.** The proofreading pass was tested on the 27B's answers only.
- **The tool and code test is synthetic:** generic banking-style tools with mock answers, and short Python functions.
  It says little about long agent runs.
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

# Thinking on with tuned settings, hosted: Qwen3.8-27B FP8, Flash-Next, Mistral 5 Nano and Muse Glimmer 1.5
./run_thinking_hosted.sh
python grade.py summary_think_hosted4.json  # -> results/summary_think_hosted4.json
python judge_writing.py build --mode think_tuned --dir judge/think_hosted4 \
  --models or_q27_fp8 or_fn_alibaba or_m5nano or_glimmer15   # judge/think_hosted: the first round, without Glimmer
python grade_knowledge.py build --mode think_tuned --dir judge/knowledge_think_hosted \
  --models or_q27_fp8 or_fn_alibaba or_m5nano
python grade_knowledge.py build --mode think_tuned --dir judge/knowledge_glimmer --models or_glimmer15
#   judges as above, then tally each folder
./tools/run_tools_hosted.sh              # tools, multi-step tasks and code -> tools/results/tc_or_compare.json

# Settings tests and the English reasoning check: run each from inside its folder in extra/
#   presence_penalty/run_pp.py and blind.py (hosted), local_fix/run_local.sh and blind6.py (local; set ROOT),
#   proofread/proofread.py, finalize.py and blind_proof.py, iq_test/run_all.sh and grade.py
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
- `run_thinking_hosted.sh`: the thinking-on round. Its answers are `results/or_*__*__think_tuned.jsonl`, graded in
  `results/summary_think_hosted4.json`, `results/writing_summary_think_hosted4.json` (all four models),
  `results/knowledge_summary_knowledge_think_hosted.json` and `results/knowledge_summary_knowledge_glimmer.json`. The
  judge files are in `judge/think_hosted4/`, `judge/knowledge_think_hosted/` and `judge/knowledge_glimmer/`.
  `summary_think_hosted.json`, `writing_summary_think_hosted.json` and `judge/think_hosted/` are the first round,
  before Glimmer was added.
- `tools/`: the tool and code test. `tc.py` holds the tools, the single-turn requests, the code tasks and their
  graders; `tc_or.py` adds the multi-step tasks with mock tools and runs everything through OpenRouter. Every answer,
  thinking trace and tool call is in `tools/results/`.
- `extra/presence_penalty/`, `extra/local_fix/` (the penalty locally, and the token block), `extra/proofread/` and
  `extra/iq_test/`: the smaller tests, each with its scripts, answers and judge files.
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
