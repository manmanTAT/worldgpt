#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
base="${WORLDGPT_DIFFSYNTH:-$root/train/vendor/DiffSynth-Studio}/models"
checkpoint="$root/checkpoints/WorldGPT"

if ! command -v hf >/dev/null 2>&1 || ! command -v modelscope >/dev/null 2>&1; then
  printf '%s\n' 'Install the dependencies from requirements.txt in the WorldGPT environment first.' >&2
  exit 1
fi

hf download alibaba-pai/Wan2.2-Fun-A14B-Control --include "*_noise_model/*" \
  --local-dir "$base/PAI/Wan2.2-Fun-A14B-Control"

modelscope download --model DiffSynth-Studio/Wan-Series-Converted-Safetensors \
  --include models_t5_umt5-xxl-enc-bf16.safetensors Wan2.1_VAE.safetensors \
  --local_dir "$base/DiffSynth-Studio/Wan-Series-Converted-Safetensors"

hf download Wan-AI/Wan2.1-T2V-1.3B --include "google/umt5-xxl/*" \
  --local-dir "$base/Wan-AI/Wan2.1-T2V-1.3B"

hf download manmanjiangTAT/WorldGPT \
  high/step-010000.safetensors high/mode-010000.safetensors \
  low/step-010000.safetensors low/mode-010000.safetensors \
  --local-dir "$checkpoint"
