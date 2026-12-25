#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
python="${WORLDGPT_PYTHON:-$root/envs/wanfun/bin/python}"
cd -- "$root"
case "${1:-}" in
  single) shift; exec "$python" "$root/train/infer.py" "$@" ;;
  batch) shift; exec "$python" "$root/train/eval/eval.py" "$@" --stage sample ;;
  *) printf '%s\n' "Usage: sampling/run.sh {single|batch} [options]"; exit 2 ;;
esac
