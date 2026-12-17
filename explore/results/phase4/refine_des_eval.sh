#!/bin/bash
# refine_des_eval.sh <tag> [emit flags..]: 11.3b. fw-des loop evaluation -> /tmp/b11/des/<tag>/ (emit/, bench.txt,
# qor.json, f2.log = rung F2 1_report.log) + /tmp/b11/des/<tag>.done. emit -> sv2v into rung design cdes_loop ->
# iverilog bench vs the unpipelined emit (ctl_des_tb.v) -> F2 sky130hd @4000 ps. Shared rundir: one at a time.
cd /packets/featherweight-hdl/fw-hdl-gpform
T=$1; shift; O=/tmp/b11/des/$T; rm -rf $O $O.done; mkdir -p $O
D=examples/explore/rungs/designs/cdes_loop; mkdir -p $D
python -I explore/results/phase4/refine_des_emit.py $O/emit "$@" > $O/emit.log 2>&1 || { echo "EMIT FAILED" >> $O/emit.log; touch $O.done; exit 1; }
E=$O/emit
sv2v $E/fw_des_lowered_types_pkg.sv $E/fw_des.sv $E/fw_des_lowered.sv \
  | sed "s/\bmodule fw_des_lowered\b/module cdes_loop/; s/\bfw_des u_des\b/cdes_loop_core u_des/; s/\bmodule fw_des\b/module cdes_loop_core/" > $D/cdes_loop.v
sed "s/^current_design gcd/current_design cdes_loop/" examples/explore/rungs/designs/gcd/constraint.sdc > $D/constraint.sdc
cp $D/cdes_loop.v $O/
S=/tmp/b9/ctl/sim
iverilog -g2012 -o $O/tb.vvp -DDUT=cdes_loop explore/results/phase4/ctl_des_tb.v $S/ref.v $D/cdes_loop.v > $O/tb.clog 2>&1 \
  && timeout 300 vvp -n $O/tb.vvp | grep -E 'PASS|FAIL|MISMATCH' | head -5 > $O/bench.txt || echo "COMPILE FAIL" > $O/bench.txt
(cd examples/explore/rungs && dfm run f2 -D design=cdes_loop -D rungs.clock_period_ps=4000) > $O/f2.out 2>&1
cp examples/explore/rungs/rundir/rungs.f2/qor.json examples/explore/rungs/rundir/rungs.f2/1_report.log $O/
touch $O.done
