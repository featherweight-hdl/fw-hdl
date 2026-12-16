#!/bin/bash
# ctl_des_mk.sh <emit root> <tag> [stall ...]: batch 9.3d. sv2v each <emit root>/<stall>-<tag>/ (ctl_des.py output)
# into examples/explore/rungs/designs/cdes_<stall>/cdes_<stall>.v (top fw_des_lowered renamed cdes_<stall>) with the
# gcd harness SDC. Run under direnv (sv2v on PATH), from the repo root.
set -e
E=$1; TAG=$2; shift 2
D=examples/explore/rungs/designs
[ $# -eq 0 ] && set -- global valid none credit
for st in "$@"; do
  n=cdes_$st; src=$E/$st-$TAG; mkdir -p $D/$n
  sv2v $src/fw_des_lowered_types_pkg.sv $src/fw_des.sv $src/fw_des_lowered.sv \
    | sed "s/\bmodule fw_des_lowered\b/module $n/; s/\bfw_des u_des\b/${n}_core u_des/; s/\bmodule fw_des\b/module ${n}_core/" > $D/$n/$n.v
  sed "s/^current_design gcd/current_design $n/" $D/gcd/constraint.sdc > $D/$n/constraint.sdc
  echo "$n: $(wc -l < $D/$n/$n.v) lines"
done
