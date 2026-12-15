#!/bin/bash
# 1b.1 AXI probes. Run: direnv exec . explore/results/phase1b/probe/run_axi.sh
P=$(cd "$(dirname "$0")" && pwd); D=$P/../../../../examples/explore/rungs/designs; o=$(mktemp -d)
for t in 0 1 2; do for b in 0 1 2; do a=$t; [ $t$b = 00 ] && a=1
  echo -n "axireg ADDR=$a DATA=$t B=$b: "
  iverilog -g2012 -DDUT=axireg "-DPARAMS=#(.ADDR_REG_TYPE($a),.DATA_REG_TYPE($t),.B_REG_TYPE($b))" -o $o/s $P/axi_probe.v $D/axireg/*.v && vvp -n $o/s | grep MEAS
done; done
for wd in 0 1; do for dp in 4 16; do echo -n "axififo DEPTH=$dp WRITE_DELAY=$wd: "
  iverilog -g2012 -DDUT=axififo "-DPARAMS=#(.DEPTH($dp),.WRITE_DELAY($wd))" -o $o/s $P/axi_probe.v $D/axififo/*.v && vvp -n $o/s | grep MEAS
done; done
rm -rf $o
