#!/bin/zsh
# Added 2026-12-04: Qwen4-35B-A3B against the two Qwen3.8 models. Resumable: items already answered are skipped.
#  1. Qwen4-35B-A3B (ggml-org/Qwen4-35B-A3B-GGUF, Q8_0, as re-uploaded 2026-12-04 12:37 UTC; its n-gram table is
#     IQ4_NL inside that file; mmproj Q8_0 for the documents) through llama-server. Needs a llama.cpp build with Qwen4
#     support (b12969 / v1.1.1 or newer; the runs here used b12977). Same prompts and settings as the Qwen3.8 runs,
#     except thinking mode uses reasoning_effort=high (Qwen4's default; its chat template rejects "medium").
#  2. The new Hebrew knowledge set (items/knowledge.jsonl) for Qwen3.8-27B (MLX) and Qwen3.8-Flash-Next (llama-server).
# Only one model is loaded at a time. Same env vars as run_27b.sh / run_flash_next.sh, plus QWEN4 / MMPROJ / LS.
set -e
PY=${PY:-python3}
LS=${LS:-llama-server}
Q4=${QWEN4:-models/Qwen4-35B-A3B-GGUF/Qwen4-35B-A3B-Q8_0-00001-of-00003.gguf}
MMPROJ=${MMPROJ:-models/Qwen4-35B-A3B-GGUF/mmproj-Qwen4-35B-A3B-Q8_0.gguf}
M=${MODEL:-models/Qwen3.8-27B-8bit}
G=${GGUF:-models/Qwen3.8-Flash-Next-GGUF/UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00001-of-00004.gguf}
PORT=${PORT:-8198}
mkdir -p logs

serve() {  # serve <log name> <name to wait for> <llama-server args...>
  local log=logs/$1 want=$2; shift 2
  $LS "$@" --host 127.0.0.1 --port $PORT -ngl 999 --jinja --reasoning-format deepseek > $log 2>&1 &
  SRV=$!
  until curl -sf http://127.0.0.1:$PORT/props 2>/dev/null | grep -q $want; do
    kill -0 $SRV 2>/dev/null || { echo "llama-server died"; tail -30 $log; exit 1; }
    sleep 5
  done
  echo "server ready: $want"
}
stop() { kill $SRV 2>/dev/null; wait $SRV 2>/dev/null || true; sleep 5; }
trap 'kill $SRV 2>/dev/null' EXIT

# 1. Qwen4-35B-A3B
serve llama_server_qwen4.log Qwen4 -m $Q4 --mmproj $MMPROJ --image-max-tokens 4096 -np 8 -c 147456
A=(--backend server --host http://127.0.0.1:$PORT --name qwen4-35b-a3b --parallel 8)
$PY run.py $A --items items/language.jsonl --mode nothink --max-tokens 3000
$PY run.py $A --items items/writing.jsonl --mode nothink --max-tokens 4000
$PY run.py $A --items items/language.jsonl --mode tuned --max-tokens 3000
$PY run.py $A --items items/writing.jsonl --mode tuned --max-tokens 4000
$PY run.py $A --items items/language.jsonl --mode think --effort high
$PY run.py $A --items items/reasoning.jsonl --mode think --effort high
$PY run.py $A --items items/knowledge.jsonl --mode tuned --max-tokens 400
$PY run.py $A --items items/knowledge.jsonl --mode plain --max-tokens 400
$PY vision/run_vision.py --backend server --host http://127.0.0.1:$PORT --name qwen4-35b-a3b
stop

# 2. Knowledge set for the Qwen3.8 models
serve llama_server_knowledge.log Flash-Next -m $G -np 8 -c 32768
A=(--backend server --host http://127.0.0.1:$PORT --name qwen38-flash-next --parallel 8 --items items/knowledge.jsonl)
$PY run.py $A --mode tuned --max-tokens 400
$PY run.py $A --mode plain --max-tokens 400
stop
A=(--backend mlx --model $M --name qwen38-27b --items items/knowledge.jsonl --batch 8)
$PY run.py $A --mode tuned --max-tokens 400
$PY run.py $A --mode plain --max-tokens 400
echo "QWEN4 + KNOWLEDGE DONE"
