#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || { echo "Linux x86_64 is required." >&2; exit 1; }
RUNTIME_DIR="$(dirname -- "$ROOT")/runtime"
mkdir -p "$RUNTIME_DIR"
for directory in work assets data tools; do
  if [[ -d "$ROOT/$directory" && ! -L "$ROOT/$directory" ]]; then
    [[ ! -e "$RUNTIME_DIR/$directory" ]] || { echo "Runtime destination already exists: $RUNTIME_DIR/$directory" >&2; exit 1; }
    mv -- "$ROOT/$directory" "$RUNTIME_DIR/$directory"
  fi
  mkdir -p "$RUNTIME_DIR/$directory"
  [[ -e "$ROOT/$directory" || -L "$ROOT/$directory" ]] || ln -s "$RUNTIME_DIR/$directory" "$ROOT/$directory"
done
if [[ -n "${EGODEX_PYTHON:-}" ]]; then
  PYTHON_BIN="$EGODEX_PYTHON"
elif [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT/.venv/bin/python"
else
  if command -v conda >/dev/null 2>&1; then
    CONDA_BIN="${CONDA_EXE:-conda}"
  else
    CONDA_BIN="$ROOT/work/miniforge/bin/conda"
    if [[ ! -x "$CONDA_BIN" ]]; then
      curl -fL --retry 3 https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh -o work/miniforge-installer.sh
      bash work/miniforge-installer.sh -b -u -p "$ROOT/work/miniforge"
      rm -- work/miniforge-installer.sh
    fi
  fi
  ENV_PREFIX="$ROOT/work/conda_env"
  if [[ ! -f "$ROOT/work/environment.ready" || ! -x "$ENV_PREFIX/bin/python" ]]; then
    if [[ -x "$ENV_PREFIX/bin/python" ]]; then
      "$CONDA_BIN" env update -p "$ENV_PREFIX" -f environment.yml
    else
      "$CONDA_BIN" env create -p "$ENV_PREFIX" -f environment.yml
    fi
    touch "$ROOT/work/environment.ready"
  fi
  PYTHON_BIN="$ENV_PREFIX/bin/python"
  export CONDA_PREFIX="$ENV_PREFIX"
  export LD_LIBRARY_PATH="$ENV_PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
export PYTHONDONTWRITEBYTECODE=1
export PATH="$(dirname -- "$PYTHON_BIN"):$PATH"
export OPENBLAS_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export TMPDIR="$ROOT/work/tmp" XDG_CACHE_HOME="$ROOT/work/cache" MPLCONFIGDIR="$ROOT/work/cache/matplotlib"
mkdir -p "$TMPDIR" "$XDG_CACHE_HOME" "$MPLCONFIGDIR"
"$PYTHON_BIN" settings.py
BLENDER_EXECUTABLE="$("$PYTHON_BIN" -c 'from settings import load_config; print(load_config().blender)')"
if [[ ! -x "$BLENDER_EXECUTABLE" ]]; then
  BLENDER_DIR="$ROOT/tools/blender-5.2.0-linux-x64"
  if [[ ! -x "$BLENDER_DIR/blender" ]]; then
    curl -fL --retry 3 https://download.blender.org/release/Blender5.2/blender-5.2.0-linux-x64.tar.xz -o tools/blender.tar.xz
    tar -xf tools/blender.tar.xz -C tools
    rm -- tools/blender.tar.xz
  fi
  if [[ "$BLENDER_EXECUTABLE" != "$ROOT/tools/blender/blender" ]]; then
    echo "Configured Blender path does not exist: $BLENDER_EXECUTABLE" >&2
    exit 1
  fi
  [[ -e tools/blender || -L tools/blender ]] || ln -s blender-5.2.0-linux-x64 tools/blender
fi
exec "$PYTHON_BIN" -u pipeline.py "$@"
