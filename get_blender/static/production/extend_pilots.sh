#!/bin/bash
# Extend the 3 hand-written pilot scenes from t01-04 to t05-30.
. /home/nvme03/gjl/world_pilot_20261101/scripts/env.sh;cd $P
for s in parlor workshop street;do seed=$(( $(echo -n ${s}_ext | cksum | cut -d' ' -f1) % 90000 + 1000 ));PLAN_OFFSET=4 nice -n 5 timeout 2400 $BL -b scenes/$s.blend --python scripts/pilot_plan.py -- $s 26 $seed $P/renders > logs/plan_${s}_ext.log 2>&1 &
done;wait;echo EXT_DONE >> logs/plan_summary.txt
