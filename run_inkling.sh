#!/bin/zsh
# Added 2026-12-05: Inkling-2-Mini (Thinking Machines; 26B MoE, 5.4B active per token with looped layers, trained and
# shipped in NVFP4) on the whole test, the same weights two ways:
#   BACKEND=ollama      local Ollama (MLX runner); the local inkling-2-mini was pulled 2026-11-21 and has the same
#                       weights as today's tag 26b-a5b-nvfp4 (today's "latest" is a different 19 GB build)
#   BACKEND=openrouter  hosted on OpenRouter, pinned to DeepInfra, FP4
# Its thinking cannot be switched off (model card), so the thinking-off modes (nothink, tuned, plain) run at the
# lowest effort, "minimal", and think mode at its default, "high". think/nothink use its own sampling (temperature
# 1.0 only); tuned and plain are the same as for every other model. The token limits of the thinking-off modes are
# higher than for Qwen because the (short) thinking counts against them. Resumable.
set -e
PY=${PY:-python3}
if [[ ${BACKEND:-ollama} == ollama ]]; then
  A=(--backend ollama --host ${OLLAMA_URL:-http://127.0.0.1:11434} --model ${MODEL:-inkling-2-mini}
     --name ${NAME:-inkling-2-mini} --parallel ${PARALLEL:-4})
else
  A=(--backend openrouter --model thinkingmachines/inkling-2-mini --provider ${PROVIDER:-DeepInfra} --quant ${QUANT:-fp4}
     --name ${NAME:-inkling-2-mini-deepinfra} --parallel ${PARALLEL:-8})
fi
A+=(--sampling inkling --nothink-effort minimal --effort high)
${=PY} run.py $A --items items/knowledge.jsonl --mode plain --max-tokens 2000
${=PY} run.py $A --items items/knowledge.jsonl --mode tuned --max-tokens 2000
${=PY} run.py $A --items items/language.jsonl --mode nothink --max-tokens 4000
${=PY} run.py $A --items items/language.jsonl --mode tuned --max-tokens 4000
${=PY} run.py $A --items items/writing.jsonl --mode nothink --max-tokens 6000
${=PY} run.py $A --items items/writing.jsonl --mode tuned --max-tokens 6000
${=PY} run.py $A --items items/language.jsonl --mode think
${=PY} run.py $A --items items/reasoning.jsonl --mode think
echo "ALL DONE"
