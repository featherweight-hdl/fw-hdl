#!/bin/bash
# r154.sh [pdk ps io_pct] : 15.4. Emit the pc2 (prod -> itm -> cons) G-form under each realization spelling,
# sv2v into rung designs pc2_<v>, F2 (synth+abc+STA) each; qor -> runs15/pc2/<v>_<pdk>_<ps>_io<pct>.json.
# Sources /tmp/b15/pc/src (copied to runs15/pc2/src). Run from repo root under direnv.
set -e
cd /packets/featherweight-hdl/fw-hdl-gpform
PDK=${1:-asap7}; PS=${2:-400}; IO=${3:-0.2}; ONLY=${4:-}
O=explore/results/phase4/runs15/pc2; D=examples/explore/rungs/designs
declare -A V=( [base]="" [gw]="cons.i=0" [p0]="prod.o=0" [p1p]="prod.o=1p" [p0s]="prod.o=0s" [p0c]="prod.o=0c"
  [p0s_gw]="prod.o=0s;cons.i=0" [p1p_gw]="prod.o=1p;cons.i=0" [p0_gw]="prod.o=0;cons.i=0"
  [c1]="prod.cmd=1" [r1]="cons.res=1" [r0c]="cons.res=0c" [c1r1]="prod.cmd=1;cons.res=1" [p1]="prod.o=1" [g1]="cons.i=1" [p2]="prod.o=2" [p1_gw]="prod.o=1;cons.i=0" [c0]="prod.cmd=0" [r0]="cons.res=0" )
for v in ${ONLY:-${!V[@]}}; do
  e=/tmp/b15/pc/e_$v; n=pc2_$v
  if [ ! -f $e/pc2.sv ]; then python -I /tmp/b15/pc/emit.py $e "${V[$v]}" > $e.log 2>&1 || { echo "$v EMITFAIL $(tail -1 $e.log)"; continue; }; fi
  mkdir -p $D/$n
  sv2v $e/pc2_types_pkg.sv $e/prod.sv $e/cons.sv $e/pc2.sv | sed "s/\bmodule pc2\b/module $n/" > $D/$n/$n.v
  sed "s/^current_design .*/current_design $n/; s/^set clk_io_pct .*/set clk_io_pct $IO/" $D/gcd/constraint.sdc > $D/$n/constraint.sdc
  ov=; [ $PDK = asap7 ] && ov="--override rungs.pdk=rungs.pdk_asap7"
  (cd examples/explore/rungs && dfm run f2 $ov -D design=$n -D rungs.clock_period_ps=$PS) > /tmp/b15/pc/$v.f2.log 2>&1 || { echo "$v F2FAIL"; continue; }
  cp examples/explore/rungs/rundir/rungs.f2/qor.json $O/${v}_${PDK}_${PS}_io$IO.json
  echo "$v ok"
done
