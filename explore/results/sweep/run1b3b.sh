#!/bin/bash
# Item 1b.3 period sweep, batch B (axireg axififo): sequential, resumable.
# Run only after batch A (shared rundir). axireg needs --util 8 (382 pins).
# Also: axireg constrained pick ADDR0/DATA0/B2 (axireg__v782c2a39) swept alone
# with --fix so it gets F3 k=5 at every period (-> axireg_<pdk>_at<P>_B2.json).
cd /packets/featherweight-hdl/fw-hdl-gpform
R=explore/results/sweep
ST=$R/run1b3b.status
for job in \
  "axireg sky130hd 1000 1600 2500 4000" \
  "axireg asap7 100 115 130 150 175" \
  "axififo sky130hd 2500 4000 5000 6300 8000" \
  "axififo asap7 200 315 500 800"; do
  set -- $job; d=$1; pdk=$2; shift 2
  prior=$(ls $R/${d}_${pdk}_*.json | grep -v "_at")
  extra=""; [ $d = axireg ] && extra="--util 8"
  for p in "$@"; do
    out=$R/${d}_${pdk}_at${p}
    [ -f $out.json ] && { [ $d != axireg ] || [ -f ${out}_B2.json ]; } && continue
    python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
      --design $d --pdk $pdk --period $p --at-period --prior $prior --timeout-s 600 --budget-h 1 $extra \
      --json $out.json -v > $out.log 2>&1
    echo "$d $pdk $p exit $? $(date -u +%H:%M)" >> $ST
    if [ $d = axireg ]; then
      python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
        --design $d --pdk $pdk --period $p --at-period --timeout-s 600 --budget-h 1 $extra \
        --fix ADDR_REG_TYPE=0 DATA_REG_TYPE=0 B_REG_TYPE=2 --json ${out}_B2.json -v > ${out}_B2.log 2>&1
      echo "$d $pdk $p B2 exit $? $(date -u +%H:%M)" >> $ST
    fi
  done
done
echo X > /tmp/sw1b3b.done
