#!/bin/bash
# Build scene scripts and plan N pairs per scene. usage: build_plan.sh N scene...
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd);. "$SCRIPT_DIR/env.sh";cd "$P";N=$1;shift;mkdir -p out previews logs renders
one(){ s=$1;seed=$(( $(echo -n $s | cksum | cut -d' ' -f1) % 90000 + 1000 ));[ -f out/$s.blend ] || nice -n 10 timeout 1500 $BL -b --factory-startup --python codex_scenes/$s.py -- x > logs/build_$s.log 2>&1
 nice -n 5 timeout 2400 $BL -b out/$s.blend --python scripts/pilot_plan.py -- $s $N $seed $P/renders > logs/plan_$s.log 2>&1;echo "$(grep -hE 'PLAN_DONE|Traceback' logs/plan_$s.log | cut -c1-120)" >> logs/plan_summary.txt; }
for s in "$@";do one $s & while [ $(jobs -r | wc -l) -ge 5 ];do sleep 3;done;done;wait
