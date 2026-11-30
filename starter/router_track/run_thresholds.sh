#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

for threshold in 10 25 50 100 500 1000 2000; do
    python3 run.py --threshold-ms "$threshold" \
        --output "router_results_x${threshold}.csv"
done
