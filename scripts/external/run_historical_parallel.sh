#!/usr/bin/env bash
set -euo pipefail

CONFIG="${1:-scripts/external/sample_majors_historical_ultrafast.yaml}"
LOG_DIR="${2:-logs/ir_parallel}"
if [[ $# -ge 2 ]]; then
  shift 2
elif [[ $# -ge 1 ]]; then
  shift 1
fi

mkdir -p "$LOG_DIR"

COMPANIES=("$@")
if [[ ${#COMPANIES[@]} -eq 0 ]]; then
  COMPANIES=(petrobras totalenergies bp)
fi

echo "Config: $CONFIG"
echo "Log dir: $LOG_DIR"
echo "Companies: ${COMPANIES[*]}"

pids=()
for company in "${COMPANIES[@]}"; do
  log_file="$LOG_DIR/${company}.log"
  echo "[start] $company -> $log_file"
  python scripts/external/ir_multisite_downloader.py full-run \
    --config "$CONFIG" \
    --company "$company" \
    >"$log_file" 2>&1 &
  pids+=("$!")
done

status=0
for i in "${!pids[@]}"; do
  pid="${pids[$i]}"
  company="${COMPANIES[$i]}"
  if wait "$pid"; then
    echo "[ok] $company"
  else
    echo "[failed] $company"
    status=1
  fi
done

exit "$status"
