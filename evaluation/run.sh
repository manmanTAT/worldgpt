#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
python="${WORLDGPT_PYTHON:-$root/envs/wanfun/bin/python}"
cd -- "$root"
case "${1:-}" in
  plan|metrics|compare|check) stage="$1"; shift ;;
  *) printf '%s\n' "Usage: evaluation/run.sh {plan|metrics|compare|check} [options]"; exit 2 ;;
esac
exec "$python" "$root/train/eval/eval.py" "$@" --stage "$stage"
