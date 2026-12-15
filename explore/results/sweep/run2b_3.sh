#!/bin/bash
# Step 2b.3: ground truth for the 144-config mulN (WIDTH=16): honest
# at-period F2 sweeps (k2=3, no F3, no prior skipping) at the 5 phase-1b
# periods per node. sky130hd first, then asap7. Sequential, resumable
# (rerun = resume; finished DB rows are cached). Outputs mulN2b_<pdk>_at<P>.json.
cd /packets/featherweight-hdl/fw-hdl-gpform
R=explore/results/sweep
ST=$R/run2b_3.status
for job in \
  "sky130hd 1600 2500 4000 6300 10000" \
  "asap7 200 315 500 800 1250"; do
  set -- $job; pdk=$1; shift 1
  for p in "$@"; do
    out=$R/mulN2b_${pdk}_at${p}
    [ -f $out.json ] && continue
    echo "start $pdk $p $(date -u +%H:%M)" >> $ST
    python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
      --design mulN --fix WIDTH=16 --pdk $pdk --period $p --at-period --no-f3 --k2 3 \
      --timeout-s 600 --budget-h 0 --json $out.json -v > $out.log 2>&1
    echo "mulN $pdk $p exit $? $(date -u +%H:%M)" >> $ST
  done
done
echo X > /tmp/sw2b_3.done
