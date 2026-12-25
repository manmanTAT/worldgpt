#!/bin/bash
# Build appearance variants V_FROM..V_TO for every planned route outside heldout_scenes.txt. Rejected variants, by the builder or by QC, are not retried. usage: make_all_variants.sh V_FROM V_TO [SCENE_REGEX]
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd);. "$SCRIPT_DIR/env.sh";cd "$P";export P BL LD_LIBRARY_PATH;F=$1;T=$2;RX=${3:-.};H=$(paste -sd'|' heldout_scenes.txt);mkdir -p logs/rej
exec 9>logs/make_variants.lock;flock -n 9 || { echo already running;exit 0; }
for p in $(ls renders | grep -E '_t[0-9]+$' | grep -E "$RX" | grep -vE "^($H)_t");do for v in $(seq $F $T);do vv=$(printf %02d $v);[ -d renders/${p}_v$vv ] || [ -d renders_rejected/${p}_v$vv ] || [ -f logs/rej/${p}_v$vv ] || echo "$p $v";done;done | xargs -P 12 -L1 bash -c 'nice -n 10 $BL -b -t 4 $P/renders/$0/geometry/scene.blend --python $P/scripts/make_variant.py -- $P/renders/$0 $1 $P/renders 2>&1 | grep -E "VARIANT_|Traceback" | cut -c1-160 >> $P/logs/variants.log'
echo "built $(grep -c VARIANT_DONE logs/variants.log) rejected $(grep -c VARIANT_REJECT logs/variants.log) errors $(grep -c Traceback logs/variants.log)"
