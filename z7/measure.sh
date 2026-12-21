#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for cfg in local vm both; do
  for size in 20 200; do
    d=results/${cfg}_${size}
    rm -rf "$d"
    python3 coordinator.py run --job job.json --chunk-size "$size" --workers "workers_$cfg.json" --state "$d" --result "$d/wynik.json" | grep '"finished"'
  done
done
