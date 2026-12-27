#!/bin/zsh
# Tool calls, multi-step tasks with mock tools, and Python code: the four hosted models of run_thinking_hosted.sh,
# with the same settings, 3 runs per item. Run from tools/. Answers -> tools/results/tc_<name>.jsonl.
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
${=PY} tc_or.py run --name or_q27_fp8 --model qwen/qwen3.8-27b --provider DeepInfra --quant fp8 &
${=PY} tc_or.py run --name or_fn_alibaba --model qwen/qwen3.8-flash --provider Alibaba &
${=PY} tc_or.py run --name or_m5nano --model mistralai/mistral-5-nano --provider Mistral --model-sampling --effort high &
${=PY} tc_or.py run --name or_glimmer15 --model meta/muse-glimmer-1.5 --provider DeepInfra --quant fp4 --effort medium &
wait
${=PY} tc_or.py grade or_q27_fp8 or_fn_alibaba or_m5nano or_glimmer15  # -> tools/results/tc_or_compare.json
