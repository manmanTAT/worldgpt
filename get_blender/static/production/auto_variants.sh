#!/bin/bash
# Keeps variants in step with the routes: every 10 minutes, once no planning is running, builds rounds 1..R for all routes. After logs/all_scenes_pushed exists, adds a round while the total is under the target.
P=/home/nvme03/gjl/world_pilot_20261101;cd $P;TARGET=10500;MAXR=12;F=logs/variant_rounds.txt;[ -f $F ] || echo 5 > $F
while [ ! -f logs/auto_variants.stop ];do
 if [ "$(pgrep -f '[s]cripts/build_plan' | wc -l)" = 0 ];then
  R=$(cat $F);bash scripts/make_all_variants.sh 1 $R;n=$(ls renders | wc -l);echo "$(date +%m-%d_%H:%M) rounds=$R all_pairs=$n"
  if [ -f logs/all_scenes_pushed ] && [ $n -lt $TARGET ] && [ $R -lt $MAXR ];then echo $((R+1)) > $F;continue;fi
 fi
 sleep 600
done
