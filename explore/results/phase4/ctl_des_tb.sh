#!/bin/bash
# ctl_des_tb.sh [stall ...]: batch 9.3d. iverilog ctl_des_tb.v for each rung design cdes_<stall> against the
# unpipelined fw-des emit (/tmp/b9/hsd/rpc0-emit, handshake_des.py 0). Run under direnv from the repo root.
cd /packets/featherweight-hdl/fw-hdl-gpform
S=/tmp/b9/ctl/sim; mkdir -p $S; R=/tmp/b9/hsd/rpc0-emit
sv2v $R/fw_des_lowered_types_pkg.sv $R/fw_des.sv $R/fw_des_lowered.sv \
  | sed 's/\bmodule fw_des_lowered\b/module ref_des/; s/\bfw_des u_des\b/ref_core u_des/; s/\bmodule fw_des\b/module ref_core/' > $S/ref.v
[ $# -eq 0 ] && set -- global valid none credit
for st in "$@"; do
  ar=; [ $st = none ] && ar=-DALWAYS_READY
  iverilog -g2012 -o $S/$st.vvp -DDUT=cdes_$st $ar explore/results/phase4/ctl_des_tb.v $S/ref.v \
    examples/explore/rungs/designs/cdes_$st/cdes_$st.v > $S/$st.clog 2>&1 || { echo "$st compile fail"; tail -3 $S/$st.clog; continue; }
  echo "$st $(timeout 300 vvp -n $S/$st.vvp | grep -E 'PASS|FAIL|MISMATCH' | head -5)"
done
