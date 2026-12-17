#!/bin/bash
# 12.2: loop from g11d (default order, then --speed-first), then g12x side variants. Log /tmp/b12/d22.log, flag /tmp/b12/d22.done
cd /packets/featherweight-hdl/fw-hdl-gpform; rm -f /tmp/b12/d22.done
G11D="bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:9a"
for mode in "" "--speed-first"; do
for k in $(seq 1 8); do
  direnv exec . python3 -I explore/results/phase4/refine_axi.py $mode $G11D > /tmp/b12/replay$mode.log 2>&1; rc=$?
  n=$(grep "^NEED" /tmp/b12/replay$mode.log)
  echo "$(date +%T) $mode round $k rc=$rc $n" >> /tmp/b12/d22.log
  [ $rc -ne 2 ] && break
  set -- $n; t=$2; shift 2
  eval bash explore/results/phase4/refine_axi_eval.sh $t "$@"
done; done
B="--fix 9a --fix 10c --fix 10s --fix 11a --bypass c"
for v in "g12p wr_sts.ent=0;rd_data.cmd=0;rd_data.axis=2;wr_eng.w=2" "g12g wr_sts.ent=0;rd_data.cmd=0;rd_data.r=0;wr_eng.axis=0"; do
  set -- $v
  [ -f /tmp/b10/r/$1.done ] || bash explore/results/phase4/refine_axi_eval.sh $1 $B --depth "$2"
  echo "$(date +%T) side $1 done" >> /tmp/b12/d22.log
done
touch /tmp/b12/d22.done
