#!/bin/zsh
# Thinking on with tuned settings, hosted through OpenRouter (one provider, no fallback), as many deployments run:
#   Qwen3.8-27B at FP8 on DeepInfra and Flash-Next on Alibaba: thinking medium, temperature 0.3, top_p 0.95, top_k 20,
#   the Hebrew system prompt; min_p left out for both (Alibaba refuses it).
#   Mistral 5 Nano Preview on Mistral: its API fixes sampling by reasoning effort and refuses temperature and top_p,
#   so no sampling is sent (--model-sampling): reasoning effort high and the same system prompt.
#   Muse Glimmer 1.5 on DeepInfra at FP4 (Meta's official 4-bit build): the same settings as the Qwen models;
#   DeepInfra refuses min_p, so it is left out.
# Resumable. Key: OPENROUTER_API_KEY or ~/.config/openrouter/key.
set -e
PY=${PY:-python3}
side() {  # name model provider quant extra...
  local n=$1 m=$2 p=$3 q=$4; shift 4
  A=(--backend openrouter --name $n --model $m --provider $p --parallel 8 --mode think_tuned --system-file system_he.txt $@)
  [[ -n $q ]] && A+=(--quant $q)
  ${=PY} run.py $A --items items/writing.jsonl --max-tokens 16000
  ${=PY} run.py $A --items items/reasoning.jsonl --max-tokens 16000
  ${=PY} run.py $A --items items/language.jsonl --max-tokens 12000
  ${=PY} run.py $A --items items/knowledge.jsonl --max-tokens 8000
}
side or_q27_fp8 qwen/qwen3.8-27b DeepInfra fp8 --drop-min-p &
side or_fn_alibaba qwen/qwen3.8-flash Alibaba "" --drop-min-p &
side or_m5nano mistralai/mistral-5-nano Mistral "" --model-sampling --effort high &
side or_glimmer15 meta/muse-glimmer-1.5 DeepInfra fp4 --drop-min-p &
wait
echo "ALL DONE"
