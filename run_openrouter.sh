#!/bin/zsh
# The whole test on a hosted model through OpenRouter (run.py --backend openrouter), the same items, modes and token
# limits as run_flash_next.sh / run_qwen4.sh. Resumable. Key: OPENROUTER_API_KEY or ~/.config/openrouter/key.
#   MODEL=qwen/qwen3.8-flash PROVIDER=Alibaba NAME=qwen38-flash-next-alibaba EXTRA=--drop-min-p ./run_openrouter.sh
#   MODEL=qwen/qwen3.8-flash PROVIDER=Featherless QUANT=fp8 NAME=qwen38-flash-next-fp8 ./run_openrouter.sh
# EFFORT: reasoning effort in think mode (medium for Qwen3.8, high for Qwen4).
set -e
PY=${PY:-python3}
A=(--backend openrouter --model $MODEL --provider $PROVIDER --name $NAME --parallel ${PARALLEL:-8})
[[ -n $QUANT ]] && A+=(--quant $QUANT)
T=()
[[ -n $EXTRA ]] && T+=($EXTRA)  # applies to tuned mode only (the only mode with min_p)
E=${EFFORT:-medium}
${=PY} run.py $A --items items/knowledge.jsonl --mode plain --max-tokens 400
${=PY} run.py $A $T --items items/knowledge.jsonl --mode tuned --max-tokens 400
${=PY} run.py $A --items items/language.jsonl --mode nothink --max-tokens 3000
${=PY} run.py $A $T --items items/language.jsonl --mode tuned --max-tokens 3000
${=PY} run.py $A --items items/writing.jsonl --mode nothink --max-tokens 4000
${=PY} run.py $A $T --items items/writing.jsonl --mode tuned --max-tokens 4000
${=PY} run.py $A --items items/language.jsonl --mode think --effort $E
${=PY} run.py $A --items items/reasoning.jsonl --mode think --effort $E
echo "ALL DONE"
