#!/bin/bash
# 4.1a: run macN's tb for every FOLD x STAGES (defaults set by sed; mulN
# cut rule). Usage (repo root): direnv exec . bash explore/results/phase3/macNt_tb.sh [stages...]
d=examples/explore/rungs/designs/macNt
st=${*:-0 1 2 3 4 5}
for f in 1 2 4; do for s in $st; do
  t=$(mktemp -d)
  sed -e "s/parameter FOLD = 1/parameter FOLD = $f/" -e "s/parameter STAGES = 0/parameter STAGES = $s/" $d/macNt.v > $t/macNt.v
  iverilog -g2012 -DP_FOLD=$f -DP_STAGES=$s -o $t/sim $d/tb/tb.v $t/macNt.v $d/mulN_core.v && r=$(vvp -n $t/sim | grep -E "PASS|FAIL")
  echo "FOLD=$f STAGES=$s $r"; rm -rf $t
done; done
