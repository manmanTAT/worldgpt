#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
python="${WORLDGPT_PYTHON:-python3}"
cd -- "$root"
case "${1:-}" in
  download)
    archives="$root/WorldGPT-Dataset"
    data="$root/eval_data"
    hf download manmanjiangTAT/WorldGPT-Dataset --repo-type dataset \
      --include "*/eval/part-*.tar" --local-dir "$archives"

    for subset in consistency/static consistency/dynamic text finger; do
      case "$subset" in
        text) destination="$data/sample_576/eval" ;;
        finger) destination="$data/finger/sample/eval" ;;
        *) destination="$data/$subset/eval" ;;
      esac
      mkdir -p "$destination"
      for shard in "$archives/$subset/eval"/part-*.tar; do
        tar -xf "$shard" -C "$destination"
      done
    done
    exit 0
    ;;
  all|plan|metrics|compare|check) stage="$1"; shift ;;
  *) printf '%s\n' "Usage: evaluation/run.sh {download|all|plan|metrics|compare|check} [options]"; exit 2 ;;
esac
exec "$python" "$root/train/eval/eval.py" "$@" --stage "$stage"
