#!/bin/bash
# 4.2: macNcs (carry-save accumulator) F2 at the most aggressive phase-3 macN period per node.
cd /packets/featherweight-hdl/fw-hdl-gpform
R=explore/results/sweep; ST=$R/run4_2.status
for job in "sky130hd 4000" "asap7 500"; do
  set -- $job; pdk=$1; p=$2; out=$R/macNcs4_${pdk}_at${p}
  [ -f $out.json ] && continue
  echo "start $pdk $p $(date -u +%H:%M)" >> $ST
  python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
    --design macNcs --pdk $pdk --period $p --at-period --no-f3 --k2 1 \
    --timeout-s 900 --budget-h 0 --json $out.json -v > $out.log 2>&1
  echo "$pdk $p exit $? $(date -u +%H:%M)" >> $ST
done
