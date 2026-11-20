#!/bin/bash
# usage: render_queue.sh GPU PAIR... ; renders each pair under a GPU lease, then encodes the four videos.
. /home/nvme03/gjl/world_pilot_20261101/scripts/env.sh;cd $P;G=$1;shift
for p in "$@";do
 D=$P/renders/$p;[ -f $D/render_timing.json ] && [ -f $D/B/B_white.mp4 ] && continue
 S=$(date +%s)
 python3 -B $OCC --root $OCCR run --gpu $G --owner world_pilot --min-free-mib 16000 --timeout 180 -- $BL -b $D/geometry/scene.blend --python scripts/pilot_render.py -- $D CUDA 96 16 > logs/render_$p.log 2>&1
 rc=$?;E=$(date +%s);echo "$p gpu$G rc=$rc render_sec=$((E-S))" >> logs/render_summary.txt
 for t in A B;do for k in color white;do $FF -y -loglevel error -framerate 16 -start_number 1 -i $D/$t/render_${t}_$k/%04d.png -c:v libx264 -g 1 -qp 18 -pix_fmt yuv420p $D/$t/${t}_$k.mp4;done;done
done
echo QUEUE_DONE gpu$G >> logs/render_summary.txt
