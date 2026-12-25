#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
python="${WORLDGPT_PYTHON:-python3}"
cd -- "$root"
exec "$python" "$root/train/reproduce.py" precompute "$@"
