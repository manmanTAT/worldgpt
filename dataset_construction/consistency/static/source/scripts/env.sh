#!/usr/bin/env bash
# Deployment-neutral environment. Set tool paths before sourcing this file.
ENV_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
export P="${PILOT_ROOT:-$(cd -- "$ENV_DIR/.." && pwd)}"
export PILOT_ASSETS="${PILOT_ASSETS:-$(cd -- "$ENV_DIR/../.." && pwd)/assets}"
RUNTIME="$(cd -- "$ENV_DIR/../../../.." && pwd)/runtime"
if [ -x "$RUNTIME/blender-5.2.1-linux-x64/blender" ]; then
  : "${BLENDER_BIN:=$RUNTIME/blender-5.2.1-linux-x64/blender}"
  : "${BLENDER_LIB_DIR:=$RUNTIME/lib}"
fi
if [ -x "$RUNTIME/python_deps/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2" ]; then
  : "${FFMPEG_BIN:=$RUNTIME/python_deps/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2}"
fi
export BL="${BLENDER_BIN:-blender}"
export FF="${FFMPEG_BIN:-ffmpeg}"
export OCC="${OCC_SCRIPT:-}"
export OCCR="${OCC_ROOT:-$P}"
if [ -n "${BLENDER_LIB_DIR:-}" ]; then
  export LD_LIBRARY_PATH="$BLENDER_LIB_DIR${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
