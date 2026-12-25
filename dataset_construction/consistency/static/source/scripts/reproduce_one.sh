#!/usr/bin/env bash
# Fresh single-pair reproduction, independent of the external GPU lease tool.
# usage: bash scripts/reproduce_one.sh [SCENE_ID] [SEED]
set -euo pipefail
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd)
. "$SCRIPT_DIR/env.sh"
cd "$P"
export PILOT_ROOT="$P"
export PILOT_ASSETS="${PILOT_ASSETS:-$P/assets}"
SCENE=${1:-antique_shop}
[[ "$SCENE" =~ ^[a-z][a-z0-9_]*$ ]] || { echo 'Invalid scene ID' >&2; exit 2; }
[[ -f "codex_scenes/$SCENE.py" ]] || { echo 'Scene script is missing' >&2; exit 2; }
SEED=${2:-$(( $(printf '%s' "$SCENE" | cksum | cut -d' ' -f1) % 90000 + 1000 ))}
[[ "$SEED" =~ ^[0-9]+$ ]] || { echo 'Seed must be a nonnegative integer' >&2; exit 2; }
export PLAN_OFFSET=0
# Disable the wall-clock cutoff for this reproduction entry only. Bound attempts
# instead, so a slower machine does not stop at a different accepted candidate.
export PLAN_MAX_SECONDS=0 PLAN_MAX_ATTEMPTS=6000 PLAN_REQUIRE_COUNT=1
export PILOT_SKIP_PREVIEW=1 PYTHONHASHSEED=0
DEVICE=${REPRO_DEVICE:-CUDA}
[[ "$DEVICE" == CUDA || "$DEVICE" == CPU ]] || { echo 'REPRO_DEVICE must be CUDA or CPU' >&2; exit 2; }
for tool in "$BL" "$FF" "${FFPROBE_BIN:-ffprobe}" python3 flock; do
  command -v "$tool" >/dev/null || { echo "Missing executable: ${tool##*/}" >&2; exit 2; }
done
for dir in ph/models ph/hdri acg; do
  [[ -d "$PILOT_ASSETS/$dir" ]] || { echo "Missing external assets: $dir" >&2; exit 2; }
done
mkdir -p out scenes renders logs previews plancheck
exec 9>logs/reproduce_one.lock
flock -n 9 || { echo 'Another reproduction is running in this workspace' >&2; exit 2; }
PAIR="$P/renders/${SCENE}_t01"
if [[ -e "out/$SCENE.blend" || -e "$PAIR" ]]; then
  echo 'Use a fresh workspace: this entry will not reuse or overwrite existing output.' >&2
  exit 2
fi
{
  printf 'scene=%s\nseed=%s\ndevice=%s\n' "$SCENE" "$SEED" "$DEVICE"
  "$BL" --version
  "$FF" -version
  python3 --version
} >logs/reproduction_versions.txt

echo '[1/6] Build the scene (external assets required)'
"$BL" -b --factory-startup --python-exit-code 1 \
  --python "codex_scenes/$SCENE.py" -- x >"logs/repro_build_$SCENE.log" 2>&1
[[ -s "out/$SCENE.blend" ]]
echo '[2/6] Plan one A/B pair using a fixed seed'
"$BL" -b "out/$SCENE.blend" --python-exit-code 1 \
  --python scripts/pilot_plan.py -- "$SCENE" 1 "$SEED" "$P/renders" \
  >"logs/repro_plan_$SCENE.log" 2>&1
[[ -s "$PAIR/geometry/scene.blend" ]]
echo '[3/6] Check all 81 camera poses, saved geometry settings and K'
"$BL" -b "$PAIR/geometry/scene.blend" --python-exit-code 1 \
  --python scripts/pilot_verify_cam.py -- "$PAIR" >"logs/repro_camera_$SCENE.log" 2>&1
echo '[4/6] Render 81 frames for each of the four tracks (96/16 samples)'
"$BL" -b "$PAIR/geometry/scene.blend" --python-exit-code 1 \
  --python scripts/pilot_render.py -- "$PAIR" "$DEVICE" 96 16 \
  >"logs/repro_render_$SCENE.log" 2>&1

# Preserve the production convention: identical initial PNG bytes. The camera
# check above must pass BEFORE this copy; the copy is not a pose validation.
for kind in color white; do
  cp -- "$PAIR/A/render_A_$kind/0001.png" "$PAIR/B/render_B_$kind/0001.png"
done
echo '[5/6] Encode the four MP4s'
for tag in A B; do
  for kind in color white; do
    TRACK="$PAIR/$tag/${tag}_$kind"
    "$FF" -y -nostdin -v error -xerror -framerate 16 -start_number 1 \
      -i "$PAIR/$tag/render_${tag}_$kind/%04d.png" -frames:v 81 \
      -c:v libx264 -threads 2 -g 1 -qp 18 -pix_fmt yuv420p \
      -movflags +faststart "$TRACK.pending.mp4"
    mv -- "$TRACK.pending.mp4" "$TRACK.mp4"
  done
done
echo '[6/6] Fully decode all tracks and verify camera JSON/video contracts'
python3 -B scripts/verify_delivery.py "$PAIR" --require-pngs \
  --ffmpeg "$FF" --ffprobe "${FFPROBE_BIN:-ffprobe}" \
  >"logs/repro_delivery_$SCENE.json"
echo "SINGLE_PAIR_TECHNICAL_CHECKS_PASSED: renders/${SCENE}_t01"
echo 'This is not visual approval or proof of historical pixel-identical output.'
