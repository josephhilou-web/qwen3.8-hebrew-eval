#!/bin/bash
# usage: ./run_all.sh <seeds> <prefix>   e.g. ./run_all.sh 0 smoke   or   ./run_all.sh 0,1,2 iq
cd "$(dirname "$0")"
while IFS='|' read -r m p q n r s; do
  args=(--model "$m" --provider "$p" --name "${2}_$n" --reasoning "$r" --samp "$s" --seeds "$1" --items "${3:-items.jsonl}")
  [ -n "$q" ] && args+=(--quant "$q")
  python3 run_iq.py "${args[@]}" > "logs_${2}_$n.txt" 2>&1 &
done < models.txt
wait
echo ALL DONE
