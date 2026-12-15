#!/bin/bash
# Item 1.8 sweeps: sequential, resumable (rerun skips cached work).
cd /packets/featherweight-hdl/fw-hdl-gpform
R=explore/results/sweep
# axireg is pin-limited (382 IO): util 8 % or IO placement fails (PPL-0024).
for job in "axireg sky130hd 1500 8" "axireg asap7 400 8"; do
  set -- $job
  python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
    --design $1 --pdk $2 --period $3 --util $4 --json $R/$1_$2_$3.json -v > $R/$1_$2_$3.log 2>&1
  echo "$job exit $?" >> $R/run18.status
done
echo X > /tmp/sw18.done
