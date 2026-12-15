#!/bin/bash
# Item 1b.3 period sweep, batch A (addN crcN mulN): sequential, resumable
# (rerun = resume from the DB cache). One at-period sweep per design/node/period.
cd /packets/featherweight-hdl/fw-hdl-gpform
R=explore/results/sweep
ST=$R/run1b3.status
for job in \
  "crcN sky130hd 1600 2000 2500 3200 4000 5000 6300" \
  "crcN asap7 125 160 200 315 500 630 800" \
  "addN sky130hd 4000 6300 10000 16000 25000" \
  "addN asap7 315 500 800 1250 2000" \
  "mulN sky130hd 1600 2500 4000 6300 10000" \
  "mulN asap7 200 315 500 800 1250"; do
  set -- $job; d=$1; pdk=$2; shift 2
  prior=$(ls $R/${d}_${pdk}_*.json | grep -v "_at")
  for p in "$@"; do
    out=$R/${d}_${pdk}_at${p}
    [ -f $out.json ] && continue
    python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
      --design $d --pdk $pdk --period $p --at-period --prior $prior --timeout-s 600 --budget-h 2 \
      --json $out.json -v > $out.log 2>&1
    echo "$d $pdk $p exit $? $(date -u +%H:%M)" >> $ST
  done
done
echo X > /tmp/sw1b3.done
