#!/bin/bash
# 12.4: loop from gr6c7c31 with the src:glib12 move (default order, then --speed-first). Log /tmp/b12/d24.log, flag /tmp/b12/d24.done
cd /packets/featherweight-hdl/fw-hdl-gpform; rm -f /tmp/b12/d24.done
O="bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:9a norate:wr_sts rate:all"
for mode in "" "--speed-first"; do
for k in $(seq 1 8); do
  direnv exec . python3 -I explore/results/phase4/refine_axi.py $mode $O > /tmp/b12/r24$mode.log 2>&1; rc=$?
  n=$(grep "^NEED" /tmp/b12/r24$mode.log)
  echo "$(date +%T) $mode round $k rc=$rc $n" >> /tmp/b12/d24.log
  [ $rc -ne 2 ] && break
  set -- $n; t=$2; shift 2
  eval bash explore/results/phase4/refine_axi_eval.sh $t "$@"
done; done
touch /tmp/b12/d24.done
