#!/bin/bash
# Item 1.7 sweeps: sequential, resumable (rerun skips cached work).
cd /packets/featherweight-hdl/fw-hdl-gpform
R=explore/results/sweep
for job in "crcN asap7 400" "addN sky130hd 1500" "addN asap7 400" "mulN sky130hd 1500" "mulN asap7 400"; do
  set -- $job
  python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
    --design $1 --pdk $2 --period $3 --json $R/$1_$2_$3.json -v > $R/$1_$2_$3.log 2>&1
  echo "$job exit $?" >> $R/run17.status
done
echo X > /tmp/sw17.done
