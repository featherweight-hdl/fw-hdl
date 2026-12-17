#!/bin/bash
# 11.2: drive refine_axi.py --design pform through its NEED evals. Log /tmp/b11/pf_drive.log, flag /tmp/b11/pf.done
cd /packets/featherweight-hdl/fw-hdl-gpform; rm -f /tmp/b11/pf.done
for k in $(seq 1 12); do
  direnv exec . python3 -I explore/results/phase4/refine_axi.py --design pform > /tmp/b11/replay_pf.log 2>&1; rc=$?
  n=$(grep "^NEED" /tmp/b11/replay_pf.log)
  echo "$(date +%T) round $k rc=$rc $n" >> /tmp/b11/pf_drive.log
  [ $rc -ne 2 ] && break
  set -- $n; t=$2; shift 2
  eval bash explore/results/phase4/refine_axi_eval.sh $t "$@"
done
touch /tmp/b11/pf.done
