#!/bin/bash
# 11.4: drive refine_axi.py (default order, then --speed-first) through NEED evals. Log /tmp/b11/d4/drive.log, flag drive.done
cd /packets/featherweight-hdl/fw-hdl-gpform; rm -f /tmp/b11/d4/drive.done
while [ ! -f /tmp/b10/r/g11e.done ]; do sleep 10; done
for mode in def sf; do
  o=""; [ $mode = sf ] && o="--speed-first"
  for k in $(seq 1 12); do
    direnv exec . python3 -I explore/results/phase4/refine_axi.py $o > /tmp/b11/d4/replay_$mode.log 2>&1; rc=$?
    n=$(grep "^NEED" /tmp/b11/d4/replay_$mode.log)
    echo "$(date +%T) $mode round $k rc=$rc $n" >> /tmp/b11/d4/drive.log
    [ $rc -ne 2 ] && break
    set -- $n; t=$2; shift 2
    eval bash explore/results/phase4/refine_axi_eval.sh $t "$@"
  done
done
touch /tmp/b11/d4/drive.done
