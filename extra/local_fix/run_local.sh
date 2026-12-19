#!/bin/bash
# Waits for the GPU, then: Flash-Next (llama-server, 3 seeds) -> unload -> 27B MLX 8-bit (seed 0, plus seed 1 for d15/d15b).
cd "$(dirname "$0")"
R=${ROOT:?set ROOT to the folder that holds models/ and .venv/}
echo "$(date +%T) waiting for the GPU"
while pgrep -f "[s]tage2" >/dev/null || pgrep -f "[l]lama-server" >/dev/null || pgrep -f "[m]lx_lm|[m]lx-vlm|[r]un_vision" >/dev/null; do sleep 30; done
echo "$(date +%T) GPU free, starting Flash-Next"
G=$R/models/gguf/Qwen3.8-Flash-Next-GGUF/UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00001-of-00004.gguf
llama-server -m $G --host 127.0.0.1 --port 8197 -np 8 -c 163840 -ngl 999 --jinja --reasoning-format deepseek > llama_server.log 2>&1 &
SRV=$!
until curl -sf http://127.0.0.1:8197/props 2>/dev/null | grep -q Flash-Next; do
  kill -0 $SRV 2>/dev/null || { echo "llama-server died"; tail -30 llama_server.log; exit 1; }
  sleep 5
done
echo "$(date +%T) server ready"
python3 local_run.py --backend server --name fn_local --ban ban_fn.json --seeds 0,1,2
kill $SRV; while kill -0 $SRV 2>/dev/null; do sleep 2; done; sleep 5
echo "$(date +%T) Flash-Next unloaded, starting 27B"
$R/.venv/bin/python local_run.py --backend mlx --model $R/models/mlx/Qwen3.8-27B-8bit --name q27_local --ban ban_27b.json --seeds 0
$R/.venv/bin/python local_run.py --backend mlx --model $R/models/mlx/Qwen3.8-27B-8bit --name q27_local --ban ban_27b.json --seeds 1 --conds d15,d15b
echo "$(date +%T) ALL DONE"
