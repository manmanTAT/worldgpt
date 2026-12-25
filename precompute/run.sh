#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
python="${WORLDGPT_PYTHON:-$root/envs/wanfun/bin/python}"
cd -- "$root"
exec "$python" "$root/train/reproduce.py" precompute "$@"
