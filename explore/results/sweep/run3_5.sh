#!/bin/bash
# Step 3.5: full-synthesis (F2) at-period sweeps of the phase-3 variants.
# macN (W32 folded MAC, 18 pts) at 3 periods per node, then mulNc (mulN W16
# with fixed vs model cuts, all 359 legal pts) at one period per node.
# k2=1: F2 is deterministic (2b.3 spreads were 0). Sequential, resumable.
cd /packets/featherweight-hdl/fw-hdl-gpform
R=explore/results/sweep
ST=$R/run3_5.status
for job in \
  "macN sky130hd 4000 6300 10000" \
  "macN asap7 500 800 1250" \
  "mulNc sky130hd 2500" \
  "mulNc asap7 315"; do
  set -- $job; d=$1; pdk=$2; shift 2
  for p in "$@"; do
    out=$R/${d}3_${pdk}_at${p}
    [ -f $out.json ] && continue
    echo "start $d $pdk $p $(date -u +%H:%M)" >> $ST
    python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
      --design $d --pdk $pdk --period $p --at-period --no-f3 --k2 1 \
      --timeout-s 900 --budget-h 0 --json $out.json -v > $out.log 2>&1
    echo "$d $pdk $p exit $? $(date -u +%H:%M)" >> $ST
  done
done
echo X > /tmp/sw3_5.done
