#!/bin/bash
# 1b.1 datapath probes. Run: direnv exec . explore/results/phase1b/probe/run_dp.sh
P=$(cd "$(dirname "$0")" && pwd); D=$P/../../../../examples/explore/rungs/designs; o=$(mktemp -d)
for W in 16 64; do echo -n "addN W=$W: "; iverilog -g2012 -DW=$W -o $o/s $P/dp_probe.v $D/addN/addN.v && vvp -n $o/s | grep MEAS; done
for S in 0 1 2 3; do echo -n "mulN STAGES=$S: "; iverilog -g2012 -DMUL -DW=12 -DSTAGES=$S -o $o/s $P/dp_probe.v $D/mulN/mulN.v && vvp -n $o/s | grep MEAS; done
for W in 1 8 32 64; do iverilog -g2012 -DCRC -DDW=$W -o $o/s $P/dp_probe.v $D/crcN/crcN.v && vvp -n $o/s | grep MEAS; done
rm -rf $o
